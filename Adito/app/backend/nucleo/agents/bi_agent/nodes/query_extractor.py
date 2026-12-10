"""Escolhe os exemplos SQL mais próximos da pergunta, com o modelo de embedding local.

Executa após `context_selector`: quando um subconjunto de views é selecionado, filtra e prioriza
os exemplos de `examples.json` (e itens manuais da Base de conhecimento) cujas views são compatíveis
com `selected_views`, com fallback para o pool completo se houver menos de `MIN_EXEMPLOS` compatíveis.
Os exemplos são embedados na máquina do usuário (só a pergunta), com cache em memória: nenhuma chamada de API.
"""
from collections.abc import Collection
import hashlib
import json
import logging
import re
import unicodedata

import numpy as np

from core.contexts import ORIGEM_MANUAL, get_contexto
from core.datastore import REPO_APP_DIR, data_dir
from core.db import to_db_id
from core.records import KnowledgeItem
from core.rich_logging import log_kv, log_node_end, log_node_start, log_warning

from ..config import KNOWLEDGE_LABELS
from ..state import BiAgentState

logger = logging.getLogger(__name__)

MAX_EXEMPLOS = 4
MIN_EXEMPLOS = 2
# Fica quem estiver a até MARGEM do melhor (cosseno). Relativo, então não depende da escala do modelo.
MARGEM_EXEMPLOS = 0.10
# Bônus para exemplos compatíveis com `selected_views`: maior quando cobrem exatamente o conjunto selecionado.
VIEW_EXACT_MATCH_BOOST = 0.05
VIEW_SUBSET_BOOST = 0.02
FALLBACK_EXEMPLOS = 8
FALLBACK_LEXICO_EXEMPLOS = 3
MANUAL_LIMIT = 10
MANUAL_MAX_CHARS = 800

_VIEW_NAME_RE = re.compile(r"\bvfact_[a-z_]+_resolved\b")

_STOPWORDS_LEXICO = frozenset({
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "no", "na", "nos", "nas",
    "que", "qual", "quais", "quanto", "quantos", "quantas", "existem", "existe", "tem", "possui",
    "para", "com", "por", "um", "uma", "ao", "todo", "ifes", "campus", "me", "mostre", "liste",
    "sao", "foi", "foram", "ja",
})


def _extract_views_from_sql(sql_or_text: str) -> set[str]:
    return set(_VIEW_NAME_RE.findall((sql_or_text or "").lower()))


def _views_do_exemplo(ex: dict) -> set[str]:
    raw = ex.get("views")
    if raw is not None:
        return {str(v).strip().lower() for v in raw if v and str(v).strip()}
    return _extract_views_from_sql(ex.get("texto", ""))


def filtrar_exemplos_por_views(
    exemplos: list[dict],
    selected_views: Collection[str] | None,
    available_views: Collection[str] | None = None,
) -> tuple[list[dict], bool]:
    """Filtra exemplos que intersectam `selected_views` quando há recorte modular e >= MIN_EXEMPLOS compatíveis."""
    if not exemplos or not selected_views:
        return exemplos, False

    sel = {str(v).strip().lower() for v in selected_views if v and str(v).strip()}
    if not sel:
        return exemplos, False

    if available_views:
        avail = {str(v).strip().lower() for v in available_views if v and str(v).strip()}
        if avail and sel >= avail:
            return exemplos, False

    compativeis = [
        ex for ex in exemplos
        if not (ex_views := _views_do_exemplo(ex)) or bool(ex_views & sel)
    ]
    if len(compativeis) >= MIN_EXEMPLOS:
        return compativeis, True
    return exemplos, False


def _tokens_e_radicais(texto: str) -> tuple[set[str], set[str]]:
    decomposed = unicodedata.normalize("NFKD", texto or "")
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()
    raw = [t for t in re.findall(r"[a-z0-9]+", ascii_text) if t not in _STOPWORDS_LEXICO and len(t) >= 2]
    exatos: set[str] = set()
    radicais: set[str] = set()
    for tok in raw:
        norm_tok = tok[:-1] if tok.endswith("s") and len(tok) >= 5 else tok
        exatos.add(norm_tok)
        if len(norm_tok) >= 6:
            radicais.add(norm_tok[:6])
        else:
            radicais.add(norm_tok)
    return exatos, radicais


