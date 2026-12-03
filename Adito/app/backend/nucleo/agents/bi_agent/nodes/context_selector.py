"""Seleciona apenas os domínios e views relevantes para a pergunta antes do `sql_generator`.

Opera de forma puramente determinística em 3 camadas (regra de UNIÃO + fallback):
1. Gatilhos léxicos (modo panorama, termos guarda-chuva, domínios diretos e pessoa/tema).
2. Evidências reais do pipeline (`valores_reais`, views dos exemplos quando em modo local, `sql_anterior`).
3. Fallback seguro para todas as views/módulos quando nenhum domínio específico é identificado.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from core.contexts import build_system_prompt, get_contexto
from core.rich_logging import log_kv, log_node_end, log_node_start

from ..state import BiAgentState

DOMAIN_VIEWS: dict[str, frozenset[str]] = {
    "extensao": frozenset({
        "vfact_extensao_acao_resolved",
        "vfact_extensao_equipe_execucao_resolved",
        "vfact_extensao_participacao_resolved",
    }),
    "pesquisa": frozenset({
        "vfact_projeto_pesquisa_resolved",
        "vfact_orientacao_bolsa_resolved",
    }),
    "lattes": frozenset({
        "vfact_producao_cientifica_resolved",
        "vfact_pesquisador_curriculo_resolved",
    }),
    "cnpq": frozenset({
        "vfact_grupo_pesquisa_membro_resolved",
    }),
}

ALL_IFES_VIEWS: frozenset[str] = frozenset().union(*DOMAIN_VIEWS.values())
VIEW_TO_DOMAIN: dict[str, str] = {v: d for d, vs in DOMAIN_VIEWS.items() for v in vs}
_CONTENT_DOMAINS: frozenset[str] = frozenset(DOMAIN_VIEWS.keys())

_PANORAMA_RE = re.compile(
    r"\b(?:panorama|visao\s+geral|resumo\s+geral|4\s+bases|8\s+(?:views|tabelas\s+fato))\b"
)
_TEMA_ABERTO_RE = re.compile(
    r"\b(?:quem\s+(?:trabalha|pesquisa|atua)|especialistas?\s+em|atuam?\s+(?:na\s+area|com\s+pesquisa\s+em))\b"
)
_HISTORICO_PESSOA_RE = re.compile(
    r"\b(?:historico|atuac(?:ao|oes)\s+(?:de|do|da)|perfil\s+completo|todas\s+as\s+frentes)\b"
)

_PROJETO_EXTENSAO_RE = re.compile(r"\bprojetos?\s+de\s+extensao\b")
_PROJETO_PESQUISA_RE = re.compile(r"\bprojetos?\s+de\s+pesquisa\b")
_PROJETO_SOLTO_RE = re.compile(r"\b(?:projetos?|iniciativas?)\b")
_SIGPESQ_EXCLUSIVO_RE = re.compile(
    r"\b(?:parecer|aplicada|basica|parceir\w*|bolsas?|orienta\w*|planos?\s+de\s+trabalho|"
    r"inferid\w*|complet\w*|investiment\w*|fomento\s+em\s+bolsas|duracao)\b"
)

_BOLSISTA_RE = re.compile(r"\bbolsistas?\b")
_BOLSISTA_PESQ_RE = re.compile(r"\bbolsistas?\s+de\s+pesquisa\b|\bic\b|\bpibic\w*|\bpibiti\b|\bpivic\w*|\bpiviti\b")
_BOLSISTA_EXT_RE = re.compile(r"\bbolsistas?\s+de\s+extensao\b")
_PRODUTIVIDADE_RE = re.compile(r"\b(?:produtividade|pq)\b")

_VOLUNTARIO_RE = re.compile(r"\bvoluntari[oa]s?\b")
_VOLUNTARIO_PESQ_RE = re.compile(r"\bvoluntari[oa]s?\s+de\s+pesquisa\b")
_VOLUNTARIO_EXT_RE = re.compile(r"\bvoluntari[oa]s?\s+de\s+extensao\b")

_COORDENADOR_RE = re.compile(r"\bcoordenador(?:es|a|as)?\b")
_COORD_PESQ_RE = re.compile(r"\bcoordenador(?:es|a|as)?\s+de\s+pesquisa\b")
_COORD_EXT_RE = re.compile(r"\bcoordenador(?:es|a|as)?\s+de\s+extensao\b")

_PARCERIA_RE = re.compile(r"\b(?:parceir\w*|empresas?)\b")

_DOMAIN_TRIGGERS: dict[str, re.Pattern[str]] = {
    "extensao": re.compile(
        r"\b(?:extensao|extensionistas?|src|acoes|acao|acao\s+pai|acoes\s+pai|acoes\s+vinculadas|"
        r"cursos?|eventos?|programas?\s+em\s+rede|prestacao\s+de\s+servico|publico\s+atendido|"
        r"pessoas\s+impactadas|inscrit[oa]s?|participantes?|participac(?:ao|oes)|certificados?|"
        r"carga\s+horaria|equipe\s+de\s+execucao|organizador(?:es|a|as)?|monitores?|monitoras?|"
        r"instrutor(?:es|a|as)?|palestrantes?|tutores?|tutoras?|relatorio\s+aprovado|"
        r"orgao\s+de\s+fomento|fomento\s+externo|cursando|reprovado|servidor(?:es)?)\b"
    ),
    "pesquisa": re.compile(
        r"\b(?:sigpesq|orientac(?:ao|oes)|orientador(?:es|a|as)?|orientand[oa]s?|bolsas?|"
        r"iniciacao\s+cientifica|planos?\s+de\s+trabalho|pibic\w*|pibiti|pivic\w*|piviti|"
        r"propos|finep|jtc|picti|agencia\s+financiadora|fapes|investiment\w*|orcament\w*|"
        r"gasto\w*|cota\s+mensal|valor\s+da\s+bolsa|cancelad[oa]s?|antecipad\w*|"
        r"pesquisa\s+aplicada|pesquisa\s+basica|parecer|diretoria|edital|editais|"
        r"relatorio\s+enviado|graduacao|ensino\s+medio|mestrado|especializacao|"
        r"inferid[oa]s?|cadastro\s+completo)\b"
    ),
    "lattes": re.compile(
        r"\b(?:lattes|curricul\w*|produc(?:ao|oes)\s+cientific\w*|publicac(?:ao|oes)|publicad\w*|"
        r"artigos?|periodic[oa]s?|congressos?|livros?|capitulos?|softwares?|patentes?|"
        r"autor(?:es|a|as|ias?)?|coautori\w*|obras?\s+(?:unicas?|cientific\w*)|"
        r"titulac(?:ao|oes)|doutor\w*|mestre\w*|idiomas?|formac(?:ao|oes)\s+academic\w*|"
        r"linhas?\s+de\s+atuacao|areas?\s+de\s+atuacao|veiculo\s+de\s+publicacao|"
        r"produtividade|pq|doi|issn|isbn)\b"
    ),
    "cnpq": re.compile(
        r"\b(?:cnpq|dgp|grupos?\s+de\s+pesquisa|grupos?\s+certificados?|grupos?\s+excluidos?|"
        r"lider(?:es)?|membros?\s+ativos?|egress[oa]s?|integrantes?|em\s+preenchimento|"
        r"tempo\s+de\s+(?:atuacao|permanencia)|pesquisador(?:es|a|as)?)\b"
    ),
}

_PROPER_NAME_SEQ_RE = re.compile(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+(?:\s+(?:da|de|do|das|dos|e)\s+|\s+)[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+\b")
_GRUPO_CERTIFICADO_RE = re.compile(r"\bgrupos?\s+(?:de\s+pesquisa\s+)?certificados?\b")
_BOLSA_PRODUTIVIDADE_RE = re.compile(r"\bbolsas?\s+de\s+produtividade\b")
_NON_PERSON_PHRASES: frozenset[str] = frozenset({
    "campus serra", "campus vitoria", "campus colatina", "campus cariacica", "campus guarapari",
    "campus aracruz", "campus linhares", "campus cachoeiro", "cachoeiro de itapemirim",
    "vila velha", "sao mateus", "nova venecia", "santa teresa", "barra de sao francisco",
    "centro serrano", "espirito santo", "instituto federal", "pesquisa aplicada", "pesquisa basica",
    "iniciacao cientifica", "ensino medio", "grupos de pesquisa", "grupo de pesquisa",
    "projetos de pesquisa", "projetos de extensao", "acoes de extensao", "curriculo lattes",
    "producao cientifica", "panorama geral", "inteligencia artificial", "ciencia da computacao",
})
_PESSOA_PARTICIPACAO_RE = re.compile(r"\b(?:participou|participa|atuou|atua|fez|coordenou|coordena|orientou|orienta|publicou|publica)\b")
_VIEW_NAME_RE = re.compile(r"\bvfact_[a-z_]+_resolved\b")

_FOLLOWUP_START_RE = re.compile(r"^(?:e\s+|mas\s+|agora\s+|tambem\s+|so\s+|apenas\s+|ja\s+em\s+)")
_FOLLOWUP_ANAPHORA_RE = re.compile(
    r"\b(?:desses|dessas|esses|essas|deles|delas|disso|nisso|destes|destas|"
    r"mesmo|mesmos|anterior|acima|em\s+grafico|no\s+grafico|transforme\s+em\s+grafico)\b"
)
_DOMAIN_NOUN_RE = re.compile(
    r"\b(?:projetos?|acoes|acao|bolsas?|bolsistas?|voluntari[oa]s?|pesquisador(?:es|a|as)?|"
    r"grupos?|artigos?|produc(?:ao|oes)|curricul\w*|lattes|panorama|extensao|"
    r"orientac(?:ao|oes)|coordenador(?:es|a|as)?|parceir\w*|empresas?|extensionistas?)\b"
)


def is_followup_question(raw_text: str) -> bool:
    """Identifica se a pergunta depende do turno anterior (elíptica/anafórica) ou se é autossuficiente."""
    q = _norm(raw_text)
    if not q:
        return True
    if _FOLLOWUP_START_RE.search(q) or _FOLLOWUP_ANAPHORA_RE.search(q):
        return True
    if len(q.split()) <= 3 and not _DOMAIN_NOUN_RE.search(q):
        return True
    return False


def _norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text or "")
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_text.lower()).strip()


def _looks_like_person_name(raw_text: str) -> bool:
    for match in _PROPER_NAME_SEQ_RE.finditer(raw_text or ""):
        candidate = _norm(match.group(0))
        if candidate not in _NON_PERSON_PHRASES:
            return True
    return False


def _extract_views_from_sql_text(text: str) -> set[str]:
    return set(_VIEW_NAME_RE.findall((text or "").lower()))


def select_domains_and_views(
    question: str,
    available_views: Iterable[str] | None,
    *,
    pergunta_original: str = "",
    valores_reais: list[dict[str, Any]] | None = None,
    retrieved_schema: str = "",
    exemplos_modo: str = "",
    sql_anterior: str = "",
) -> tuple[set[str], set[str], str]:
    """Determina `(active_domains, selected_views, mode)` aplicando união de sinais e fallback."""
    available = {v.lower() for v in (available_views or ()) if v}
    if len(available & ALL_IFES_VIEWS) < 2:
        return set(), available, "passthrough"

    has_original = bool((pergunta_original or "").strip())
    followup = is_followup_question(pergunta_original) if has_original else is_followup_question(question)
    primary_text = (
        (pergunta_original or "").strip()
        if (has_original and not followup)
        else f"{question or ''} {pergunta_original or ''}".strip()
    )
    q = _norm(primary_text)

    if _PANORAMA_RE.search(q):
        return {"core", "transversal"}, set(ALL_IFES_VIEWS & available), "panorama"

    domains: set[str] = set()

    # Camada 1A — Termos guarda-chuva obrigatórios
    if _PROJETO_SOLTO_RE.search(q):
        has_ext = bool(_PROJETO_EXTENSAO_RE.search(q))
        has_pesq = bool(_PROJETO_PESQUISA_RE.search(q))
        if has_ext and not has_pesq:
            domains.add("extensao")
        elif has_pesq and not has_ext:
            if _SIGPESQ_EXCLUSIVO_RE.search(q):
                domains.add("pesquisa")
            else:
                domains.update({"pesquisa", "extensao", "transversal"})
        else:
            domains.update({"pesquisa", "extensao", "transversal"})

    if _BOLSISTA_RE.search(q):
        if _PRODUTIVIDADE_RE.search(q):
            domains.add("lattes")
        elif _BOLSISTA_PESQ_RE.search(q) and not _BOLSISTA_EXT_RE.search(q):
            domains.add("pesquisa")
        elif _BOLSISTA_EXT_RE.search(q) and not _BOLSISTA_PESQ_RE.search(q):
            domains.add("extensao")
        else:
            domains.update({"pesquisa", "extensao", "transversal"})

    if _VOLUNTARIO_RE.search(q):
        if _VOLUNTARIO_PESQ_RE.search(q) and not _VOLUNTARIO_EXT_RE.search(q):
            domains.add("pesquisa")
        elif _VOLUNTARIO_EXT_RE.search(q) and not _VOLUNTARIO_PESQ_RE.search(q):
            domains.add("extensao")
        else:
            domains.update({"pesquisa", "extensao", "transversal"})

    if _COORDENADOR_RE.search(q):
        if _COORD_PESQ_RE.search(q) and not _COORD_EXT_RE.search(q):
            domains.add("pesquisa")
        elif _COORD_EXT_RE.search(q) and not _COORD_PESQ_RE.search(q):
            domains.add("extensao")
        else:
            domains.update({"pesquisa", "extensao", "transversal"})

    if _PARCERIA_RE.search(q):
        domains.update({"pesquisa", "cnpq", "transversal"})

    if _TEMA_ABERTO_RE.search(q) or _HISTORICO_PESSOA_RE.search(q):
        domains.update(_CONTENT_DOMAINS | {"transversal"})

    # Camada 1B — Gatilhos diretos por domínio
    for dom, pattern in _DOMAIN_TRIGGERS.items():
        target = q
        if dom == "extensao":
            target = _GRUPO_CERTIFICADO_RE.sub(" ", target)
        elif dom == "pesquisa":
            target = _BOLSA_PRODUTIVIDADE_RE.sub(" ", target)
        if pattern.search(target):
            domains.add(dom)

    # Pessoa específica mencionada (ex.: "de quais projetos X participou?")
    if _looks_like_person_name(primary_text) and (_PESSOA_PARTICIPACAO_RE.search(q) or not (domains & _CONTENT_DOMAINS)):
        domains.update(_CONTENT_DOMAINS | {"transversal"})

    # Camada 2 — Evidências reais do próprio pipeline (apenas soma)
    for item in valores_reais or []:
        for view in item.get("views") or []:
            dom = VIEW_TO_DOMAIN.get(str(view).lower())
            if dom:
                domains.add(dom)

    if exemplos_modo == "modelo local" and retrieved_schema:
        for view in _extract_views_from_sql_text(retrieved_schema):
            dom = VIEW_TO_DOMAIN.get(view)
            if dom:
                domains.add(dom)

    if sql_anterior and followup:
        for view in _extract_views_from_sql_text(sql_anterior):
            dom = VIEW_TO_DOMAIN.get(view)
            if dom:
                domains.add(dom)

    content_domains = domains & _CONTENT_DOMAINS
    if len(content_domains) >= 2:
        domains.add("transversal")

    # Camada 3 — Fallback seguro se nenhum domínio foi identificado
    if not content_domains:
        return (
            {"core", "transversal", *_CONTENT_DOMAINS},
            set(ALL_IFES_VIEWS & available),
            "fallback_all",
        )

    selected_views = {
        view for dom in content_domains for view in DOMAIN_VIEWS[dom]
    } & available
    return {"core"} | domains, selected_views, "modular"


def context_selector(state: BiAgentState, dados_path: str | None = None) -> dict[str, Any]:
    """Monta o `system_prompt` modular para o `sql_generator` mantendo fallback seguro."""
    contexto = get_contexto(state.get("contexto_id"))
    if contexto is None or not contexto.rules or "<!-- domain:" not in contexto.rules.lower():
        return {}

    log_node_start("context_selector", f"pergunta={state.get('user_input', '')[:100]!r}")
    active_domains, selected_views, mode = select_domains_and_views(
        state.get("user_input", ""),
        state.get("allowed_views") or contexto.view_names(),
        pergunta_original=state.get("pergunta_original") or "",
        valores_reais=state.get("valores_reais") or [],
        retrieved_schema=state.get("retrieved_schema") or "",
        exemplos_modo=state.get("exemplos_modo") or "",
        sql_anterior=state.get("sql_anterior") or "",
    )

    if mode in ("passthrough", "fallback_all"):
        log_node_end("context_selector", f"mode={mode} (contexto completo)")
        return {
            "active_domains": sorted(active_domains),
            "selected_views": sorted(selected_views),
            "context_expanded": True,
        }

    modular_prompt = build_system_prompt(
        contexto,
        dados_path,
        allowed_views=selected_views,
        active_domains=active_domains,
    )
    extra_prompt = (state.get("extra_system_prompt") or "").strip()
    if extra_prompt:
        modular_prompt = f"{modular_prompt}\n\n{extra_prompt}"

    log_kv(
        "bi",
        "Contexto modular selecionado",
        {
            "mode": mode,
            "domains": sorted(active_domains),
            "views": sorted(selected_views),
            "chars": len(modular_prompt),
        },
    )
    log_node_end("context_selector", f"mode={mode} domains={len(active_domains)} views={len(selected_views)}")
    return {
        "system_prompt": modular_prompt,
        "active_domains": sorted(active_domains),
        "selected_views": sorted(selected_views),
        "context_expanded": False,
    }
