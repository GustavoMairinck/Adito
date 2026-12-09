"""Acha na pergunta os valores reais do banco (campus, programa, área, título...) sem chamar LLM.

Substitui o resolvedor ReAct e o rewriter: a pergunta não é mais reescrita. Os valores encontrados
entram no prompt do gerador como um bloco à parte, e o modelo decide se usa.

Passos, todos locais e determinísticos:
1. quebra a pergunta em trechos de 1 a 4 palavras (sem números e sem palavras de métrica nas pontas);
2. sinônimos e siglas do contexto (`semantic_dictionary.json`), por texto normalizado;
3. valor idêntico ao do catálogo (sem acento e sem caixa);
4. o resto vai num lote só para o modelo local e é comparado por cosseno com os vetores do dados.db.
Trechos que se sobrepõem ficam com o de maior similaridade.
"""
from __future__ import annotations

from collections.abc import Container
from dataclasses import dataclass, field
import difflib
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import threading

from analytics_index.valores import indice_valores, normalizar_texto, parecido_em_letras
from core.contexts import get_contexto, read_policy_for, visible_columns
from core.datastore import REPO_APP_DIR, connect_dados, dados_db_path, data_dir
from core.rich_logging import log_kv, log_node_end, log_node_start, log_warning

from ..state import BiAgentState

MAX_PALAVRAS = 4
POR_TRECHO = 3
MAX_VALORES = 12
# No e5 até termos que não existem passam de 0,85; a 0,90 somem (teste no dados.db real, 27/11/2026).
# shortcut: confirmar 0,90 e o filtro de letras numa nova rodada do scripts/teste_busca_valores.py.
SIMILARIDADE_MINIMA = float(os.getenv("ADITO_VALOR_SIMILARIDADE_MIN", "0.90"))
# Segundo filtro do semântico: letras em comum com o valor (ou um pedaço dele). Corta "futebol" → título.
# shortcut: provisório, calibrar com scripts/teste_busca_valores.py.
LETRAS_MINIMO = float(os.getenv("ADITO_VALOR_LETRAS_MIN", "0.75"))
# Num mesmo trecho, fica quem estiver a até isso do melhor (ex.: "Serra" em várias views).
MARGEM_NO_TRECHO = 0.03

# Palavras que nunca começam nem terminam um trecho (podem ficar no meio: "ciência da computação").
PALAVRAS_VAZIAS = frozenset("""
a o as os um uma uns umas de da do das dos e ou em no na nos nas ao aos por pela pelo pelas pelos para pra
com sem sob sobre entre ate desde que qual quais quanto quanta quantos quantas como onde quando cujo
me mostre mostra liste lista listar exiba informe diga traga ver veja quero gostaria pode poderia
total totais quantidade numero contagem media soma ranking maior maiores menor menores mais menos top
existe existem ha tem tinha teve tiveram possui possuem foram foi sao era eram esta estao ja ainda
cada todo toda todos todas geral ao todo ano anos mes meses periodo atual atuais ultimo ultimos
projeto projetos acao acoes grupo grupos orientacao orientacoes bolsa bolsas producao producoes
pesquisador pesquisadores pesquisadora pesquisadoras estudante estudantes aluno aluna alunos alunas
discente discentes professor professora professores professoras docente docentes
servidor servidora servidores servidoras funcionario funcionaria funcionarios funcionarias
coordenador coordenadora coordenadores coordenadoras orientador orientadora orientadores orientadoras
membro membros participante participantes campus campi ifes base dados registro registros
""".split())


def _tokens(texto: str) -> list[str]:
    return re.findall(r"\w+", normalizar_texto(texto))


def trechos(texto: str, sempre: Container[str] = frozenset()) -> list[tuple[int, int, str]]:
    """(início, fim, texto) de cada trecho candidato, em palavras normalizadas.

    Termos em `sempre` (os sinônimos do contexto) passam mesmo com palavra vazia na ponta ("pibic em").
    """
    palavras = _tokens(texto)
    saida = []
    for n in range(1, MAX_PALAVRAS + 1):
        for i in range(len(palavras) - n + 1):
            janela = palavras[i:i + n]
            termo = " ".join(janela)
            if termo not in sempre and (janela[0] in PALAVRAS_VAZIAS or janela[-1] in PALAVRAS_VAZIAS
                                        or any(p.isdigit() for p in janela)):
                continue
            saida.append((i, i + n, termo))
    return saida