def escolher_exemplos_lexicos(
    pergunta: str,
    exemplos: list[dict],
    limite: int = FALLBACK_LEXICO_EXEMPLOS,
    selected_views: Collection[str] | None = None,
) -> list[dict]:
    """Ranking léxico determinístico por overlap de termos e radicais quando não há modelo local."""
    if len(exemplos) <= limite:
        return exemplos
    q_exatos, q_radicais = _tokens_e_radicais(pergunta)
    if not q_exatos and not q_radicais:
        return exemplos[:limite]

    sel = {str(v).strip().lower() for v in (selected_views or ()) if v and str(v).strip()}
    denom = float(2 * len(q_exatos) + len(q_radicais) or 1)
    ranqueados: list[tuple[float, float, int, dict]] = []
    for idx, ex in enumerate(exemplos):
        ex_exatos, ex_radicais = _tokens_e_radicais(ex["pergunta"])
        score_bruto = 2 * len(q_exatos & ex_exatos) + len(q_radicais & ex_radicais)
        sim = score_bruto / denom
        ex_views = _views_do_exemplo(ex)
        boost = 0.0
        if sel and score_bruto > 0 and ex_views:
            if ex_views == sel:
                boost = 0.08
            elif ex_views < sel:
                boost = 0.04
        ranqueados.append((sim + boost, sim, -idx, ex))

    ranqueados.sort(key=lambda item: (item[0], item[2]), reverse=True)
    if ranqueados[0][1] <= 0.0:
        return exemplos[:limite]
    return [{**ex, "similaridade": float(sim)} for _, sim, _, ex in ranqueados[:limite]]


def _ids(tenant_id, contexto_id) -> list:
    try:
        cid = to_db_id(contexto_id)
    except ValueError:
        cid = None
    return [cid, to_db_id(tenant_id)]


def _exemplos_do_arquivo(contexto_id) -> list[dict]:
    contexto = get_contexto(contexto_id)
    if contexto is None:
        return []
    for base in (data_dir() / "contexts", REPO_APP_DIR / "contexts"):
        arquivo = base / contexto.slug / "examples.json"
        if arquivo.exists():
            try:
                itens = json.loads(arquivo.read_text(encoding="utf-8"))
            except ValueError:
                return []
            return [
                {
                    "pergunta": ex["question"],
                    "texto": f"Pergunta: {ex['question']}\nSQL: {ex['sql']}",
                    "views": sorted(_extract_views_from_sql(ex["sql"])),
                }
                for ex in itens
                if "question" in ex and "sql" in ex
            ]
    return []


def _itens_manuais(tenant_id, contexto_id) -> list[KnowledgeItem]:
    try:
        return KnowledgeItem.select(
            "(contexto_id = ? OR contexto_id IS NULL) AND tenant_id = ? "
            "AND (COALESCE(json_extract(metadata, '$.source'), '') = ? OR contexto_id IS NULL)",
            [*_ids(tenant_id, contexto_id), ORIGEM_MANUAL],
            order="created_at DESC, rowid DESC",
            limit=MANUAL_LIMIT,
        )
    except Exception as exc:
        logger.warning("Falha ao carregar itens manuais: %s", exc)
        return []


def _conhecimento_manual(itens: list[KnowledgeItem], system_prompt: str) -> str:
    """Esquema e regras postos à mão no painel vão inteiros (cortados), como as regras do contexto."""
    por_tipo: dict[str, list[str]] = {}
    for item in itens:
        texto = (item.content or "").strip()
        if item.item_type == "query_example" or not texto or texto in system_prompt:
            continue
        por_tipo.setdefault(item.item_type, []).append(texto[:MANUAL_MAX_CHARS])
    return "\n\n".join(
        f"### {KNOWLEDGE_LABELS.get(tipo, tipo)} (manual)\n" + "\n\n".join(textos)
        for tipo, textos in por_tipo.items()
    )


_cache_vetores: dict[str, np.ndarray] = {}


