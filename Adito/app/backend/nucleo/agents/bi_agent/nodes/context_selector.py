"""Seleciona as views relevantes para a pergunta antes do `query_extractor` e do `sql_generator`.

Opção B pura (sem atalhos condicionais):
1. Quando o contexto possui `mapper.json` e ao menos 2 views disponíveis, executa 1 chamada curta
   de LLM estruturada (`ViewSelection`) lendo o índice leve das views + evidências do `value_resolver`
   (`valores_reais` e `papeis_reais`) + views de `sql_anterior`.
2. Faz união conservadora com:
   - `padroes_multiview` de `semantic_dictionary.json` (garante padrões multi-view obrigatórios);
   - views referenciadas em `sql_anterior` (preserva contexto em follow-ups).
3. Se o LLM falhar ou retornar lista vazia (exceto cancelamento cooperativo), aplica fallback seguro
   para todas as views disponíveis (`context_expanded=True`).
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agents.config import bind_structured_output
from core.contexts import build_system_prompt, get_contexto, has_modular_rules, load_mapper
from core.rich_logging import log_kv, log_node_end, log_node_start, log_warning

from ..cancellation import BIAgentCancelled, check_cancelled
from ..state import BiAgentState
from .value_resolver import dicionario_do_contexto

_VIEW_NAME_RE = re.compile(r"\bvfact_[a-z_]+_resolved\b")

SELECTOR_SYSTEM_PROMPT = """Você é o seletor de views analíticas do Adito (SQLite).
Sua única tarefa é escolher os nomes técnicos exatos das views do catálogo necessárias para responder à pergunta do usuário.

Regras:
1. Retorne APENAS nomes técnicos exatos listados no catálogo abaixo.
2. Seja conservador na dúvida: inclua a view se houver chance real de ela ser necessária (omitir uma view relevante causa erro ou resposta incompleta).
3. Termos gerais sem especificar uma única base (ex.: "projetos" sem "de pesquisa"/"de extensão", "bolsistas", "pesquisadores" sem "ativos", "coordenadores", "voluntários", "parcerias", "participação em extensão", "panorama geral") exigem TODAS as views correspondentes.
4. "projeto de pesquisa" / "projetos de pesquisa" usa apenas vfact_projeto_pesquisa_resolved (não adicione vfact_extensao_acao_resolved, salvo se o usuário também pedir extensão/SRC).
5. "pesquisadores ativos" refere-se a vfact_grupo_pesquisa_membro_resolved; "pesquisadores" (geral) exige vfact_grupo_pesquisa_membro_resolved e vfact_pesquisador_curriculo_resolved.
6. Quando houver pessoas identificadas na base (`Pessoas identificadas na base`), priorize as views onde essas pessoas realmente têm registros e que atendem ao tema pedido (por exemplo, se a pergunta pede projetos de uma pessoa que atua em `vfact_extensao_acao_resolved` ou `vfact_extensao_equipe_execucao_resolved`, inclua essas views; se pede histórico completo ou "tudo que X fez", inclua todas as views onde os candidatos têm registros).
7. Quando houver papel genérico detectado (ex.: professor/docente, servidor, discente) combinado com tema, ranking ou relevância, inclua as views mapeadas relevantes ao pedido.
8. Em perguntas de continuação com views da consulta anterior, mantenha as views anteriores e acrescente novas apenas se o pedido exigir.
9. Valores globais presentes em todas as views (como nome de campus) servem de filtro e NÃO obrigam a selecionar todas as views sozinhos.