@lru_cache(maxsize=8)
def _dicionario_do_arquivo(caminho: str, mtime_ns: int) -> dict:
    """Lê `semantic_dictionary.json` do contexto."""
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def _mapa_sinonimos(raw: dict) -> dict[str, list[dict]]:
    """termo normalizado → [{"coluna", "valores", "views"}]."""
    entradas = raw.get("sinonimos_valores") or []
    mapa: dict[str, list[dict]] = {}
    for entrada in entradas:
        raw_views: list[str] = []
        if entrada.get("view"):
            raw_views = [str(entrada["view"])]
        elif entrada.get("views"):
            raw_views = [str(v) for v in entrada["views"] if v]
        for termo in entrada.get("termos", []):
            mapa.setdefault(" ".join(_tokens(termo)), []).append(
                {"coluna": entrada["coluna"], "valores": entrada["valores"], "views": raw_views}
            )
    return mapa


@lru_cache(maxsize=8)
def _sinonimos_do_arquivo(caminho: str, mtime_ns: int) -> dict[str, list[dict]]:
    """termo normalizado → [{"coluna", "valores", "views"}]."""
    return _mapa_sinonimos(_dicionario_do_arquivo(caminho, mtime_ns))


def _arquivo_dicionario(contexto_id) -> Path | None:
    contexto = get_contexto(contexto_id)
    if contexto is None:
        return None
    for base in (data_dir() / "contexts", REPO_APP_DIR / "contexts"):
        arquivo = base / contexto.slug / "semantic_dictionary.json"
        if arquivo.exists():
            return arquivo
    return None


def dicionario_do_contexto(contexto_id) -> dict:
    arquivo = _arquivo_dicionario(contexto_id)
    if arquivo is None:
        return {}
    return _dicionario_do_arquivo(str(arquivo), arquivo.stat().st_mtime_ns)


def sinonimos_do_contexto(contexto_id) -> dict[str, list[dict]]:
    arquivo = _arquivo_dicionario(contexto_id)
    if arquivo is None:
        return {}
    return _sinonimos_do_arquivo(str(arquivo), arquivo.stat().st_mtime_ns)


def detectar_papeis(textos: list[str], dicionario: dict, views: set[str] | None = None) -> list[dict]:
    """Detecta papéis genéricos de pessoa (`papeis_pessoa`) citados na pergunta."""
    papeis_cfg = dicionario.get("papeis_pessoa") or {}
    if not papeis_cfg:
        return []
    tokens_juntos = " ".join(" ".join(_tokens(t)) for t in textos if t)
    if not tokens_juntos:
        return []
    palavras = set(tokens_juntos.split())
    encontrados: list[dict] = []
    for chave, cfg in papeis_cfg.items():
        termos = [" ".join(_tokens(t)) for t in cfg.get("termos", []) if t]
        casou = any(
            (t in palavras if " " not in t else f" {t} " in f" {tokens_juntos} ")
            for t in termos
        )
        if not casou:
            continue
        mapeamento = cfg.get("mapeamento") or []
        if views is not None:
            mapeamento = [m for m in mapeamento if m.get("view") in views]
        complementares = cfg.get("metricas_complementares") or []
        if views is not None:
            complementares = [m for m in complementares if m.get("view") in views]
        encontrados.append(
            {
                "papel": chave,
                "regra_id": cfg.get("regra_id", ""),
                "mapeamento": mapeamento,
                "metricas_complementares": complementares,
            }
        )
    return encontrados