def _vetores(embedder, textos: list[str]) -> np.ndarray:
    """Vetores dos exemplos, embedados uma vez por texto e modelo."""
    chave = lambda t: hashlib.sha256(f"{embedder.modelo.chave}\n{t}".encode()).hexdigest()
    faltam = [t for t in textos if chave(t) not in _cache_vetores]
    if faltam:
        for texto, vetor in zip(faltam, embedder.matriz(faltam)):
            _cache_vetores[chave(texto)] = vetor
    return np.vstack([_cache_vetores[chave(t)] for t in textos])


def escolher_exemplos(
    embedder,
    pergunta: str,
    exemplos: list[dict],
    selected_views: Collection[str] | None = None,
) -> list[dict]:
    if len(exemplos) <= MIN_EXEMPLOS:
        return exemplos
    matriz = _vetores(embedder, [ex["pergunta"] for ex in exemplos])
    sims = matriz @ embedder.matriz([pergunta], pergunta=True)[0]
    scores = sims.astype(float).copy()
    sel = {str(v).strip().lower() for v in (selected_views or ()) if v and str(v).strip()}
    if sel:
        for idx, ex in enumerate(exemplos):
            ex_views = _views_do_exemplo(ex)
            if not ex_views:
                continue
            if ex_views == sel:
                scores[idx] += VIEW_EXACT_MATCH_BOOST
            elif ex_views < sel:
                scores[idx] += VIEW_SUBSET_BOOST

    ordem = np.argsort(-scores)
    melhor = scores[ordem[0]]
    escolhidos = [i for i in ordem[:MAX_EXEMPLOS] if scores[i] >= melhor - MARGEM_EXEMPLOS]
    escolhidos = escolhidos if len(escolhidos) >= MIN_EXEMPLOS else list(ordem[:MIN_EXEMPLOS])
    return [{**exemplos[i], "similaridade": float(sims[i])} for i in escolhidos]


def query_extractor(state: BiAgentState, embedder) -> dict[str, str]:
    pergunta = state["user_input"]
    log_node_start("extractor", f"pergunta={pergunta[:100]!r}")
    tenant_id, contexto_id = state["tenant_id"], state.get("contexto_id")
    system_prompt = state.get("system_prompt") or ""
    selected_views = state.get("selected_views") or []
    allowed_views = state.get("allowed_views") or []

    manuais = _itens_manuais(tenant_id, contexto_id)
    exemplos = _exemplos_do_arquivo(contexto_id) + [
        {
            "pergunta": (item.metadata or {}).get("question") or item.content,
            "texto": item.content,
            "views": sorted(_extract_views_from_sql((item.metadata or {}).get("sql") or item.content)),
        }
        for item in manuais
        if item.item_type == "query_example"
    ]

    candidatos, filtrado_por_views = filtrar_exemplos_por_views(exemplos, selected_views, allowed_views)
    views_prioridade = selected_views if filtrado_por_views else None

    escolhidos = escolher_exemplos_lexicos(
        pergunta,
        candidatos,
        limite=FALLBACK_LEXICO_EXEMPLOS,
        selected_views=views_prioridade,
    )
    modo = "léxico local"
    if embedder is not None and candidatos:
        try:
            escolhidos = escolher_exemplos(embedder, pergunta, candidatos, selected_views=views_prioridade)
            modo = "modelo local"
        except Exception as exc:  # modelo ainda não baixado ou corrompido: segue com o ranking léxico
            log_warning("extractor", f"Modelo local indisponível ({exc}); usando ranking léxico ({FALLBACK_LEXICO_EXEMPLOS} exemplos).")

    partes = []
    if escolhidos:
        partes.append(f"### {KNOWLEDGE_LABELS['query_example']}\n" + "\n\n".join(ex["texto"] for ex in escolhidos))
    manual = _conhecimento_manual(manuais, system_prompt)
    if manual:
        partes.append(manual)
    contexto = "\n\n".join(partes)
    log_kv(
        "bi",
        "Exemplos escolhidos",
        {
            "filtrado_por_views": filtrado_por_views,
            "candidatos": f"{len(candidatos)}/{len(exemplos)}",
            "exemplos": [f"{ex.get('similaridade', 0):.3f} {ex['pergunta'][:80]}" for ex in escolhidos],
        },
    )
    log_node_end("extractor", f"{len(escolhidos)} exemplo(s), {len(contexto)} chars ({modo})")
    return {"retrieved_schema": contexto, "exemplos_modo": modo}
