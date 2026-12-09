"""Acha na pergunta os valores reais do banco (campus, programa, área, título...) sem chamar LLM.

Substitui o resolvedor ReAct e o rewriter: a pergunta não é mais reescrita. Os valores encontrados
entram no prompt do gerador como um bloco à parte, e o modelo decide se usa.

Passos, todos locais e determinísticos:
1. quebra a pergunta em trechos de 1 a 4 palavras (sem números e sem palavras de métrica nas pontas);
2. sinônimos e siglas do contexto (`semantic_dictionary.json`, com fallback para `sinonimos.json`), por texto normalizado;
3. valor idêntico ao do catálogo (sem acento e sem caixa);
4. o resto vai num lote só para o modelo local e é comparado por cosseno com os vetores do dados.db.
Trechos que se sobrepõem ficam com o de maior similaridade.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Container
from functools import lru_cache
from pathlib import Path

from analytics_index.valores import indice_valores, normalizar_texto, parecido_em_letras
from core.contexts import get_contexto
from core.datastore import REPO_APP_DIR, data_dir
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
def _dicionario_do_arquivo(caminho: str, mtime: float) -> dict:
    """Lê `semantic_dictionary.json` ou `sinonimos.json` legado."""
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def _mapa_sinonimos(raw: dict) -> dict[str, list[dict]]:
    """termo normalizado → [{"coluna", "valores", "views"}]."""
    entradas = raw.get("sinonimos_valores")
    if entradas is None:
        entradas = raw.get("sinonimos", [])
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
def _sinonimos_do_arquivo(caminho: str, mtime: float) -> dict[str, list[dict]]:
    """termo normalizado → [{"coluna", "valores", "views"}]."""
    return _mapa_sinonimos(_dicionario_do_arquivo(caminho, mtime))


def _arquivo_dicionario(contexto_id) -> Path | None:
    contexto = get_contexto(contexto_id)
    if contexto is None:
        return None
    for base in (data_dir() / "contexts", REPO_APP_DIR / "contexts"):
        for nome in ("semantic_dictionary.json", "sinonimos.json"):
            arquivo = base / contexto.slug / nome
            if arquivo.exists():
                return arquivo
    return None


def dicionario_do_contexto(contexto_id) -> dict:
    arquivo = _arquivo_dicionario(contexto_id)
    if arquivo is None:
        return {}
    return _dicionario_do_arquivo(str(arquivo), arquivo.stat().st_mtime)


def sinonimos_do_contexto(contexto_id) -> dict[str, list[dict]]:
    arquivo = _arquivo_dicionario(contexto_id)
    if arquivo is None:
        return {}
    return _sinonimos_do_arquivo(str(arquivo), arquivo.stat().st_mtime)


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
                    f"ou campus LIKE '%{literal}%' (views do SRC: acao / equipe / participacao){onde}"
                )
            elif has_multi:
                linhas.append(f"- \"{v['termo']}\" → campus LIKE '%{literal}%'{onde}")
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


def value_resolver(state: BiAgentState, embedder) -> dict[str, object]:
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
    if valores:
        log_kv("value_resolver", "Valores reais", {
            "valores": [f"{v['similaridade']:.3f} {v['origem']} {v['termo']!r} → {v['coluna']}={v['valor']!r}" for v in valores]
        })
    log_node_end("value_resolver", f"{len(valores)} valor(es), {len(papeis)} papel(is)")
    return {"valores_reais": valores, "papeis_reais": papeis}