def bloco_papeis(papeis: list[dict]) -> str:
    if not papeis:
        return ""
    linhas = []
    for p in papeis:
        itens = []
        for m in p.get("mapeamento") or []:
            extra = f" WHERE {m['filtro_extra']}" if m.get("filtro_extra") else ""
            itens.append(f"{m['view']}.{m['coluna_id']} (exibir {m['coluna_nome']}){extra}")
        linha = f"- Papel `{p['papel']}`: " + "; ".join(itens)
        if p.get("metricas_complementares"):
            comp = "; ".join(
                f"{c['view']}.{c['coluna_id']} ({c.get('uso', 'métrica complementar')})"
                for c in p["metricas_complementares"]
            )
            linha += f" | Métricas complementares: {comp}"
        if p.get("regra_id"):
            linha += f" — {p['regra_id']}"
        linhas.append(linha)
    return (
        "PERSON ROLE MAPPING (use id_pessoa_* in WHERE/JOIN/GROUP BY/COUNT(DISTINCT), never expose id_* in SELECT):\n"
        + "\n".join(linhas)
    )


def resolver_valores(textos: list[str], indice, embedder, sinonimos: dict, views: set[str] | None = None) -> list[dict]:
    candidatos: list[tuple[int, int, int, str]] = []
    for texto_idx, texto in enumerate(textos):
        for ini, fim, termo in trechos(texto, sinonimos.keys()):
            candidatos.append((texto_idx, ini, fim, termo))

    achados: dict[tuple[int, int, int, str], list[dict]] = {}
    catalogo = indice.catalogo() if indice.disponivel else {}
    restantes = []
    for trecho in candidatos:
        termo = trecho[3]
        hits = []
        for s in sinonimos.get(termo, []):
            s_views = [vw for vw in (s.get("views") or []) if views is None or vw in views]
            if s.get("views") and not s_views:
                continue
            for v in s["valores"]:
                hits.append(
                    {"coluna": s["coluna"], "valor": v, "views": s_views, "similaridade": 1.0, "origem": "sinônimo"}
                )
        for (view, coluna), valores in catalogo.items():
            if (views is None or view in views) and termo in valores:
                hits.append({"coluna": coluna, "valor": valores[termo], "views": [view], "similaridade": 1.0,
                             "origem": "idêntico"})
        if hits:
            achados[trecho] = hits
        else:
            restantes.append(trecho)

    if restantes and indice.disponivel and embedder is not None:
        consultas = embedder.matriz([t[3] for t in restantes], pergunta=True)
        for trecho, hits in zip(restantes, indice.buscar(consultas, SIMILARIDADE_MINIMA, POR_TRECHO, views)):
            if hits:
                achados[trecho] = [
                    {"coluna": h["coluna"], "valor": h["valor"], "views": [h["view"]],
                     "similaridade": h["similaridade"], "origem": "semântico"}
                    for h in hits
                    if parecido_em_letras(trecho[3], h["valor"]) >= LETRAS_MINIMO
                ]
                if not achados[trecho]:
                    del achados[trecho]

    # Sobreposição isolada por frase: o trecho de maior similaridade (e, no empate, o mais longo) fica com as palavras.
    ordem = sorted(achados, key=lambda t: (-max(h["similaridade"] for h in achados[t]), -(t[2] - t[1]), t[0]))
    usados_por_texto: dict[int, set[int]] = {}
    vistos: dict[tuple[str, str], dict] = {}
    for trecho in ordem:
        texto_idx, ini, fim, termo = trecho
        usados = usados_por_texto.setdefault(texto_idx, set())
        if usados & set(range(ini, fim)):
            continue
        usados |= set(range(ini, fim))
        melhor = max(h["similaridade"] for h in achados[trecho])
        juntos: dict[tuple[str, str], dict] = {}
        for h in achados[trecho]:
            if h["similaridade"] < melhor - MARGEM_NO_TRECHO:
                continue
            chave = (h["coluna"], h["valor"])
            if chave in juntos:
                juntos[chave]["views"] = sorted(set(juntos[chave]["views"]) | set(h["views"]))
            else:
                juntos[chave] = {"termo": termo, **h}
        for chave, item in juntos.items():
            if chave in vistos:
                vistos[chave]["views"] = sorted(set(vistos[chave]["views"]) | set(item["views"]))
            else:
                vistos[chave] = item
    return list(vistos.values())[:MAX_VALORES]