CATÁLOGO DE VIEWS:
{catalog}"""


class ViewSelection(BaseModel):
    views: list[str] = Field(
        default_factory=list,
        description=(
            "Lista exata dos nomes técnicos das views do catálogo necessárias para responder à pergunta "
            "(ex.: ['vfact_projeto_pesquisa_resolved'])."
        ),
    )


def _norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text or "")
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_text.lower()).strip()


def _extract_views_from_sql_text(text: str) -> set[str]:
    return set(_VIEW_NAME_RE.findall((text or "").lower()))


def _matches_phrase(norm_text: str, phrase: str) -> bool:
    norm_phrase = _norm(phrase)
    if not norm_phrase:
        return False
    return bool(re.search(rf"\b{re.escape(norm_phrase)}\b", norm_text))


def select_views_from_padroes_multiview(
    question: str,
    dicionario: dict | None,
    available_views: Iterable[str] | None,
) -> set[str]:
    """Retorna as views exigidas pelos `padroes_multiview` do `semantic_dictionary.json`."""
    available = {str(v).strip().lower() for v in (available_views or ()) if v and str(v).strip()}
    if not available or not dicionario:
        return set()
    q = _norm(question)
    if not q:
        return set()

    selected: set[str] = set()
    for padrao in dicionario.get("padroes_multiview") or []:
        if not isinstance(padrao, dict):
            continue
        termos = padrao.get("termos") or []
        if not any(_matches_phrase(q, t) for t in termos):
            continue
        exclusoes = padrao.get("excluir_se_contem") or []
        if any(_matches_phrase(q, ex) for ex in exclusoes):
            continue
        for view in padrao.get("views") or []:
            v = str(view).strip().lower()
            if v in available:
                selected.add(v)
    return selected


def format_mapper_catalog(mapper: dict, available_views: set[str]) -> str:
    """Formata o índice leve do `mapper.json` para o prompt curto do seletor."""
    lines: list[str] = []
    for entry in mapper.get("views") or []:
        if not isinstance(entry, dict):
            continue
        view = str(entry.get("view") or "").strip().lower()
        if not view or view not in available_views:
            continue
        nome = str(entry.get("nome_amigavel") or view).strip()
        grao = str(entry.get("grao") or "").strip()
        desc = str(entry.get("descricao_curta") or "").strip()
        termos = ", ".join(str(t).strip() for t in (entry.get("termos_usuario") or []) if str(t).strip())
        joins = "; ".join(str(j).strip() for j in (entry.get("joins_permitidos") or []) if str(j).strip())
        partes = [f"- {view} ({nome}): {desc}"]
        if grao:
            partes.append(f"  Grão: {grao}")
        if termos:
            partes.append(f"  Termos: {termos}")
        if joins:
            partes.append(f"  Joins: {joins}")
        lines.append("\n".join(partes))
    return "\n".join(lines)


def _build_selector_human_prompt(
    question: str,
    available_views: set[str],
    *,
    pergunta_original: str = "",
    valores_reais: list[dict[str, Any]] | None = None,
    papeis_reais: list[dict[str, Any]] | None = None,
    pessoas_reais: list[dict[str, Any]] | None = None,
    sql_anterior: str = "",
) -> str:
    partes: list[str] = [f"Pergunta: {(question or '').strip()}"]
    orig = (pergunta_original or "").strip()
    if orig and orig != (question or "").strip():
        partes.append(f"Pergunta original do usuário: {orig}")

    if papeis_reais:
        linhas_papeis: list[str] = []
        for papel in papeis_reais:
            views_map = sorted({
                str(m.get("view", "")).strip().lower()
                for m in (papel.get("mapeamento") or [])
                if str(m.get("view", "")).strip().lower() in available_views
            })
            views_comp = sorted({
                str(m.get("view", "")).strip().lower()
                for m in (papel.get("metricas_complementares") or [])
                if str(m.get("view", "")).strip().lower() in available_views
            })
            detalhe = f"views principais: {', '.join(views_map)}" if views_map else ""
            if views_comp:
                detalhe = f"{detalhe}; complementares: {', '.join(views_comp)}" if detalhe else f"complementares: {', '.join(views_comp)}"
            linhas_papeis.append(f"- {papel.get('papel', '')}: {detalhe}")
        if linhas_papeis:
            partes.append("Papéis detectados:\n" + "\n".join(linhas_papeis))

    if pessoas_reais:
        linhas_pessoas: list[str] = []
        for pessoa in pessoas_reais:
            status = "homônimos" if pessoa.get("status") == "homonimos" else "pessoa única"
            termo = pessoa.get("termo", "")
            for cand in pessoa.get("candidatos") or []:
                v_cand = sorted({
                    str(v).strip().lower()
                    for v in (cand.get("views") or [])
                    if str(v).strip().lower() in available_views
                })
                onde = ", ".join(v_cand) if v_cand else "nenhuma view permitida"
                linhas_pessoas.append(
                    f"- \"{termo}\" ({status}) -> {cand.get('nome_canonico', '')} (id_pessoa={cand.get('id_pessoa')}); "
                    f"possui registros em: {onde}"
                )
        if linhas_pessoas:
            partes.append("Pessoas identificadas na base:\n" + "\n".join(linhas_pessoas))

    if valores_reais:
        linhas_val: list[str] = []
        for item in valores_reais:
            v_list = sorted({
                str(v).strip().lower()
                for v in (item.get("views") or [])
                if str(v).strip().lower() in available_views
            })
            if not v_list:
                onde = ""
            elif len(v_list) >= len(available_views):
                onde = " (presente em todas as views)"
            else:
                onde = f" (views: {', '.join(v_list)})"
            linhas_val.append(f"- \"{item.get('termo', '')}\" -> {item.get('coluna', '')}={item.get('valor', '')!r}{onde}")
        if linhas_val:
            partes.append("Evidências encontradas no banco:\n" + "\n".join(linhas_val))

    anterior_views = sorted(_extract_views_from_sql_text(sql_anterior) & available_views)
    if anterior_views:
        partes.append(f"Views usadas na consulta anterior: {', '.join(anterior_views)}")

    return "\n\n".join(partes)


def select_views_with_mapper(
    question: str,
    available_views: Iterable[str] | None,
    mapper: dict | None,
    llm_model: BaseChatModel | None,
    *,
    pergunta_original: str = "",
    dicionario: dict | None = None,
    valores_reais: list[dict[str, Any]] | None = None,
    papeis_reais: list[dict[str, Any]] | None = None,
    pessoas_reais: list[dict[str, Any]] | None = None,
    sql_anterior: str = "",
) -> tuple[set[str], str]:
    """Seleciona `(selected_views, mode)` via chamada curta de LLM sobre `mapper.json` + união conservadora."""
    available = {str(v).strip().lower() for v in (available_views or ()) if v and str(v).strip()}
    if len(available) < 2 or not mapper or not mapper.get("views"):
        return available, "passthrough"

    catalog = format_mapper_catalog(mapper, available)
    if not catalog or llm_model is None:
        return available, "fallback_all"

    system_prompt = SELECTOR_SYSTEM_PROMPT.format(catalog=catalog)
    human_prompt = _build_selector_human_prompt(
        question,
        available,
        pergunta_original=pergunta_original,
        valores_reais=valores_reais,
        papeis_reais=papeis_reais,
        pessoas_reais=pessoas_reais,
        sql_anterior=sql_anterior,
    )

    try:
        check_cancelled()
        structured_llm = bind_structured_output(llm_model, ViewSelection)
        response = structured_llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt),
        ])
        check_cancelled()
    except BIAgentCancelled:
        raise
    except Exception as exc:
        log_warning("context_selector", f"Falha na chamada do seletor de views ({exc}); usando fallback completo.")
        return available, "fallback_all"

    raw_views = getattr(response, "views", None) or []
    llm_views = {str(v).strip().lower() for v in raw_views if v and str(v).strip()} & available
    if not llm_views:
        log_warning("context_selector", "Seletor retornou lista vazia/inválida; usando fallback completo.")
        return available, "fallback_all"

    primary_text = f"{question or ''} {pergunta_original or ''}".strip()
    padroes_views = select_views_from_padroes_multiview(primary_text, dicionario, available)
    anterior_views = _extract_views_from_sql_text(sql_anterior) & available

    selected = (llm_views | padroes_views | anterior_views) & available
    mode = "all_selected" if selected >= available else "modular"
    return selected, mode


def context_selector(
    state: BiAgentState,
    llm_model: BaseChatModel | None = None,
    dados_path: str | None = None,
) -> dict[str, Any]:
    """Monta o `system_prompt` modular por view para o `sql_generator` com fallback seguro."""
    contexto = get_contexto(state.get("contexto_id"))
    if contexto is None or not contexto.rules or not has_modular_rules(contexto.rules):
        return {}

    available_views = state.get("allowed_views") or contexto.view_names()
    mapper = load_mapper(state.get("contexto_id"))
    dicionario = dicionario_do_contexto(state.get("contexto_id"))

    log_node_start("context_selector", f"pergunta={state.get('user_input', '')[:100]!r}")
    selected_views, mode = select_views_with_mapper(
        state.get("user_input", ""),
        available_views,
        mapper,
        llm_model,
        pergunta_original=state.get("pergunta_original") or "",
        dicionario=dicionario,
        valores_reais=state.get("valores_reais") or [],
        papeis_reais=state.get("papeis_reais") or [],
        pessoas_reais=state.get("pessoas_reais") or [],
        sql_anterior=state.get("sql_anterior") or "",
    )

    if mode in ("passthrough", "fallback_all", "all_selected"):
        log_kv(
            "bi",
            "Contexto completo selecionado",
            {"mode": mode, "views": sorted(selected_views)},
        )
        log_node_end("context_selector", f"mode={mode} views={len(selected_views)} (contexto completo)")
        return {
            "selected_views": sorted(selected_views),
            "context_expanded": True,
        }

    modular_prompt = build_system_prompt(
        contexto,
        dados_path,
        allowed_views=selected_views,
    )
    extra_prompt = (state.get("extra_system_prompt") or "").strip()
    if extra_prompt:
        modular_prompt = f"{modular_prompt}\n\n{extra_prompt}"

    log_kv(
        "bi",
        "Contexto modular selecionado",
        {
            "mode": mode,
            "views": sorted(selected_views),
            "chars": len(modular_prompt),
        },
    )
    log_node_end("context_selector", f"mode={mode} views={len(selected_views)}")
    return {
        "system_prompt": modular_prompt,
        "selected_views": sorted(selected_views),
        "context_expanded": False,
    }
