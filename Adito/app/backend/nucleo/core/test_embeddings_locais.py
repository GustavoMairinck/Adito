"""Testes dos embeddings locais (modelo, geração no dados.db, índice e busca).

Rodar de backend/nucleo: `python -m unittest core.test_embeddings_locais`.
Usa um modelo falso (trigramas de caracteres): textos parecidos ficam próximos, sem baixar nada.
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import io
import json
import os
import sqlite3
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from analytics_index import modelo_local, valores
from analytics_index.modelo_local import EmbedderLocal, Modelo, instalar_pacote

RAIZ_ADITO = Path(__file__).resolve().parents[4]
DIM = 128


class MotorFalso:
    """Vetor = contagem de trigramas do texto normalizado, espalhada em DIM posições."""

    def embed(self, textos):
        for texto in textos:
            t = f"  {valores.normalizar_texto(texto)}  "
            v = np.zeros(DIM, dtype=np.float32)
            for i in range(len(t) - 2):
                v[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % DIM] += 1
            yield v


MODELO_FALSO = Modelo(chave="falso", nome="falso", dim=DIM)


def embedder_falso() -> EmbedderLocal:
    return EmbedderLocal(MODELO_FALSO, criar=lambda m: MotorFalso())


def carregar_script(nome: str):
    spec = importlib.util.spec_from_file_location(nome, RAIZ_ADITO / "scripts" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def criar_banco(caminho: Path) -> None:
    conn = sqlite3.connect(caminho)
    conn.execute("CREATE TABLE fonte (campus TEXT, area TEXT, titulo TEXT)")
    conn.executemany(
        "INSERT INTO fonte VALUES (?, ?, ?)",
        [
            ("Serra; Vitória", "Engenharias", "Robótica educacional nas escolas"),
            ("Cariacica", "Ciências Humanas", "Oficina de leitura"),
            ("Serra", "Engenharias", "Robótica educacional nas escolas"),
            (None, " ", "Horta comunitária"),
        ],
    )
    conn.execute("CREATE VIEW vfact_teste AS SELECT * FROM fonte")
    conn.commit()
    conn.close()


def criar_contexto(pasta: Path) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "views.json").write_text(json.dumps({
        "contexto": "teste",
        "views": [{
            "name": "vfact_teste",
            "embed_columns": ["campus", "area", "titulo"],
            "multi_valor_columns": ["campus"],
        }],
    }), encoding="utf-8")
    return pasta


class ModeloLocalTests(unittest.TestCase):
    def test_vetores_saem_normalizados_e_com_prefixo(self):
        vistos = []

        class Motor(MotorFalso):
            def embed(self, textos):
                vistos.extend(textos)
                return super().embed(textos)

        modelo = Modelo(chave="e5", nome="e5", dim=DIM, prefixo_pergunta="query: ", prefixo_texto="passage: ")
        emb = EmbedderLocal(modelo, criar=lambda m: Motor())
        m = emb.matriz(["Serra", "Vitória"])
        self.assertTrue(np.allclose(np.linalg.norm(m, axis=1), 1.0))
        emb.embed_query("campus Serra")
        self.assertEqual(vistos, ["passage: Serra", "passage: Vitória", "query: campus Serra"])

    def test_app_empacotado_nao_baixa_do_hugging_face(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ADITO_MODELOS_DIR": tmp}), \
                patch.object(modelo_local.sys, "frozen", True, create=True):
            with self.assertRaisesRegex(RuntimeError, "release"):
                modelo_local._criar_fastembed(modelo_local.MODELOS["e5-small-int8"])

    def test_modelo_desconhecido_falha_com_mensagem_clara(self):
        with patch.dict(os.environ, {"ADITO_EMBEDDING_MODELO": "nao-existe"}):
            with self.assertRaisesRegex(ValueError, "desconhecido"):
                modelo_local.modelo_ativo()


class InstalarPacoteTests(unittest.TestCase):
    def _pacote(self, pasta: Path) -> Path:
        pacote = pasta / "modelo.tar.gz"
        with tarfile.open(pacote, "w:gz") as tar:
            dados = b"onnx falso"
            info = tarfile.TarInfo("model.onnx")
            info.size = len(dados)
            tar.addfile(info, io.BytesIO(dados))
        return pacote

    def test_instala_quando_sha_confere(self):
        with tempfile.TemporaryDirectory() as tmp:
            pacote = self._pacote(Path(tmp))
            manifesto = {
                "chave": "e5-small-int8",
                "tamanho": pacote.stat().st_size,
                "sha256": hashlib.sha256(pacote.read_bytes()).hexdigest(),
            }
            destino = instalar_pacote(pacote, manifesto, Path(tmp) / "models")
            self.assertEqual((destino / "model.onnx").read_bytes(), b"onnx falso")
            self.assertTrue((destino / ".completo").exists())

    def test_recusa_pacote_corrompido_sem_deixar_nada(self):
        with tempfile.TemporaryDirectory() as tmp:
            pacote = self._pacote(Path(tmp))
            manifesto = {"chave": "e5-small-int8", "tamanho": pacote.stat().st_size, "sha256": "0" * 64}
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                instalar_pacote(pacote, manifesto, Path(tmp) / "models")
            self.assertFalse((Path(tmp) / "models" / "e5-small-int8").exists())

    def _manifesto(self, pacote: Path, **extra) -> dict:
        return {"chave": "e5-small-int8", "tamanho": pacote.stat().st_size,
                "sha256": hashlib.sha256(pacote.read_bytes()).hexdigest(), **extra}

    def test_recusa_manifesto_com_chave_desconhecida_ou_arquivo_com_caminho(self):
        with tempfile.TemporaryDirectory() as tmp:
            pacote = self._pacote(Path(tmp))
            with self.assertRaisesRegex(ValueError, "chave desconhecida"):
                instalar_pacote(pacote, {**self._manifesto(pacote), "chave": "../fora"}, Path(tmp) / "models")
            self.assertFalse((Path(tmp) / "fora").exists())
        for arquivo in ("../modelo.tar.gz", "a/b.tar.gz", "a\\b.tar.gz", "..", ""):
            with self.assertRaisesRegex(ValueError, "nome de arquivo"):
                modelo_local._conferir_manifesto({"chave": "e5-small-int8", "arquivo": arquivo})
        modelo_local._conferir_manifesto({"chave": "e5-small-int8", "arquivo": "e5-small-int8.tar.gz"})

    def test_reinstalar_mantem_a_versao_anterior_se_a_troca_falhar(self):
        with tempfile.TemporaryDirectory() as tmp:
            pacote = self._pacote(Path(tmp))
            base = Path(tmp) / "models"
            destino = instalar_pacote(pacote, self._manifesto(pacote), base)
            (destino / "marca").write_text("anterior")
            rename = Path.rename

            def falha_na_troca(origem, alvo):
                if Path(alvo) == destino and Path(origem).name.startswith(".modelo-"):
                    raise PermissionError("arquivo em uso")
                return rename(origem, alvo)

            with patch.object(Path, "rename", falha_na_troca), self.assertRaises(PermissionError):
                instalar_pacote(pacote, self._manifesto(pacote), base)
            self.assertEqual((destino / "marca").read_text(), "anterior")
            self.assertEqual(sorted(p.name for p in base.iterdir()), ["e5-small-int8"])

            instalar_pacote(pacote, self._manifesto(pacote), base)  # sem falha: troca e apaga o backup
            self.assertFalse((destino / "marca").exists())
            self.assertEqual(sorted(p.name for p in base.iterdir()), ["e5-small-int8"])


class GeracaoEIndiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.banco = Path(self.tmp.name) / "dados.db"
        criar_banco(self.banco)
        self.contexto = criar_contexto(Path(self.tmp.name) / "ctx")
        self.gerar = carregar_script("gerar_embeddings_dados")
        p = patch.object(valores, "modelo_ativo", return_value=MODELO_FALSO)
        p.start()
        self.addCleanup(p.stop)

    def test_gera_um_vetor_por_valor_distinto_por_coluna(self):
        resumo = self.gerar.gerar(self.banco, self.contexto, embedder_falso(), log=lambda *_: None)
        self.assertEqual(resumo["totais"], {
            "vfact_teste.campus": 3,   # "Serra; Vitória" vira Serra e Vitória; Serra não repete
            "vfact_teste.area": 2,     # vazio e NULL ficam de fora
            "vfact_teste.titulo": 3,
        })
        indice = valores.carregar_indice(self.banco)
        self.assertTrue(indice.disponivel, indice.motivo)
        self.assertEqual(len(indice), 8)
        self.assertEqual(indice.catalogo()[("vfact_teste", "campus")]["vitoria"], "Vitória")

    def test_busca_por_cosseno_acha_o_valor_certo_e_respeita_o_minimo(self):
        self.gerar.gerar(self.banco, self.contexto, embedder_falso(), log=lambda *_: None)
        indice = valores.carregar_indice(self.banco)
        consultas = embedder_falso().matriz(["cariacca", "xyzw"], pergunta=True)
        achados = indice.buscar(consultas, minimo=0.5)
        self.assertEqual(achados[0][0]["valor"], "Cariacica")
        self.assertEqual(achados[1], [])

    def test_modelo_diferente_desliga_a_busca(self):
        self.gerar.gerar(self.banco, self.contexto, embedder_falso(), log=lambda *_: None)
        outro = Modelo(chave="outro", nome="outro", dim=DIM)
        with patch.object(valores, "modelo_ativo", return_value=outro):
            indice = valores.carregar_indice(self.banco)
        self.assertFalse(indice.disponivel)
        self.assertIn("'falso'", indice.motivo)
        self.assertEqual(indice.buscar(np.ones((1, DIM)), 0.0), [[]])

    def test_banco_sem_vetores_desliga_a_busca(self):
        indice = valores.carregar_indice(self.banco)
        self.assertFalse(indice.disponivel)
        self.assertIn("sem embeddings", indice.motivo)

    def test_tabelas_de_vetores_ficam_fora_do_sql_do_llm(self):
        from agents.bi_agent.sql_security import validate_read_only_sql

        ok, erro = validate_read_only_sql("SELECT valor FROM adito_valor_embedding", {"vfact_teste"})
        self.assertFalse(ok, erro)


class IncrementalTests(unittest.TestCase):
    """A carga grande vem na release; na máquina do usuário só os valores novos são embedados."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.banco = Path(self.tmp.name) / "dados.db"
        criar_banco(self.banco)
        self.contexto = criar_contexto(Path(self.tmp.name) / "ctx")
        self.script = carregar_script("gerar_embeddings_dados")
        self.script.gerar(self.banco, self.contexto, embedder_falso(), log=lambda *_: None)
        self.embedados: list[str] = []
        embedados = self.embedados

        class Contador(MotorFalso):
            def embed(self, textos):
                embedados.extend(textos)
                return super().embed(textos)

        self.embedder = EmbedderLocal(MODELO_FALSO, criar=lambda m: Contador())

    def _executar(self, sql, params=()):
        conn = sqlite3.connect(self.banco)
        conn.execute(sql, params)
        conn.commit()
        conn.close()

    def test_so_embeda_os_valores_novos_e_apaga_os_que_sumiram(self):
        self._executar("INSERT INTO fonte VALUES ('Linhares', 'Engenharias', 'Horta comunitária')")
        self._executar("DELETE FROM fonte WHERE titulo = 'Oficina de leitura'")
        resumo = self.script.atualizar(self.banco, self.contexto, self.embedder, log=lambda *_: None)
        self.assertEqual(self.embedados, ["Linhares"])
        self.assertEqual((resumo["novos"], resumo["removidos"]), (1, 3))  # Cariacica, Ciências Humanas, Oficina
        with patch.object(valores, "modelo_ativo", return_value=MODELO_FALSO):
            catalogo = valores.carregar_indice(self.banco).catalogo()
        self.assertIn("linhares", catalogo[("vfact_teste", "campus")])
        self.assertNotIn("cariacica", catalogo[("vfact_teste", "campus")])

    def test_sem_diferenca_nao_regrava_o_banco(self):
        antes = self.banco.stat().st_mtime_ns
        resumo = self.script.atualizar(self.banco, self.contexto, self.embedder, log=lambda *_: None)
        self.assertEqual((resumo["novos"], resumo["removidos"], self.embedados), (0, 0, []))
        self.assertEqual(self.banco.stat().st_mtime_ns, antes)

    def test_nao_gera_a_carga_grande_na_maquina_do_usuario(self):
        outro = EmbedderLocal(Modelo(chave="outro", nome="outro", dim=DIM), criar=lambda m: MotorFalso())
        self.assertFalse(self.script.atualizar(self.banco, self.contexto, outro, log=lambda *_: None)["feito"])
        sem_vetores = Path(self.tmp.name) / "sem.db"
        criar_banco(sem_vetores)
        self.assertFalse(self.script.atualizar(sem_vetores, self.contexto, self.embedder, log=lambda *_: None)["feito"])
        self.assertEqual(self.embedados, [])