_MULTI_VAL_COLS = frozenset({
    "orgao_fomento",
    "parceiros_demandantes",
    "grupos_pesquisa",
    "grupos_externos",
    "instituicoes_parceiras",
    "grandes_areas",
    "areas_atuacao",
    "linhas_pesquisa",
    "idiomas",
    "formacoes_academicas",
})
_MULTI_CAMPUS_VIEWS = frozenset({
    "vfact_extensao_acao_resolved",
    "vfact_extensao_equipe_execucao_resolved",
    "vfact_extensao_participacao_resolved",
})


def bloco_valores(valores: list[dict]) -> str:
    if not valores:
        return ""
    linhas = []
    for v in valores:
        views_list = list(v.get("views") or [])
        onde = f" (em {', '.join(views_list)})" if views_list else ""
        literal = v["valor"].replace("'", "''")
        col = v["coluna"]
        if col == "campus" and views_list:
            has_multi = any(vw.lower() in _MULTI_CAMPUS_VIEWS for vw in views_list)
            has_single = any(vw.lower() not in _MULTI_CAMPUS_VIEWS for vw in views_list)
            if has_multi and has_single:
                linhas.append(
                    f"- \"{v['termo']}\" → campus LIKE '{literal}' (views únicas) "
                    f"ou ('; ' || campus || '; ') LIKE '%; {literal}; %' (views do SRC: acao / equipe / participacao){onde}"
                )
            elif has_multi:
                linhas.append(f"- \"{v['termo']}\" → ('; ' || campus || '; ') LIKE '%; {literal}; %'{onde}")
            else:
                linhas.append(f"- \"{v['termo']}\" → campus LIKE '{literal}'{onde}")
        elif col in _MULTI_VAL_COLS:
            linhas.append(f"- \"{v['termo']}\" → {col} LIKE '%{literal}%'{onde}")
        else:
            linhas.append(f"- \"{v['termo']}\" → {col} = '{literal}'{onde}")
    return (
        "REAL VALUES FOUND IN THE DATABASE for terms of the question (exact stored values; use them only when "
        "the question really refers to them, and keep the business rules for LIKE on aggregated columns):\n"
        + "\n".join(linhas)
    )


# ── Busca local de pessoas (local_search_columns → id_pessoa unificado) ──────

_CONECTORES_NOME = frozenset({"da", "de", "do", "das", "dos", "e"})
_NOMES_AUSENTES = frozenset({"nao informado", "nao informada", "sem informacao", "desconhecido", "anonimo"})
_NAO_PESSOA_TERMOS = PALAVRAS_VAZIAS | frozenset("""
hoje ontem ativo ativos ativa ativas vigente vigentes disponivel disponiveis publicado publicados publicada publicadas
publicou publicam participou participaram participam participa trabalha trabalham pesquisa pesquisam pesquisou atua
atuam atuou fez fizeram faz fazem coordena coordenou coordenam orienta orientou orientam investiu investimento
investimentos reais valor valores pago pagos paga pagas financiado financiados financiada financiadas horas
participadas relevancia destaque destacam destaca area areas atuacao conhecimento grande grandes linha linhas
cientifica cientificas cientifico cientificos extensao ensino desenvolvimento institucional curso cursos evento eventos
programa programas servico servicos certificado certificados equipe execucao publico atendido pessoas pessoa bolsista
bolsistas voluntario voluntarios voluntaria voluntarias lider lideres egresso egressos tecnico tecnicos titulacao
doutor doutores doutorado mestre mestres mestrado graduacao medio especializacao lattes curriculo curriculos cnpq fapes
sigpesq src paex pibic pibiti pivic piviti produtividade pq dt artigo artigos periodico periodicos congresso congressos
livro livros capitulo capitulos patente patentes software softwares edital editais plano planos trabalho relatorio
relatorios parecer diretoria parceria parcerias empresa empresas instituicao instituicoes panorama resumo visao
historico tudo somente apenas conte contar desconsidere desconsiderando exclua excluindo exceto ignore ignorando
distinto distintos distinta distintas unico unicos unica unicas separando separe discriminando agrupando agrupadas
agrupados aprovado aprovados aprovada aprovadas reprovado reprovados cancelado cancelados cancelada canceladas cursando
concluido concluidos finalizado finalizados andamento mediana percentual proporcao taxa evolucao comparativo compare
relacao duracao tempo permanencia carga horaria mensal anual anualmente cota cotas orcamento gasto gastos custo custos
fomento fomentos recurso recursos proprio proprios sigiloso sigilosos inferido inferidos completo completos completa
completas cadastro cadastros vinculado vinculados vinculada vinculadas vinculo vinculos natureza naturezas modalidade
modalidades situacao situacoes categoria categorias subtipo subtipos nivel niveis idioma idiomas formacao formacoes
academica academicas obra obras coautoria coautorias autoria autorias veiculo veiculos link links codigo codigos
processo processos frente frentes tipo tipos
computacao inteligencia artificial engenharia engenharias robotica saude educacao ciencias exatas terra humanas sociais
agrarias biologicas letras artes direito fisica quimica matematica biologia historia geografia administracao economia
sistema sistemas informacao redes analise gestao controle automacao eletrica mecanica civil ambiental industrial
alimentos quimico
serra vitoria colatina cariacica guarapari aracruz linhares cachoeiro itapemirim vila velha mateus nova venecia santa
teresa alegre montanha itapina ibiracu piuma venda imigrante barra francisco centro serrano espirito federal instituto
brasil nacional externo externa outros outras cujo cuja dele dela deles delas esse essa esses essas este esta estes
estas isto isso aquilo aquele aquela meu minha nosso nossa
""".split())

