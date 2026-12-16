"""Testes unitários e de integração local para os RPCs do Portal Início (`rpc/inicio_portal.py`)."""
from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from rpc.errors import ApiError
from rpc.inicio_portal import buscar, catalogo, detalhe, portal_resumo
from rpc.registry import load_handlers


def _criar_db_portal(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE vfact_pesquisador_curriculo_resolved (
            id_pessoa_pesquisador INTEGER, nome_pesquisador TEXT, id_lattes TEXT,
            campus TEXT, instituicao_vinculo TEXT, titulacao TEXT,
            flag_bolsista_produtividade INTEGER, categoria_bolsa_produtividade TEXT,
            bolsa_produtividade TEXT, data_atualizacao_cv TEXT,
            grandes_areas TEXT, areas_atuacao TEXT, linhas_pesquisa TEXT,
            idiomas TEXT, formacoes_academicas TEXT
        );
        CREATE TABLE vfact_projeto_pesquisa_resolved (
            id_projeto INTEGER, id_origem_sigpesq INTEGER, origem_registro TEXT,
            flag_projeto_completo INTEGER, titulo_projeto TEXT, natureza_projeto TEXT,
            parecer_diretoria TEXT, flag_aprovado INTEGER, flag_sigilo INTEGER,
            data_inicio TEXT, data_fim TEXT, ano_inicio INTEGER, ano_fim INTEGER,
            duracao_meses_prevista INTEGER, campus TEXT, grande_area TEXT,
            area_conhecimento TEXT, id_pessoa_coordenador INTEGER, coordenador_nome TEXT,
            titulacao_coordenador TEXT, palavras_chave TEXT, parceiros_demandantes TEXT,
            grupos_pesquisa TEXT, grupos_externos TEXT, qtd_planos_trabalho INTEGER,
            qtd_pesquisadores_equipe INTEGER, qtd_estudantes_equipe INTEGER
        );
        CREATE TABLE vfact_orientacao_bolsa_resolved (
            id_orientacao INTEGER, id_origem_sigpesq INTEGER, id_projeto INTEGER,
            id_plano_trabalho INTEGER, ano INTEGER, programa_fomento TEXT,
            modalidade TEXT, gerenciamento TEXT, titulo_edital TEXT,
            codigo_plano_trabalho TEXT, titulo_plano_trabalho TEXT, titulo_projeto TEXT,
            campus TEXT, agencia_financiadora TEXT, grande_area TEXT, area_conhecimento TEXT,
            id_pessoa_orientador INTEGER, nome_orientador TEXT, titulacao_orientador TEXT,
            id_pessoa_orientado INTEGER, nome_orientado TEXT, nivel_treinamento_aluno TEXT,
            curso_orientado TEXT, data_inicio TEXT, data_fim TEXT, duracao_meses REAL,
            duracao_meses_efetiva REAL, valor_bolsa_mensal REAL,
            investimento_total_estimado REAL, investimento_previsto_original REAL,
            flag_cancelado INTEGER, nome_cancelador TEXT, data_cancelado TEXT,
            flag_relatorio_enviado INTEGER
        );
        CREATE TABLE vfact_producao_cientifica_resolved (
            id_producao INTEGER, id_pessoa_autor INTEGER, titulo_producao TEXT,
            ano INTEGER, tipo_macro_producao TEXT, subtipo_producao TEXT,
            veiculo_publicacao TEXT, doi TEXT, issn_isbn TEXT, natureza_artigo TEXT,
            nome_autor TEXT, id_lattes_autor TEXT, campus TEXT, instituicao_vinculo TEXT,
            flag_artigo_periodico INTEGER, flag_patente_software INTEGER,
            flag_software_sem_patente INTEGER, flag_obra_unica INTEGER
        );
        CREATE TABLE vfact_grupo_pesquisa_membro_resolved (
            id_membro_grupo INTEGER, id_grupo_pesquisa INTEGER, nome_grupo TEXT,
            sigla_grupo TEXT, situacao_grupo TEXT, ano_formacao INTEGER,
            data_situacao TEXT, data_ultimo_envio TEXT, url_cnpq TEXT, campus TEXT,
            grande_area TEXT, area_conhecimento TEXT, linhas_pesquisa TEXT,
            instituicoes_parceiras TEXT, id_pessoa_membro INTEGER, nome_membro TEXT,
            papel_membro TEXT, status_participacao TEXT, flag_ativo INTEGER,
            flag_lider INTEGER, titulacao_membro TEXT, data_inicio TEXT, data_fim TEXT,
            tempo_participacao_dias INTEGER
        );
        CREATE TABLE vfact_extensao_acao_resolved (
            id_acao INTEGER, id_origem_src INTEGER, id_acao_pai INTEGER,
            titulo_acao_pai TEXT, titulo_acao TEXT, processo TEXT, data_cadastro TEXT,
            ano_cadastro INTEGER, mes_cadastro INTEGER, flag_relatorio_aprovado INTEGER,
            url_detalhe TEXT, tipo_acao TEXT, natureza TEXT, grande_area TEXT,
            id_pessoa_coordenador INTEGER, coordenador_nome TEXT, campus TEXT,
            orgao_fomento TEXT, qtd_atividades_vinculadas INTEGER, qtd_equipe_execucao INTEGER
        );
        CREATE TABLE vfact_extensao_participacao_resolved (
            id_participacao INTEGER, id_acao INTEGER, titulo_acao TEXT,
            id_atividade INTEGER, nome_atividade TEXT, tipo_atividade TEXT,
            tipo_acao TEXT, natureza TEXT, campus TEXT, grande_area TEXT,
            id_pessoa_participante INTEGER, nome_participante TEXT,
            situacao_participante TEXT, flag_certificado INTEGER, flag_aprovado INTEGER,
            data_inicio TEXT, data_termino TEXT, ano_participacao INTEGER, carga_horaria REAL
        );
        CREATE TABLE vfact_extensao_equipe_execucao_resolved (
            id_membro_equipe INTEGER, id_acao INTEGER, titulo_acao TEXT,
            id_atividade INTEGER, nome_atividade TEXT, tipo_atividade TEXT,
            tipo_acao TEXT, natureza TEXT, campus TEXT, grande_area TEXT,
            id_pessoa_membro INTEGER, nome_membro TEXT, vinculo TEXT, papel_membro TEXT,
            data_inicio TEXT, data_fim TEXT, ano_inicio INTEGER
        );
        """
    )

    # Pesquisadores (1 Serra válido, 1 outro campus)
    conn.executemany(
        "INSERT INTO vfact_pesquisador_curriculo_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (10, "João Silva", "1234567890123456", "Serra", "IFES", "Doutorado", 1, "2", "PQ-2", "2025-01-10", "Ciências Exatas e da Terra", "Ciência da Computação", "Inteligência Artificial; Visão Computacional", "Inglês; Português", "Doutorado em Computação"),
            (11, "Maria Souza", "invalido", "Vitória", "IFES", "Mestrado", 0, None, None, "2024-05-01", "Engenharias", "Controle", "Robótica", "Inglês", "Mestrado"),
        ],
    )

    # Projetos (1 normal Serra, 1 sigiloso Serra, 1 ano 2027 Serra, 1 Vitória)
    conn.executemany(
        "INSERT INTO vfact_projeto_pesquisa_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (100, 1, "completo", 1, "Visão Computacional Aplicada", "Pesquisa Aplicada", "Aprovado", 1, 0, "2024-01-01", "2025-12-31", 2024, 2025, 24, "Serra", "Ciências Exatas e da Terra", "Ciência da Computação", 10, "João Silva", "Doutorado", "IA; Visão", "Empresa X", "LEDS", None, 2, 3, 2),
            (101, 2, "completo", 1, "Projeto Secreto", "Pesquisa Aplicada", "Aprovado", 1, 1, "2024-01-01", "2025-12-31", 2024, 2025, 24, "Serra", "Engenharias", "Automação", 10, "João Silva", "Doutorado", "Sigilo", None, None, None, 0, 1, 0),
            (102, 3, "completo", 1, "Projeto Futuro 2027", "Pesquisa Básica", "Aprovado", 1, 0, "2027-01-01", "2028-12-31", 2027, 2028, 24, "Serra", "Engenharias", "Automação", 10, "João Silva", "Doutorado", None, None, None, None, 0, 1, 0),
            (103, 4, "completo", 1, "Projeto Vitória", "Pesquisa Básica", "Aprovado", 1, 0, "2024-01-01", "2025-12-31", 2024, 2025, 24, "Vitória", "Engenharias", "Automação", 11, "Maria Souza", "Mestrado", None, None, None, None, 0, 1, 0),
        ],
    )

    # Bolsas/Orientações (1 Serra <= 2026, 1 Serra 2027)
    conn.executemany(
        "INSERT INTO vfact_orientacao_bolsa_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (200, 1, 100, 1, 2024, "PIBIC", "Bolsista", "PRPPG", "Edital 01/2024", "PT-01", "Classificação de Imagens", "Visão Computacional Aplicada", "Serra", "CNPq", "Ciências Exatas e da Terra", "Ciência da Computação", 10, "João Silva", "Doutorado", 20, "Ana Estudante", "Iniciação Científica", "Sistemas de Informação", "2024-08-01", "2025-07-31", 12.0, 12.0, 700.0, 8400.0, 8400.0, 0, None, None, 1),
            (201, 2, 102, 2, 2027, "PIBIC", "Bolsista", "PRPPG", "Edital 01/2027", "PT-02", "Plano 2027", "Projeto Futuro 2027", "Serra", "CNPq", "Engenharias", "Automação", 10, "João Silva", "Doutorado", 21, "Estudante Futuro", "IC", "Engenharia", "2027-01-01", "2027-12-31", 12.0, 12.0, 700.0, 8400.0, 8400.0, 0, None, None, 0),
        ],
    )

    # Produção (2 autores na mesma obra id_producao=300 para validar deduplicação e coautoria)
    conn.executemany(
        "INSERT INTO vfact_producao_cientifica_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (300, 10, "Redes Neurais na Indústria", 2024, "Artigo em Periódico", "Artigo Completo", "Revista Brasileira de IA", "10.1234/rbia.2024.01", "1234-5678", "Completo", "João Silva", "1234567890123456", "Serra", "IFES", 1, 0, 0, 1),
            (300, 99, "Redes Neurais na Indústria", 2024, "Artigo em Periódico", "Artigo Completo", "Revista Brasileira de IA", "10.1234/rbia.2024.01", "1234-5678", "Completo", "Carlos Externo", None, "Externo", "UFES", 1, 0, 0, 0),
        ],
    )

    # Grupo de Pesquisa
    conn.executemany(
        "INSERT INTO vfact_grupo_pesquisa_membro_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (400, 40, "Laboratório de Engenharia e Desenvolvimento de Software", "LEDS", "CERTIFICADO", 2012, "2024-01-01", "2025-01-01", "http://dgp.cnpq.br/dgp/espelhogrupo/40", "Serra", "Ciências Exatas e da Terra", "Ciência da Computação", "Engenharia de Software; IA", "FAPES; ArcelorMittal", 10, "João Silva", "Líder", "Ativo", 1, 1, "Doutorado", "2012-01-01", None, 4000),
            (401, 40, "Laboratório de Engenharia e Desenvolvimento de Software", "LEDS", "CERTIFICADO", 2012, "2024-01-01", "2025-01-01", "http://dgp.cnpq.br/dgp/espelhogrupo/40", "Serra", "Ciências Exatas e da Terra", "Ciência da Computação", "Engenharia de Software; IA", "FAPES; ArcelorMittal", 20, "Ana Estudante", "Estudante", "Ativo", 1, 0, "Graduação", "2024-01-01", None, 365),
        ],
    )

    # Extensão (1 Serra multivalor, 1 Centro-Serrano que NÃO pode vazar)
    conn.executemany(
        "INSERT INTO vfact_extensao_acao_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (500, 1, None, None, "Oficina de Extensão em IA", "23158.0001/2024", "2024-03-10", 2024, 3, 1, "https://src.ifes.edu.br/acao/500", "Curso", "Extensão", "Ciências Exatas e da Terra", 10, "João Silva", "Serra; Vitória", "FAPES", 2, 2),
            (501, 2, None, None, "Ação Centro-Serrano", "23158.0002/2024", "2024-03-10", 2024, 3, 1, "javascript:alert(1)", "Evento", "Extensão", "Ciências Agrárias", 99, "Outro Coord", "Centro-Serrano", None, 1, 1),
        ],
    )
    conn.executemany(
        "INSERT INTO vfact_extensao_participacao_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (600, 500, "Oficina de Extensão em IA", 1, "Turma 1", "Oficina", "Curso", "Extensão", "Serra", "Ciências Exatas e da Terra", 70, "Participante 1", "Concluído", 1, 1, "2024-04-01", "2024-04-10", 2024, 20.0),
            (601, 500, "Oficina de Extensão em IA", 2, "Turma 2", "Oficina", "Curso", "Extensão", "Serra", "Ciências Exatas e da Terra", 70, "Participante 1", "Concluído", 1, 1, "2024-05-01", "2024-05-10", 2024, 15.0),
        ],
    )
    conn.executemany(
        "INSERT INTO vfact_extensao_equipe_execucao_resolved VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (700, 500, "Oficina de Extensão em IA", 1, "Turma 1", "Oficina", "Curso", "Extensão", "Serra", "Ciências Exatas e da Terra", 20, "Ana Estudante", "Discente", "Monitora", "2024-04-01", "2024-05-10", 2024),
        ],
    )
    conn.commit()
    conn.close()


class TestInicioPortalSynthetic(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._db = Path(self._tmp.name) / "dados.db"
        _criar_db_portal(self._db)
        self._old_env = os.environ.get("ADITO_DADOS_DB")
        os.environ["ADITO_DADOS_DB"] = str(self._db)

    def tearDown(self) -> None:
        if self._old_env is None:
            os.environ.pop("ADITO_DADOS_DB", None)
        else:
            os.environ["ADITO_DADOS_DB"] = self._old_env
        self._tmp.cleanup()

    def test_registry_contem_rpcs_do_portal(self) -> None:
        methods = load_handlers()
        for name in ("inicio.portal_resumo", "inicio.buscar", "inicio.catalogo", "inicio.detalhe"):
            self.assertIn(name, methods)

    def test_portal_resumo_respeita_serra_sigilo_dedup_e_teto(self) -> None:
        res = portal_resumo({})
        self.assertEqual(res["campus"], "Serra")
        self.assertEqual(res["ano_limite"], 2026)
        c = res["contadores"]
        self.assertEqual(c["pesquisadores"], 1)
        self.assertEqual(c["estudantes"], 1)
        self.assertEqual(c["grupos"], 1)
        self.assertEqual(c["projetos"], 1)  # exclui sigiloso, 2027 e Vitória
        self.assertEqual(c["bolsas"], 1)    # exclui 2027
        self.assertEqual(c["producoes"], 1)  # deduplicada por id_producao
        self.assertEqual(c["areas"], 1)
        self.assertEqual(c["extensao"], 1)   # exclui Centro-Serrano

    def test_buscar_sem_acento_e_agrupado(self) -> None:
        res = buscar({"q": "joao", "limit": 5})
        self.assertGreater(res["total"], 0)
        keys = [g["key"] for g in res["grupos"]]
        self.assertIn("pesquisadores", keys)
        self.assertIn("projetos", keys)
        self.assertIn("extensao", keys)
        # Projeto sigiloso nunca pode aparecer na busca
        res_sigilo = buscar({"q": "Secreto"})
        self.assertEqual(res_sigilo["total"], 0)
        # Consulta vazia
        self.assertEqual(buscar({"q": "   "})["grupos"], [])

    def test_catalogos_todos_os_oito_tipos(self) -> None:
        for tipo in ("pesquisadores", "estudantes", "grupos", "projetos", "bolsas", "producoes", "areas", "extensao"):
            res = catalogo({"tipo": tipo, "page": 1, "page_size": 10})
            self.assertEqual(res["tipo"], tipo)
            self.assertEqual(res["total"], 1, f"Falha no catálogo {tipo}")
            self.assertEqual(len(res["items"]), 1)
            self.assertEqual(len(res["kpis"]), 4, f"Esperava 4 KPIs no catálogo {tipo}")
            expected_charts = 1 if tipo == "areas" else 2
            self.assertEqual(len(res["graficos"]), expected_charts, f"Esperava {expected_charts} gráfico(s) no catálogo {tipo}")
            for g in res["graficos"]:
                self.assertIn("title", g)
                self.assertIn("categories", g)
                self.assertIn("series", g)

        # Busca textual q não deve zerar os gráficos do catálogo
        res_q = catalogo({"tipo": "projetos", "q": "termo-inexistente"})
        self.assertEqual(res_q["total"], 0)
        self.assertEqual(len(res_q["graficos"][0]["categories"]), 1)

        with self.assertRaises(ApiError) as ctx:
            catalogo({"tipo": "inexistente"})
        self.assertEqual(ctx.exception.status, 400)

    def test_detalhes_completos_e_bloqueios_404(self) -> None:
        # Pesquisador com coautor externo (id=None) e Lattes válido
        pesq = detalhe({"tipo": "pesquisador", "id": "10"})
        self.assertEqual(pesq["nome"], "João Silva")
        self.assertEqual(pesq["lattes_url"], "http://lattes.cnpq.br/1234567890123456")
        self.assertEqual(len(pesq["coautores"]), 1)
        self.assertEqual(pesq["coautores"][0]["nome"], "Carlos Externo")
        self.assertIsNone(pesq["coautores"][0]["id"])  # externo não gera link 404

        # Estudante
        est = detalhe({"tipo": "estudante", "id": "20"})
        self.assertEqual(est["nome"], "Ana Estudante")
        self.assertEqual(len(est["bolsas"]), 1)
        self.assertEqual(est["bolsas"][0]["projeto_id"], "100")

        # Grupo
        grp = detalhe({"tipo": "grupo", "id": "40"})
        self.assertEqual(grp["sigla"], "LEDS")
        self.assertEqual(grp["url_cnpq"], "http://dgp.cnpq.br/dgp/espelhogrupo/40")
        self.assertEqual(len(grp["membros"]), 2)

        # Projeto normal vs sigiloso (404)
        proj = detalhe({"tipo": "projeto", "id": "100"})
        self.assertEqual(proj["coordenador"]["id"], "10")
        self.assertEqual(len(proj["bolsas"]), 1)
        with self.assertRaises(ApiError) as ctx:
            detalhe({"tipo": "projeto", "id": "101"})
        self.assertEqual(ctx.exception.status, 404)

        # Bolsa com estimativa
        bolsa = detalhe({"tipo": "bolsa", "id": "200"})
        self.assertEqual(bolsa["investimento_total_estimado"], 8400.0)
        self.assertEqual(bolsa["orientador"]["id"], "10")
        self.assertEqual(bolsa["estudante"]["id"], "20")

        # Produção com DOI normalizado
        prod = detalhe({"tipo": "producao", "id": "300"})
        self.assertEqual(prod["doi_url"], "https://doi.org/10.1234/rbia.2024.01")
        self.assertEqual(len(prod["autores"]), 2)

        # Área drill-down (exclusivo Pesquisa)
        area = detalhe({"tipo": "area", "id": "ciencias-exatas-e-da-terra"})
        self.assertEqual(area["projetos"], 1)
        self.assertNotIn("extensao", area)

        # Novos catálogos e detalhes de Extensão
        for ext_cat in ("ext_extensionistas", "ext_temas", "ext_comunidade", "ext_fomento"):
            res_ext = catalogo({"tipo": ext_cat, "page": 1, "page_size": 10})
            self.assertEqual(len(res_ext["kpis"]), 4, f"4 KPIs esperados em {ext_cat}")
            self.assertGreater(len(res_ext["graficos"]), 0)
            self.assertGreater(res_ext["total"], 0, f"Esperava itens em {ext_cat}")

        pend = catalogo({"tipo": "ext_pendencias", "page": 1, "page_size": 10})
        self.assertEqual(len(pend["kpis"]), 4)
        self.assertEqual(len(pend["graficos"]), 2)

        extp = detalhe({"tipo": "extensionista", "id": "10"})
        self.assertEqual(extp["nome"], "João Silva")
        self.assertEqual(extp["pesquisador_route"], "/inicio/pesquisadores/10")
        self.assertEqual(len(extp["acoes"]), 1)

        tema = detalhe({"tipo": "tema_extensao", "id": "ciencias-exatas-e-da-terra"})
        self.assertEqual(tema["acoes"], 1)
        self.assertEqual(len(tema["lista_acoes"]), 1)

        # Extensão Serra vs Centro-Serrano (404)
        ext = detalhe({"tipo": "extensao", "id": "500"})
        self.assertEqual(ext["kpis"]["publico_distinto"], 1)
        self.assertEqual(ext["kpis"]["participacoes"], 2)
        self.assertEqual(ext["kpis"]["carga_horaria"], 35.0)
        with self.assertRaises(ApiError) as ctx:
            detalhe({"tipo": "extensao", "id": "501"})
        self.assertEqual(ctx.exception.status, 404)


class TestInicioPortalRealDb(unittest.TestCase):
    def test_smoke_dados_db_real(self) -> None:
        real_db = Path(__file__).resolve().parents[3] / "data" / "dados.db"
        if not real_db.exists():
            self.skipTest("dados.db real não encontrado")
        old = os.environ.get("ADITO_DADOS_DB")
        os.environ["ADITO_DADOS_DB"] = str(real_db)
        try:
            resumo = portal_resumo({})
            c = resumo["contadores"]
            for k in ("pesquisadores", "estudantes", "grupos", "projetos", "bolsas", "producoes", "areas", "extensao"):
                self.assertGreater(c[k], 0, f"Contador real zerado para {k}")

            busca = buscar({"q": "serra", "limit": 3})
            self.assertIsInstance(busca["grupos"], list)

            # Abre 1 detalhe real de cada catálogo
            mapa = [
                ("pesquisadores", "pesquisador"),
                ("estudantes", "estudante"),
                ("grupos", "grupo"),
                ("projetos", "projeto"),
                ("bolsas", "bolsa"),
                ("producoes", "producao"),
                ("areas", "area"),
                ("extensao", "extensao"),
                ("ext_extensionistas", "extensionista"),
                ("ext_temas", "tema_extensao"),
            ]
            for cat_tipo, det_tipo in mapa:
                cat = catalogo({"tipo": cat_tipo, "page": 1, "page_size": 3})
                self.assertGreater(cat["total"], 0)
                self.assertEqual(len(cat["kpis"]), 4)
                expected_charts = 1 if cat_tipo in ("areas", "ext_temas") else 2
                self.assertEqual(len(cat["graficos"]), expected_charts)
                self.assertGreater(len(cat["graficos"][0]["categories"]), 0)
                first = cat["items"][0]
                item_id = first["slug"] if cat_tipo in ("areas", "ext_temas") else first["id"]
                det = detalhe({"tipo": det_tipo, "id": str(item_id)})
                self.assertEqual(det["tipo"], det_tipo)

            for extra_ext in ("ext_comunidade", "ext_fomento", "ext_pendencias"):
                cat = catalogo({"tipo": extra_ext, "page": 1, "page_size": 3})
                self.assertGreater(cat["total"], 0, f"Esperava registros reais em {extra_ext}")
                self.assertEqual(len(cat["kpis"]), 4)
                self.assertEqual(len(cat["graficos"]), 2)
        finally:
            if old is None:
                os.environ.pop("ADITO_DADOS_DB", None)
            else:
                os.environ["ADITO_DADOS_DB"] = old


if __name__ == "__main__":
    unittest.main()