class VetoresLocaisNoAppDbTests(unittest.TestCase):
    """Na máquina do usuário o dados.db só é lido; o que falta vai para o app.db."""

    def setUp(self):
        from core import db
        from core.datastore import close_dados
        from core.records import Contexto, get_local_user
        from core.schema import ensure_schema

        self.db = db
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, {"ADITO_APP_DB": str(Path(self.tmp.name) / "app.db")})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(db.close)
        self.addCleanup(close_dados)
        ensure_schema()
        self.banco = Path(self.tmp.name) / "dados.db"
        criar_banco(self.banco)
        contexto = criar_contexto(Path(self.tmp.name) / "ctx")
        carregar_script("gerar_embeddings_dados").gerar(self.banco, contexto, embedder_falso(), log=lambda *_: None)
        views = json.loads((contexto / "views.json").read_text(encoding="utf-8"))["views"]
        tenant_id = get_local_user().tenant_id
        self.contexto = Contexto(tenant_id=tenant_id, slug="teste", name="Teste", views=views).insert()
        self.embedados: list[str] = []
        embedados = self.embedados

        class Contador(MotorFalso):
            def embed(self, textos):
                embedados.extend(textos)
                return super().embed(textos)

        self.embedder = EmbedderLocal(MODELO_FALSO, criar=lambda m: Contador())
        p = patch.object(valores, "modelo_ativo", return_value=MODELO_FALSO)
        p.start()
        self.addCleanup(p.stop)

    def _novo_valor(self, campus):
        conn = sqlite3.connect(self.banco)
        conn.execute("INSERT INTO fonte VALUES (?, NULL, NULL)", [campus])
        conn.commit()
        conn.close()

    def _completar(self):
        from analytics_index import vetores

        return vetores.completar_no_app_db(self.banco, [self.contexto], self.embedder)

    def test_valor_novo_vai_para_o_app_db_e_o_dados_db_nao_muda(self):
        self._novo_valor("Linhares")
        antes = hashlib.sha256(self.banco.read_bytes()).hexdigest()
        resumo = self._completar()
        self.assertEqual((resumo["novos"], self.embedados), (1, ["Linhares"]))
        self.assertEqual(hashlib.sha256(self.banco.read_bytes()).hexdigest(), antes)
        linha = self.db.execute(
            "SELECT source_table, embedding_text, embedding_provider, embedding_model FROM analytics_text_embedding"
        ).fetchone()
        self.assertEqual(tuple(linha), ("vfact_teste", "Linhares", "local", "falso"))
        indice = valores.carregar_indice(self.banco)
        self.assertEqual(len(indice), 9)
        self.assertEqual(indice.catalogo()[("vfact_teste", "campus")]["linhares"], "Linhares")

    def test_sem_diferenca_nao_embeda_e_sobra_local_e_apagada(self):
        self._novo_valor("Linhares")
        self._completar()
        self.embedados.clear()
        self.assertEqual(self._completar()["novos"], 0)
        self.assertEqual(self.embedados, [])
        conn = sqlite3.connect(self.banco)
        conn.execute("DELETE FROM fonte WHERE campus = 'Linhares'")
        conn.commit()
        conn.close()
        self.assertEqual(self._completar()["removidos"], 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM analytics_text_embedding").fetchone()[0], 0)

    def test_vetores_antigos_da_api_saem_e_sem_vetores_no_dados_db_nada_e_gerado(self):
        self.db.execute(
            "INSERT INTO analytics_text_embedding (id, tenant_id, contexto_id, source_table, embedding_text, payload_json, "
            "value_hash, embedding_provider, embedding_model, created_at, updated_at) "
            "VALUES ('x', ?, ?, 'vfact_teste', 'Serra', '{}', 'h', 'gemini', 'text-embedding-004', '2026-01-01', '2026-01-01')",
            [self.db.to_db_id(self.contexto.tenant_id), self.db.to_db_id(self.contexto.id)],
        )
        self.assertEqual(self._completar()["removidos"], 1)
        sem_vetores = Path(self.tmp.name) / "sem.db"
        criar_banco(sem_vetores)
        from analytics_index import vetores

        self.assertFalse(vetores.completar_no_app_db(sem_vetores, [self.contexto], self.embedder)["feito"])
        self.assertEqual(self.embedados, [])

    def test_app_roda_uma_vez_por_versao_do_dados_db(self):
        from analytics_index import vetores

        self._novo_valor("Linhares")
        with patch.object(vetores, "_feitas", set()), patch.dict(os.environ, {"ADITO_DADOS_DB": str(self.banco)}):
            primeiro = vetores.atualizar_dados_locais(self.embedder)
            segundo = vetores.atualizar_dados_locais(self.embedder)
        self.assertEqual(primeiro["novos"], 1)
        self.assertIsNone(segundo)
        self.assertEqual(self.embedados, ["Linhares"])

    def test_vetores_da_api_saem_mesmo_sem_vetores_no_dados_db(self):
        from analytics_index import vetores

        self.db.execute(
            "INSERT INTO analytics_text_embedding (id, tenant_id, contexto_id, source_table, embedding_text, payload_json, "
            "value_hash, embedding_provider, embedding_model, created_at, updated_at) "
            "VALUES ('x', ?, ?, 'vfact_teste', 'Serra', '{}', 'h', 'gemini', 'text-embedding-004', '2026-01-01', '2026-01-01')",
            [self.db.to_db_id(self.contexto.tenant_id), self.db.to_db_id(self.contexto.id)],
        )
        sem_vetores = Path(self.tmp.name) / "sem.db"
        criar_banco(sem_vetores)
        self.db.execute(
            "INSERT INTO analytics_text_embedding (id, tenant_id, contexto_id, source_table, embedding_text, payload_json, "
            "value_hash, embedding_provider, embedding_model, created_at, updated_at) "
            "VALUES ('y', ?, ?, 'vfact_teste', 'Vitória', '{}', 'h2', 'local', NULL, '2026-01-01', '2026-01-01')",
            [self.db.to_db_id(self.contexto.tenant_id), self.db.to_db_id(self.contexto.id)],
        )
        resumo = vetores.completar_no_app_db(sem_vetores, [self.contexto], self.embedder)
        self.assertEqual((resumo["feito"], resumo["removidos"]), (False, 2))  # o da API e o local sem modelo
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM analytics_text_embedding").fetchone()[0], 0)

    def test_contexto_ativado_depois_da_abertura_roda_de_novo(self):
        from analytics_index import vetores

        self._novo_valor("Linhares")
        self.db.execute("UPDATE core_contexto SET is_active = 0 WHERE id = ?", [self.db.to_db_id(self.contexto.id)])
        with patch.object(vetores, "_feitas", set()), patch.dict(os.environ, {"ADITO_DADOS_DB": str(self.banco)}):
            sem_contexto = vetores.atualizar_dados_locais(self.embedder)
            self.db.execute("UPDATE core_contexto SET is_active = 1 WHERE id = ?", [self.db.to_db_id(self.contexto.id)])
            depois = vetores.atualizar_dados_locais(self.embedder)
        self.assertEqual(sem_contexto["novos"], 0)
        self.assertEqual(depois["novos"], 1)
        self.assertEqual(self.embedados, ["Linhares"])

    def test_vetor_local_com_outra_dimensao_nao_derruba_o_indice(self):
        self._novo_valor("Linhares")
        self._completar()
        self.db.execute("UPDATE analytics_text_embedding SET embedding = ?",
                        [np.zeros(DIM + 3, dtype=np.float32).tobytes()])
        indice = valores.carregar_indice(self.banco)
        self.assertTrue(indice.disponivel)
        self.assertEqual(len(indice), 8)


class ExemplosLocaisTests(unittest.TestCase):
    EXEMPLOS = [
        {"pergunta": "Quantas bolsas do PIBIC por campus?", "texto": "A"},
        {"pergunta": "Quantas ações de extensão no campus Serra?", "texto": "B"},
        {"pergunta": "Quais grupos de pesquisa certificados?", "texto": "C"},
        {"pergunta": "Evolução anual das produções do Lattes", "texto": "D"},
        {"pergunta": "Investimento estimado em bolsas por agência", "texto": "E"},
    ]

    def test_escolhe_o_exemplo_mais_proximo_primeiro_e_no_maximo_quatro(self):
        qe = importlib.import_module("agents.bi_agent.nodes.query_extractor")

        escolhidos = qe.escolher_exemplos(embedder_falso(), "grupos de pesquisa certificados no Ifes", self.EXEMPLOS)
        self.assertEqual(escolhidos[0]["texto"], "C")
        self.assertGreaterEqual(len(escolhidos), qe.MIN_EXEMPLOS)
        self.assertLessEqual(len(escolhidos), qe.MAX_EXEMPLOS)
        sims = [e["similaridade"] for e in escolhidos]
        self.assertEqual(sims, sorted(sims, reverse=True))

    def test_vetores_dos_exemplos_sao_calculados_uma_vez(self):
        qe = importlib.import_module("agents.bi_agent.nodes.query_extractor")

        chamadas = []

        class Contador(MotorFalso):
            def embed(self, textos):
                chamadas.append(list(textos))
                return super().embed(textos)

        emb = EmbedderLocal(Modelo(chave="contador", nome="c", dim=DIM), criar=lambda m: Contador())
        qe.escolher_exemplos(emb, "bolsas", self.EXEMPLOS)
        qe.escolher_exemplos(emb, "grupos", self.EXEMPLOS)
        # 1 lote com os 5 exemplos + 1 vetor por pergunta
        self.assertEqual([len(c) for c in chamadas], [5, 1, 1])


class ResolvedorValoresTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        banco = Path(self.tmp.name) / "dados.db"
        criar_banco(banco)
        p = patch.object(valores, "modelo_ativo", return_value=MODELO_FALSO)
        p.start()
        self.addCleanup(p.stop)
        carregar_script("gerar_embeddings_dados").gerar(
            banco, criar_contexto(Path(self.tmp.name) / "ctx"), embedder_falso(), log=lambda *_: None
        )
        self.indice = valores.carregar_indice(banco)
        self.vr = importlib.import_module("agents.bi_agent.nodes.value_resolver")

    def test_trechos_ignoram_numeros_e_palavras_de_metrica_nas_pontas(self):
        termos = [t[2] for t in self.vr.trechos("Quantas bolsas de IC no campus de Cariacica em 2024?")]
        self.assertIn("cariacica", termos)
        self.assertIn("ic", termos)
        self.assertNotIn("quantas", termos)
        self.assertFalse(any("2024" in t for t in termos))
        self.assertIn("ciencia da computacao", [t[2] for t in self.vr.trechos("projetos de ciência da computação")])

    def test_sinonimo_identico_e_semantico(self):
        sinonimos = {"ic": [{"coluna": "programa_fomento", "valores": ["pibic", "pivic"]}]}
        with patch.object(self.vr, "SIMILARIDADE_MINIMA", 0.80):  # o motor falso de trigramas tem outra escala
            achados = self.vr.resolver_valores(
                ["bolsas de IC no campus cariacca em Engenharias"], self.indice, embedder_falso(), sinonimos,
            )
        por_valor = {a["valor"]: a for a in achados}
        self.assertEqual(por_valor["pibic"]["origem"], "sinônimo")
        self.assertEqual(por_valor["Engenharias"]["origem"], "idêntico")
        self.assertEqual(por_valor["Cariacica"]["origem"], "semântico")
        self.assertEqual(por_valor["Cariacica"]["termo"], "cariacca")

    def test_letras_em_comum_cortam_semantico_sem_parentesco(self):
        self.assertGreater(valores.parecido_em_letras("Engenarias", "Engenharias"), 0.9)
        self.assertEqual(valores.parecido_em_letras("pesquisa aplicada", "PESQUISA_APLICADA"), 1.0)
        self.assertEqual(valores.parecido_em_letras("predição de transtornos", "Uso de IA na predição de transtornos III"), 1.0)
        self.assertLess(valores.parecido_em_letras("futebol", "Educação Física e Esporte"), self.vr.LETRAS_MINIMO)

    def test_nao_inventa_valor_quando_nada_passa_do_minimo(self):
        self.assertEqual(self.vr.resolver_valores(["quantos registros xyz?"], self.indice, embedder_falso(), {}), [])

    def test_sinonimo_com_palavra_vazia_na_ponta_e_o_mais_longo_vence(self):
        sinonimos = {
            "pibic em": [{"coluna": "programa_fomento", "valores": ["pibic_em"]}],
            "pibic ensino medio": [{"coluna": "programa_fomento", "valores": ["pibic_em"]}],
            "ensino medio": [{"coluna": "nivel_treinamento_aluno", "valores": ["ENSINO_MEDIO_2O_GRAU"]}],
        }
        desligado = valores.IndiceValores(False, "sem vetores")
        achados = self.vr.resolver_valores(["bolsas do PIBIC-EM"], desligado, None, sinonimos)
        self.assertEqual([a["valor"] for a in achados], ["pibic_em"])
        achados = self.vr.resolver_valores(["bolsas do pibic ensino médio"], desligado, None, sinonimos)
        self.assertEqual([(a["termo"], a["valor"]) for a in achados], [("pibic ensino medio", "pibic_em")])

    def test_sinonimos_do_contexto_carregam(self):
        arquivo = RAIZ_ADITO / "app" / "contexts" / "pesquisa-extensao-ifes" / "semantic_dictionary.json"
        mapa = self.vr._sinonimos_do_arquivo(str(arquivo), 0)
        self.assertEqual(mapa["pibic em"][0]["valores"], ["pibic_em"])
        self.assertEqual(mapa["pibic em"][0]["views"], ["vfact_orientacao_bolsa_resolved"])
        self.assertTrue(all(t == valores.normalizar_texto(t) for t in mapa))
        # FAPES escopado nas duas bases (agencia_financiadora + orgao_fomento)
        fapes_cols = {(e["coluna"], tuple(e["views"])) for e in mapa["fapes"]}
        self.assertEqual(
            fapes_cols,
            {
                ("agencia_financiadora", ("vfact_orientacao_bolsa_resolved",)),
                ("orgao_fomento", ("vfact_extensao_acao_resolved",)),
            },
        )
        # "salvo" isolado não pode disparar falso positivo de parecer_diretoria
        self.assertNotIn("salvo", mapa)
        self.assertIn("rascunho", mapa)
        self.assertIn("parecer salvo", mapa)

    def test_cargos_genericos_em_palavras_vazias_e_papeis_detectados(self):
        for termo in ("professor", "professora", "docente", "servidor", "funcionario", "discente", "aluno", "coordenador"):
            self.assertIn(termo, self.vr.PALAVRAS_VAZIAS)
            trechos_termo = [t for t in self.vr.trechos(f"qual o {termo} mais relevante?") if t[2] == termo]
            self.assertEqual(trechos_termo, [], f"Termo genérico '{termo}' não deveria virar trecho isolado")

        arquivo = RAIZ_ADITO / "app" / "contexts" / "pesquisa-extensao-ifes" / "semantic_dictionary.json"
        dicionario = self.vr._dicionario_do_arquivo(str(arquivo), 0)
        papeis = self.vr.detectar_papeis(["qual o professor com maior relevância em IA?"], dicionario)
        self.assertEqual([p["papel"] for p in papeis], ["professor_docente"])
        self.assertEqual(
            [c["view"] for c in papeis[0]["metricas_complementares"]],
            ["vfact_producao_cientifica_resolved"],
        )
        bloco = self.vr.bloco_papeis(papeis)
        self.assertIn("id_pessoa_coordenador", bloco)
        self.assertIn("Métricas complementares", bloco)

    def test_sem_vetores_ainda_usa_sinonimos(self):
        desligado = valores.IndiceValores(False, "sem vetores")
        achados = self.vr.resolver_valores(
            ["bolsas de IC"], desligado, embedder_falso(), {"ic": [{"coluna": "programa_fomento", "valores": ["pibic"]}]},
        )
        self.assertEqual([a["valor"] for a in achados], ["pibic"])

    def test_bloco_do_prompt_escapa_aspas(self):
        bloco = self.vr.bloco_valores([{"termo": "dagua", "coluna": "titulo", "valor": "Olho d'água",
                                        "views": ["v1"], "similaridade": 0.9, "origem": "semântico"}])
        self.assertIn("titulo = 'Olho d''água' (em v1)", bloco)


class PerguntaOriginalTests(unittest.TestCase):
    def test_gerador_recebe_a_pergunta_do_usuario_quando_a_instrucao_diverge(self):
        gen = importlib.import_module("agents.bi_agent.nodes.sql_generator")
        texto = gen.pergunta_para_o_modelo({
            "user_input": "Quantos projetos de pesquisa em 2024 no campus Serra?",
            "pergunta_original": "e na Serra?",
        })
        self.assertIn("Pergunta do usuário: e na Serra?", texto)
        self.assertIn("mantenha os filtros da conversa", texto)
        self.assertEqual(gen.pergunta_para_o_modelo({"user_input": "X", "pergunta_original": "X"}), "X")

    def test_gerador_recebe_o_sql_da_resposta_anterior(self):
        gen = importlib.import_module("agents.bi_agent.nodes.sql_generator")
        texto = gen.pergunta_para_o_modelo({
            "user_input": "Os 69 pesquisadores do Serra que participaram de extensão já foram pesquisadores?",
            "pergunta_original": "Todos esses já foram pesquisadores?",
            "sql_anterior": "WITH pesquisadores_serra AS (SELECT 1) SELECT COUNT(*) FROM pesquisadores_serra",
        })
        self.assertIn("SQL da resposta anterior:\nWITH pesquisadores_serra", texto)
        self.assertIn("nunca inverta o ponto de partida", texto)
        self.assertIn("Pergunta do usuário: Todos esses", texto)
        sem_anterior = gen.pergunta_para_o_modelo({"user_input": "X", "pergunta_original": "X", "sql_anterior": ""})
        self.assertEqual(sem_anterior, "X")

    def test_prompt_tem_bloco_fixo_antes_e_valores_no_fim(self):
        gen = importlib.import_module("agents.bi_agent.nodes.sql_generator")
        texto = gen.contexto_do_prompt({
            "system_prompt": "REGRAS",
            "retrieved_schema": "EXEMPLOS",
            "valores_reais": [{"termo": "serra", "coluna": "campus", "valor": "Serra", "views": [],
                               "similaridade": 1.0, "origem": "idêntico"}],
        })
        self.assertLess(texto.index("REGRAS"), texto.index("EXEMPLOS"))
        self.assertLess(texto.index("EXEMPLOS"), texto.index("campus = 'Serra'"))


class ValoresInexistentesTests(unittest.TestCase):
    CATALOGO = {
        ("v", "campus"): {"serra": "Serra", "cariacica": "Cariacica", "vitoria": "Vitória"},
        ("v", "programa_fomento"): {"pibic": "pibic", "pibic_em": "pibic_em"},
        ("v", "titulo"): {"robotica educacional nas escolas": "Robótica educacional nas escolas"},
    }

    def checar(self, sql):
        sv = importlib.import_module("agents.bi_agent.nodes.sql_validator")
        return sv.check_valores_inexistentes(sql, self.CATALOGO, {"v"})

    def test_aceita_valores_existentes_sem_acento_caixa_e_partes_agregadas(self):
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE campus = 'vitoria' AND LOWER(programa_fomento) = 'pibic'"))
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE campus LIKE '%Serra%' AND titulo LIKE '%robótica%'"))
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE campus = 'Serra; Vitória'"))
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE programa_fomento IN ('pibic', 'pibic_em')"))

    def test_aponta_valor_inexistente_com_sugestao(self):
        erro = self.checar("SELECT 1 FROM v WHERE campus = 'Cariacca'")
        self.assertIn("'Cariacca' não existe em campus", erro)
        self.assertIn("'Cariacica'", erro)
        self.assertIn("'PIBIC-EM'", self.checar("SELECT 1 FROM v WHERE programa_fomento IN ('pibic', 'PIBIC-EM')"))

    def test_ignora_colunas_fora_do_indice_e_views_fora_do_contexto(self):
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE nome_autor LIKE '%Silva%'"))
        sv = importlib.import_module("agents.bi_agent.nodes.sql_validator")
        self.assertIsNone(sv.check_valores_inexistentes("SELECT 1 FROM v WHERE campus = 'X'", self.CATALOGO, {"outra"}))

    def test_ignora_not_in_e_not_like(self):
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE campus NOT IN ('Não Informado')"))
        self.assertIsNone(self.checar("SELECT 1 FROM v WHERE titulo NOT LIKE '%teste%'"))
        self.assertIn("'Cariacca'", self.checar("SELECT 1 FROM v WHERE campus = 'Cariacca' AND campus NOT IN ('X')"))

    def test_confere_so_as_views_da_consulta(self):
        sv = importlib.import_module("agents.bi_agent.nodes.sql_validator")
        catalogo = {("ext", "campus"): {"serra": "Serra"}, ("proj", "campus"): {"campus serra": "Campus Serra"}}
        views = {"ext", "proj"}
        self.assertIn("'Serra' não existe em campus",
                      sv.check_valores_inexistentes("SELECT 1 FROM proj WHERE campus = 'Serra'", catalogo, views))
        self.assertIsNone(sv.check_valores_inexistentes("SELECT 1 FROM ext WHERE campus = 'Serra'", catalogo, views))
        # Sem view conhecida na consulta (ex.: só CTE), vale o contexto inteiro.
        self.assertIsNone(sv.check_valores_inexistentes(
            "WITH x AS (SELECT 'a' AS campus) SELECT 1 FROM x WHERE campus = 'Serra'", catalogo, views))


if __name__ == "__main__":
    unittest.main()