MAX_TOKENS_PESSOA = 5
MAX_HOMONIMOS = 5
MAX_HOMONIMOS_TOKEN_UNICO = 2
MIN_LEN_TOKEN_UNICO_EXATO = 5
MIN_LEN_TOKEN_UNICO_FUZZY = 6
MIN_LEN_TOKEN_MULTI_FUZZY = 5
FUZZY_RATIO_MIN = 0.85


@dataclass(frozen=True)
class PessoaIndiceEntry:
    id_pessoa: object
    nome_canonico: str
    tokens: frozenset[str]
    onde: tuple[tuple[str, str, str], ...]  # (view, coluna_id, coluna_nome)


@dataclass
class IndicePessoas:
    versao: str = ""
    entries: list[PessoaIndiceEntry] = field(default_factory=list)
    por_token: dict[str, set[int]] = field(default_factory=dict)
    vocab: list[str] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.entries)

    def _hits_token(self, tok: str, *, min_len_fuzzy: int) -> tuple[set[int], float]:
        if tok in self.por_token:
            return self.por_token[tok], 1.0
        if len(tok) < min_len_fuzzy:
            return set(), 0.0
        first = tok[0]
        tok_len = len(tok)
        best_ratio = 0.0
        best_ids: set[int] = set()
        for cand in self.vocab:
            if len(cand) < min_len_fuzzy or cand[0] != first or abs(len(cand) - tok_len) > 2:
                continue
            ratio = difflib.SequenceMatcher(None, tok, cand).ratio()
            if ratio >= FUZZY_RATIO_MIN:
                if ratio > best_ratio + 1e-6:
                    best_ratio = ratio
                    best_ids = set(self.por_token[cand])
                elif abs(ratio - best_ratio) <= 1e-6:
                    best_ids |= self.por_token[cand]
        return best_ids, best_ratio


_cache_pessoas: dict[tuple[str, str, str], IndicePessoas] = {}
_cache_pessoas_lock = threading.Lock()


def invalidar_indice_pessoas() -> None:
    """Limpa o cache em memória do índice local de pessoas."""
    with _cache_pessoas_lock:
        _cache_pessoas.clear()


def _versao_arquivo(caminho: Path) -> str:
    try:
        st = caminho.stat()
        return f"{st.st_size}:{st.st_mtime_ns}"
    except OSError:
        return ""


def _coluna_id_para_nome(col_nome: str, colunas_view: set[str]) -> str | None:
    low = col_nome.lower()
    if low.startswith("nome_"):
        cand = f"id_pessoa_{low[5:]}"
    elif low.endswith("_nome"):
        cand = f"id_pessoa_{low[:-5]}"
    else:
        return None
    return cand if cand in colunas_view else None


def carregar_indice_pessoas(contexto, dados_path: str | Path | None = None) -> IndicePessoas:
    """Constrói o índice local de pessoas a partir de `local_search_columns` no `dados.db` (somente leitura)."""
    if contexto is None or not getattr(contexto, "views", None):
        return IndicePessoas()

    caminho = Path(dados_path) if dados_path is not None else Path(dados_db_path())
    versao = _versao_arquivo(caminho)
    if not versao:
        return IndicePessoas()

    pessoas: dict[object, dict[str, set]] = {}
    with connect_dados(read_policy_for(contexto), dados_path) as conn:
        for view_spec in contexto.views:
            vname = str(view_spec.get("name") or "").strip()
            local_cols = view_spec.get("local_search_columns") or []
            if not vname or not local_cols:
                continue
            colunas_view = {name.lower() for name, _ in visible_columns(contexto, vname, dados_path)}
            safe_v = vname.replace('"', '""')
            for col in local_cols:
                if str(col).lower() not in colunas_view:
                    continue
                id_col = _coluna_id_para_nome(str(col), colunas_view)
                if not id_col:
                    continue
                safe_id = id_col.replace('"', '""')
                safe_col = str(col).replace('"', '""')
                sql = (
                    f'SELECT DISTINCT "{safe_id}", "{safe_col}" FROM "{safe_v}" '
                    f'WHERE "{safe_id}" IS NOT NULL AND "{safe_col}" IS NOT NULL AND TRIM("{safe_col}") <> \'\''
                )
                for pid, pname in conn.execute(sql).fetchall():
                    nome_limpo = str(pname).strip()
                    if not nome_limpo or normalizar_texto(nome_limpo) in _NOMES_AUSENTES:
                        continue
                    slot = pessoas.setdefault(pid, {"nomes": set(), "onde": set()})
                    slot["nomes"].add(nome_limpo)
                    slot["onde"].add((vname.lower(), id_col, str(col).lower()))

    entries: list[PessoaIndiceEntry] = []
    por_token: dict[str, set[int]] = {}
    for pid, info in pessoas.items():
        # Prefere o nome completo mais longo (e acentuado/estável no desempate)
        canon = sorted(info["nomes"], key=lambda s: (-len(s), s))[0]
        tokens = frozenset(
            t
            for nome in info["nomes"]
            for t in re.findall(r"[a-z]+", normalizar_texto(nome))
            if t not in _CONECTORES_NOME and len(t) >= 2
        )
        if not tokens:
            continue
        idx = len(entries)
        entries.append(
            PessoaIndiceEntry(
                id_pessoa=pid,
                nome_canonico=canon,
                tokens=tokens,
                onde=tuple(sorted(info["onde"])),
            )
        )
        for tok in tokens:
            por_token.setdefault(tok, set()).add(idx)

    return IndicePessoas(versao=versao, entries=entries, por_token=por_token, vocab=sorted(por_token.keys()))


def indice_pessoas(contexto, dados_path: str | Path | None = None) -> IndicePessoas:
    """Índice de pessoas em memória cacheado por `(dados.db, versão, contexto)`."""
    if contexto is None:
        return IndicePessoas()
    caminho = Path(dados_path) if dados_path is not None else Path(dados_db_path())
    versao = _versao_arquivo(caminho)
    chave = (str(caminho.resolve()) if versao else str(caminho), versao, str(contexto.slug))
    with _cache_pessoas_lock:
        atual = _cache_pessoas.get(chave)
        if atual is not None:
            return atual
        novo = carregar_indice_pessoas(contexto, dados_path=dados_path)
        if len(_cache_pessoas) >= 8:
            _cache_pessoas.clear()
        _cache_pessoas[chave] = novo
        return novo


def resolver_pessoas(
    textos: list[str],
    indice: IndicePessoas,
    *,
    views: set[str] | None = None,
    termos_bloqueados: set[str] | None = None,
) -> list[dict]:
    """Identifica nomes de pessoas na pergunta usando o índice local (`id_pessoa` único ou homônimos)."""
    if not textos or len(indice) == 0:
        return []

    bloqueados = {normalizar_texto(t) for t in (termos_bloqueados or set()) if t}
    views_low = {v.lower() for v in views} if views is not None else None

    resultados: list[dict] = []
    assinaturas_vistas: set[tuple] = set()

    for texto in textos:
        palavras = re.findall(r"[a-z0-9]+", normalizar_texto(texto))
        n = len(palavras)
        usados: set[int] = set()

        for tamanho in range(min(MAX_TOKENS_PESSOA, n), 0, -1):
            for ini in range(n - tamanho + 1):
                indices_span = set(range(ini, ini + tamanho))
                if indices_span & usados:
                    continue
                span = palavras[ini : ini + tamanho]
                if any(w.isdigit() for w in span):
                    continue
                if span[0] in _CONECTORES_NOME or span[-1] in _CONECTORES_NOME:
                    continue
                sig = [w for w in span if w not in _CONECTORES_NOME]
                if not sig:
                    continue

                if tamanho == 1:
                    w = sig[0]
                    if len(w) < MIN_LEN_TOKEN_UNICO_EXATO or w in _NAO_PESSOA_TERMOS or w in bloqueados:
                        continue
                    ids, score = indice._hits_token(w, min_len_fuzzy=MIN_LEN_TOKEN_UNICO_FUZZY)
                    if not (1 <= len(ids) <= MAX_HOMONIMOS_TOKEN_UNICO):
                        continue
                else:
                    if any(w in _NAO_PESSOA_TERMOS or w in bloqueados for w in sig):
                        continue
                    conjuntos: list[set[int]] = []
                    score = 1.0
                    ok = True
                    for w in sig:
                        ids_w, sc_w = indice._hits_token(w, min_len_fuzzy=MIN_LEN_TOKEN_MULTI_FUZZY)
                        if not ids_w:
                            ok = False
                            break
                        conjuntos.append(ids_w)
                        score = min(score, sc_w)
                    if not ok:
                        continue
                    ids = set.intersection(*conjuntos)
                    if not (1 <= len(ids) <= MAX_HOMONIMOS):
                        continue

                candidatos: list[dict] = []
                for idx_entry in ids:
                    entry = indice.entries[idx_entry]
                    onde_filtrado = [
                        (v, cid, cnome)
                        for v, cid, cnome in entry.onde
                        if views_low is None or v in views_low
                    ]
                    if not onde_filtrado:
                        continue
                    candidatos.append(
                        {
                            "id_pessoa": entry.id_pessoa,
                            "nome_canonico": entry.nome_canonico,
                            "views": sorted({v for v, _, _ in onde_filtrado}),
                            "colunas_id": [
                                {"view": v, "coluna_id": cid, "coluna_nome": cnome}
                                for v, cid, cnome in onde_filtrado
                            ],
                        }
                    )
                if not candidatos:
                    continue
                candidatos.sort(
                    key=lambda c: (-len(c["views"]), normalizar_texto(c["nome_canonico"]), str(c["id_pessoa"]))
                )

                assinatura = tuple(sorted(str(c["id_pessoa"]) for c in candidatos))
                usados |= indices_span
                if assinatura in assinaturas_vistas:
                    continue
                assinaturas_vistas.add(assinatura)
                resultados.append(
                    {
                        "termo": " ".join(span),
                        "status": "unico" if len(candidatos) == 1 else "homonimos",
                        "confianca": round(float(score), 3),
                        "candidatos": candidatos,
                    }
                )

    return resultados


def bloco_pessoas(pessoas: list[dict]) -> str:
    """Formata pessoas resolvidas (`id_pessoa` único ou homônimos) para o prompt do `sql_generator`."""
    if not pessoas:
        return ""
    linhas: list[str] = []
    for p in pessoas:
        termo = p.get("termo", "")
        cands = p.get("candidatos") or []
        if not cands:
            continue
        if p.get("status") == "unico" and len(cands) == 1:
            c = cands[0]
            pid = c["id_pessoa"]
            onde = "; ".join(
                f"{m['view']}.{m['coluna_id']} = {pid} (exibir {m['coluna_nome']})"
                for m in (c.get("colunas_id") or [])
            )
            linhas.append(
                f"- \"{termo}\" → UNIQUE PERSON: {c['nome_canonico']} (id_pessoa = {pid}). "
                f"Has records ONLY in: {onde}. "
                f"Filter by exact id_pessoa_* = {pid} (do NOT guess LIKE on names, and do NOT expose id_pessoa_* in SELECT). "
                f"Check EVERY relevant view listed above where this person actually has records (e.g., for 'projetos' without specifying only research, include vfact_extensao_acao_resolved with tipo_acao LIKE 'Projeto' GROUP BY natureza alongside vfact_projeto_pesquisa_resolved)."
            )
        else:
            detalhes = []
            for idx, c in enumerate(cands, start=1):
                pid = c["id_pessoa"]
                onde = ", ".join(
                    f"{m['view']}.{m['coluna_id']}" for m in (c.get("colunas_id") or [])
                )
                detalhes.append(f"  {idx}. {c['nome_canonico']} (id_pessoa = {pid}) — records in: {onde}")
            ids_sql = ", ".join(str(c["id_pessoa"]) for c in cands)
            linhas.append(
                f"- \"{termo}\" → HOMONYMS DETECTED ({len(cands)} distinct people match — NEVER mix or merge them into one person; "
                f"filter with id_pessoa_* IN ({ids_sql}), ALWAYS include a `pessoa` column with the person's full name in SELECT, "
                f"and separate/group results by person):\n"
                + "\n".join(detalhes)
            )
    if not linhas:
        return ""
    return (
        "PEOPLE RESOLVED LOCALLY IN THE DATABASE (exact unified id_pessoa from local_search_columns; "
        "use id_pessoa_* ONLY in WHERE/JOIN/GROUP BY/COUNT(DISTINCT), NEVER in the final SELECT):\n"
        + "\n".join(linhas)
    )


def value_resolver(state: BiAgentState, embedder, dados_path: str | None = None) -> dict[str, object]:
    textos = [state["user_input"]]
    original = (state.get("pergunta_original") or "").strip()
    if original and original != state["user_input"].strip():
        textos.append(original)
    log_node_start("value_resolver", f"pergunta={state['user_input'][:120]!r}")

    indice = indice_valores()
    if not indice.disponivel:
        log_warning("value_resolver", f"Busca semântica desligada: {indice.motivo}")
    contexto = get_contexto(state.get("contexto_id"))
    views = set(contexto.view_names()) if contexto else None
    dicionario = dicionario_do_contexto(state.get("contexto_id"))
    papeis = detectar_papeis(textos, dicionario, views)
    try:
        valores = resolver_valores(textos, indice, embedder, sinonimos_do_contexto(state.get("contexto_id")), views)
    except Exception as exc:  # modelo local indisponível: segue sem valores, sem travar a pergunta
        log_warning("value_resolver", f"Falha ao resolver valores ({exc}); seguindo sem eles.")
        valores = []

    termos_bloqueados = {
        tok
        for v in valores
        if v.get("origem") in ("sinônimo", "idêntico")
        for tok in re.findall(r"[a-z0-9]+", normalizar_texto(v.get("termo", "")))
    }
    try:
        ind_pessoas = indice_pessoas(contexto, dados_path=dados_path)
        pessoas = resolver_pessoas(textos, ind_pessoas, views=views, termos_bloqueados=termos_bloqueados)
    except Exception as exc:
        log_warning("value_resolver", f"Falha ao resolver pessoas ({exc}); seguindo sem elas.")
        pessoas = []

    if valores:
        log_kv("value_resolver", "Valores reais", {
            "valores": [f"{v['similaridade']:.3f} {v['origem']} {v['termo']!r} → {v['coluna']}={v['valor']!r}" for v in valores]
        })
    if pessoas:
        log_kv("value_resolver", "Pessoas resolvidas", {
            "pessoas": [
                f"{p['status']} ({p['confianca']:.2f}) {p['termo']!r} → "
                + ", ".join(f"{c['nome_canonico']} (#{c['id_pessoa']}, {len(c['views'])}v)" for c in p["candidatos"])
                for p in pessoas
            ]
        })
    log_node_end("value_resolver", f"{len(valores)} valor(es), {len(papeis)} papel(is), {len(pessoas)} pessoa(s)")
    return {"valores_reais": valores, "papeis_reais": papeis, "pessoas_reais": pessoas}
