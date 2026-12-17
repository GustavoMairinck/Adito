"""Submódulo somente-leitura para as 5 novas frentes de Extensão e Comunidade no Portal Início.

Cobre exclusivamente o IFES Campus Serra com filtro multivalor '; Serra; ' (sem capturar
Centro-Serrano) e teto temporal <= MAX_ANO_INICIO (2026), sem valores monetários inventados.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from core.datastore import strip_accents

from .errors import ApiError
from .inicio import (
    CAMPUS_INICIO,
    MAX_ANO_INICIO,
    MIN_ANO_SERIE_HISTORICA,
    _SENTINEL_MISSING,
    _ano_clause,
    _campus_clause,
    _distinct_clean,
    _eq_or_like,
    _evolucao_ano_clause,
    _fetchall,
    _fetchone,
    _where,
)

_FOMENTO_IGNORADOS = ("", "Não Informado", "Recurso Próprio / Sem Fomento")


def _clean(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s in _SENTINEL_MISSING:
        return None
    return s


def _kpi(key: str, title: str, value: int | float, subtitle: str, fmt: str = "int") -> dict[str, Any]:
    return {"key": key, "title": title, "value": value, "subtitle": subtitle, "format": fmt}


def _chart(
    chart_id: str,
    title: str,
    subtitle: str,
    default_type: str,
    categories: list[str],
    series: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "id": chart_id,
        "title": title,
        "subtitle": subtitle,
        "default_type": default_type,
        "categories": categories,
        "series": series,
    }


def _temas_extensao_summary(conn) -> list[dict[str, Any]]:
    """Agrega grandes áreas exclusivamente sobre as 3 views de Extensão no Campus Serra."""
    w_a, p_a = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
    ])
    acoes_rows = _fetchall(
        conn,
        f"SELECT grande_area, COUNT(*) AS qtd FROM vfact_extensao_acao_resolved{w_a} GROUP BY grande_area",
        p_a,
    )
    w_p, p_p = _where([
        _campus_clause("vfact_extensao_participacao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_participacao", None),
    ])
    part_rows = _fetchall(
        conn,
        f"""
        SELECT
            grande_area,
            COUNT(DISTINCT id_pessoa_participante) AS publico,
            SUM(CASE WHEN COALESCE(flag_certificado, 0) = 1 THEN 1 ELSE 0 END) AS certificados,
            COALESCE(SUM(COALESCE(carga_horaria, 0)), 0) AS carga
        FROM vfact_extensao_participacao_resolved{w_p}
        GROUP BY grande_area
        """,
        p_p,
    )
    w_e, p_e = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_inicio", None),
    ])
    eq_rows = _fetchall(
        conn,
        f"SELECT grande_area, COUNT(DISTINCT id_pessoa_membro) AS equipe FROM vfact_extensao_equipe_execucao_resolved{w_e} GROUP BY grande_area",
        p_e,
    )

    from .inicio_portal import _slugify

    buckets: dict[str, dict[str, Any]] = {}

    def _ensure(nome: str) -> dict[str, Any]:
        k = strip_accents(nome).strip()
        if k not in buckets:
            buckets[k] = {
                "nome": nome.strip(),
                "slug": _slugify(nome),
                "acoes": 0,
                "publico": 0,
                "certificados": 0,
                "carga_horaria": 0.0,
                "equipe": 0,
            }
        return buckets[k]

    for r in acoes_rows:
        ga = _clean(r.get("grande_area"))
        if ga:
            _ensure(ga)["acoes"] += int(r["qtd"] or 0)
    for r in part_rows:
        ga = _clean(r.get("grande_area"))
        if ga:
            b = _ensure(ga)
            b["publico"] += int(r["publico"] or 0)
            b["certificados"] += int(r["certificados"] or 0)
            b["carga_horaria"] += float(r["carga"] or 0)
    for r in eq_rows:
        ga = _clean(r.get("grande_area"))
        if ga:
            _ensure(ga)["equipe"] += int(r["equipe"] or 0)

    items = list(buckets.values())
    items.sort(key=lambda x: (-x["acoes"], -x["publico"], x["nome"].lower()))
    return items


# ── Catálogos de Extensão ────────────────────────────────────────────────────

def catalogo_ext_extensionistas(
    conn, q: str, page: int, page_size: int, ano: int | None, f1: str, f2: str
) -> dict[str, Any]:
    """Coordenadores + membros da equipe de execução distintos por id_pessoa."""
    from .inicio_portal import _paginate_meta

    # Coleta unificada (coordenadores + equipe) respeitando ano/vinculo/papel
    w_c, p_c = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", ano),
        ("id_pessoa_coordenador IS NOT NULL", []),
    ])
    coord_rows = _fetchall(
        conn,
        f"""
        SELECT id_pessoa_coordenador AS pid, coordenador_nome AS nome, id_acao, titulo_acao, ano_cadastro AS ano
        FROM vfact_extensao_acao_resolved{w_c}
        """,
        p_c,
    )

    w_e, p_e = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_inicio", ano),
        ("id_pessoa_membro IS NOT NULL", []),
    ])
    eq_rows = _fetchall(
        conn,
        f"""
        SELECT id_pessoa_membro AS pid, nome_membro AS nome, id_acao, titulo_acao, ano_inicio AS ano, vinculo, papel_membro
        FROM vfact_extensao_equipe_execucao_resolved{w_e}
        """,
        p_e,
    )

    pessoas: dict[int, dict[str, Any]] = {}
    anos_set: set[int] = set()
    vinculos_set: set[str] = set()
    papeis_set: set[str] = set()
    acoes_com_equipe: set[int] = set()

    def _get(pid: int, nome: str) -> dict[str, Any]:
        if pid not in pessoas:
            pessoas[pid] = {
                "id": str(pid),
                "nome": nome,
                "vinculos": set(),
                "papeis": set(),
                "acoes_coord": set(),
                "acoes_equipe": set(),
                "anos": set(),
                "titulos": set(),
            }
        return pessoas[pid]

    for r in coord_rows:
        pid = int(r["pid"])
        nome = _clean(r.get("nome")) or f"Extensionista #{pid}"
        entry = _get(pid, nome)
        entry["papeis"].add("Coordenador(a)")
        papeis_set.add("Coordenador(a)")
        entry["vinculos"].add("Servidor / Coordenação")
        vinculos_set.add("Servidor / Coordenação")
        if r.get("id_acao") is not None:
            entry["acoes_coord"].add(int(r["id_acao"]))
            acoes_com_equipe.add(int(r["id_acao"]))
        if r.get("ano") is not None:
            entry["anos"].add(int(r["ano"]))
            anos_set.add(int(r["ano"]))
        if t := _clean(r.get("titulo_acao")):
            entry["titulos"].add(t)

    for r in eq_rows:
        pid = int(r["pid"])
        nome = _clean(r.get("nome")) or f"Extensionista #{pid}"
        entry = _get(pid, nome)
        if v := _clean(r.get("vinculo")):
            entry["vinculos"].add(v)
            vinculos_set.add(v)
        if pa := _clean(r.get("papel_membro")):
            entry["papeis"].add(pa)
            papeis_set.add(pa)
        if r.get("id_acao") is not None:
            entry["acoes_equipe"].add(int(r["id_acao"]))
            acoes_com_equipe.add(int(r["id_acao"]))
        if r.get("ano") is not None:
            entry["anos"].add(int(r["ano"]))
            anos_set.add(int(r["ano"]))
        if t := _clean(r.get("titulo_acao")):
            entry["titulos"].add(t)

    # Filtros estruturados (f1 = vinculo, f2 = papel)
    filtered_struct = []
    f1_norm = strip_accents(f1)
    f2_norm = strip_accents(f2)
    for entry in pessoas.values():
        if f1_norm and not any(strip_accents(v) == f1_norm for v in entry["vinculos"]):
            continue
        if f2_norm and not any(strip_accents(pa) == f2_norm for pa in entry["papeis"]):
            continue
        filtered_struct.append(entry)

    # KPIs e gráficos sobre filtered_struct (sem distorcer por q)
    qtd_total = len(filtered_struct)
    qtd_coord = sum(1 for e in filtered_struct if e["acoes_coord"])
    qtd_eq = sum(1 for e in filtered_struct if e["acoes_equipe"])
    acoes_recorte = {aid for e in filtered_struct for aid in (e["acoes_coord"] | e["acoes_equipe"])}

    vinc_counts: dict[str, int] = defaultdict(int)
    ano_counts: dict[int, int] = defaultdict(int)
    for e in filtered_struct:
        for v in e["vinculos"]:
            vinc_counts[v] += 1
        for y in e["anos"]:
            if ano is not None or y >= MIN_ANO_SERIE_HISTORICA:
                ano_counts[y] += 1

    top_vinc = sorted(vinc_counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:8]
    anos_ord = sorted(ano_counts.items())

    # Busca textual q apenas na lista
    q_norm = strip_accents(q)
    filtered_list = filtered_struct
    if q_norm:
        filtered_list = [
            e for e in filtered_struct
            if q_norm in strip_accents(e["nome"])
            or any(q_norm in strip_accents(pa) for pa in e["papeis"])
            or any(q_norm in strip_accents(v) for v in e["vinculos"])
            or any(q_norm in strip_accents(t) for t in e["titulos"])
        ]

    filtered_list.sort(key=lambda e: (-len(e["acoes_coord"] | e["acoes_equipe"]), -len(e["acoes_coord"]), e["nome"].lower()))
    total = len(filtered_list)
    start = (page - 1) * page_size
    page_items = filtered_list[start : start + page_size]

    # Anos disponíveis globais (sem filtro de ano)
    w_all_e, p_all_e = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_inicio", None),
        ("ano_inicio IS NOT NULL", []),
    ])
    anos_disp = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano_inicio FROM vfact_extensao_equipe_execucao_resolved{w_all_e}", p_all_e) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "ext_extensionistas",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "anos": anos_disp,
            "vinculos": sorted(vinculos_set, key=lambda s: s.lower()),
            "papeis": sorted(papeis_set, key=lambda s: s.lower()),
        },
        "kpis": [
            _kpi("cat-extp-total", "Extensionistas distintos", qtd_total, "Coordenadores + equipe"),
            _kpi("cat-extp-coord", "Coordenadores", qtd_coord, "Pessoas que coordenaram ações"),
            _kpi("cat-extp-eq", "Equipe de execução", qtd_eq, "Atuações registradas em equipe"),
            _kpi("cat-extp-acoes", "Ações com atuação", len(acoes_recorte), "Ações vinculadas no recorte"),
        ],
        "graficos": [
            _chart(
                "extp-vinculo",
                "Extensionistas por vínculo",
                "Pessoas distintas por categoria de vínculo",
                "horizontal_bar",
                [x[0] for x in top_vinc],
                [{"name": "Pessoas", "data": [int(x[1]) for x in top_vinc]}],
            ),
            _chart(
                "extp-ano",
                "Extensionistas ativos por ano",
                f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}",
                "bar",
                [str(x[0]) for x in anos_ord],
                [{"name": "Extensionistas", "data": [int(x[1]) for x in anos_ord]}],
            ),
        ],
        "items": [
            {
                "id": e["id"],
                "nome": e["nome"],
                "vinculos": sorted(e["vinculos"], key=lambda s: s.lower()),
                "papeis": sorted(e["papeis"], key=lambda s: s.lower()),
                "qtd_coord": len(e["acoes_coord"]),
                "qtd_acoes": len(e["acoes_coord"] | e["acoes_equipe"]),
                "ano_inicio": min(e["anos"]) if e["anos"] else None,
                "ano_fim": max(e["anos"]) if e["anos"] else None,
            }
            for e in page_items
        ],
    }


def catalogo_ext_temas(conn, q: str) -> dict[str, Any]:
    from .inicio_portal import _paginate_meta

    all_temas = _temas_extensao_summary(conn)
    filtered = all_temas
    if q:
        q_norm = strip_accents(q)
        filtered = [t for t in all_temas if q_norm in strip_accents(t["nome"])]

    return {
        "tipo": "ext_temas",
        **_paginate_meta(len(filtered), 1, max(1, len(filtered))),
        "filtros_disponiveis": {},
        "kpis": [
            _kpi("cat-extt-total", "Temas (grandes áreas)", len(all_temas), "Cobertos na extensão"),
            _kpi("cat-extt-acoes", "Ações mapeadas", sum(int(t["acoes"]) for t in all_temas), "Com grande área informada"),
            _kpi("cat-extt-pub", "Público atendido", sum(int(t["publico"]) for t in all_temas), "Soma por tema"),
            _kpi("cat-extt-cert", "Certificados emitidos", sum(int(t["certificados"]) for t in all_temas), "Participações certificadas"),
        ],
        "graficos": [
            _chart(
                "extt-comparativo",
                "Ações e equipe por tema de extensão",
                "Distribuição das grandes áreas exclusivamente na extensão do Campus Serra",
                "horizontal_bar",
                [t["nome"] for t in all_temas],
                [
                    {"name": "Ações", "data": [int(t["acoes"]) for t in all_temas]},
                    {"name": "Equipe distinta", "data": [int(t["equipe"]) for t in all_temas]},
                ],
            ),
        ],
        "items": filtered,
    }


def catalogo_ext_comunidade(
    conn, q: str, page: int, page_size: int, ano: int | None, grande_area: str, f1: str, f2: str
) -> dict[str, Any]:
    """Público atendido, funil da Jornada (Participações -> Aprovados -> Certificados) e ranking de ações."""
    from .inicio_portal import _paginate_meta, _search_clause

    base_parts = [
        _campus_clause("vfact_extensao_participacao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_participacao", ano),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("tipo_acao", f1, exact_like=True),
        _eq_or_like("natureza", f2, exact_like=True),
    ]
    w, p = _where(base_parts)
    k = _fetchone(
        conn,
        f"""
        SELECT
            COUNT(DISTINCT id_pessoa_participante) AS publico,
            COUNT(*) AS participacoes,
            SUM(CASE WHEN COALESCE(flag_aprovado, 0) = 1 THEN 1 ELSE 0 END) AS aprovados,
            SUM(CASE WHEN COALESCE(flag_certificado, 0) = 1 THEN 1 ELSE 0 END) AS certificados,
            COALESCE(SUM(COALESCE(carga_horaria, 0)), 0) AS carga
        FROM vfact_extensao_participacao_resolved{w}
        """,
        p,
    )

    w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano_participacao", ano)])
    ano_rows = _fetchall(
        conn,
        f"""
        SELECT
            ano_participacao AS ano,
            COUNT(DISTINCT id_pessoa_participante) AS publico,
            SUM(CASE WHEN COALESCE(flag_certificado, 0) = 1 THEN 1 ELSE 0 END) AS certificados
        FROM vfact_extensao_participacao_resolved{w_ano}
        GROUP BY ano_participacao
        ORDER BY ano_participacao ASC
        """,
        p_ano,
    )

    # Diretório de ações ordenadas por alcance (aplicando busca q)
    w_list, p_list = _where([*base_parts, _search_clause(["titulo_acao", "tipo_acao", "grande_area"], q)])
    total = int(
        _fetchone(conn, f"SELECT COUNT(DISTINCT id_acao) AS c FROM vfact_extensao_participacao_resolved{w_list}", p_list).get("c") or 0
    )
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_acao,
            MAX(titulo_acao) AS titulo_acao,
            MAX(tipo_acao) AS tipo_acao,
            MAX(grande_area) AS grande_area,
            MAX(ano_participacao) AS ano_recente,
            COUNT(DISTINCT id_pessoa_participante) AS publico,
            COUNT(*) AS participacoes,
            SUM(CASE WHEN COALESCE(flag_certificado, 0) = 1 THEN 1 ELSE 0 END) AS certificados,
            COALESCE(SUM(COALESCE(carga_horaria, 0)), 0) AS carga
        FROM vfact_extensao_participacao_resolved{w_list}
        GROUP BY id_acao
        ORDER BY publico DESC, participacoes DESC, titulo_acao ASC
        LIMIT ? OFFSET ?
        """,
        [*p_list, page_size, offset],
    )

    w_base, p_base = _where([
        _campus_clause("vfact_extensao_participacao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_participacao", None),
    ])
    tipos = _distinct_clean(conn, f"SELECT DISTINCT tipo_acao FROM vfact_extensao_participacao_resolved{w_base}", p_base)
    naturezas = _distinct_clean(conn, f"SELECT DISTINCT natureza FROM vfact_extensao_participacao_resolved{w_base}", p_base)
    grandes_areas = _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_extensao_participacao_resolved{w_base}", p_base)
    anos = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano_participacao FROM vfact_extensao_participacao_resolved{w_base} AND ano_participacao IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "ext_comunidade",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "tipos": tipos,
            "naturezas": naturezas,
            "grandes_areas": grandes_areas,
            "anos": anos,
        },
        "kpis": [
            _kpi("cat-extc-pub", "Público atendido", int(k.get("publico") or 0), "Pessoas distintas"),
            _kpi("cat-extc-part", "Participações", int(k.get("participacoes") or 0), "Inscrições registradas"),
            _kpi("cat-extc-cert", "Certificados emitidos", int(k.get("certificados") or 0), "Conclusões certificadas"),
            _kpi("cat-extc-carga", "Carga horária", round(float(k.get("carga") or 0), 0), "Total acumulado", fmt="hours"),
        ],
        "graficos": [
            _chart(
                "extc-jornada",
                "Jornada da comunidade",
                "Funil de participações → aprovações → certificados",
                "bar",
                ["Participações", "Aprovados", "Certificados"],
                [
                    {
                        "name": "Registros",
                        "data": [
                            int(k.get("participacoes") or 0),
                            int(k.get("aprovados") or 0),
                            int(k.get("certificados") or 0),
                        ],
                    }
                ],
            ),
            _chart(
                "extc-ano",
                "Público atendido e certificados por ano",
                f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}",
                "line",
                [str(int(r["ano"])) for r in ano_rows],
                [
                    {"name": "Público distinto", "data": [int(r["publico"] or 0) for r in ano_rows]},
                    {"name": "Certificados", "data": [int(r["certificados"] or 0) for r in ano_rows]},
                ],
            ),
        ],
        "items": [
            {
                "id": str(r["id_acao"]),
                "titulo": r["titulo_acao"],
                "tipo_acao": _clean(r.get("tipo_acao")),
                "grande_area": _clean(r.get("grande_area")),
                "ano_recente": int(r["ano_recente"]) if r.get("ano_recente") is not None else None,
                "publico_atendido": int(r["publico"] or 0),
                "certificados": int(r["certificados"] or 0),
                "carga_horaria": round(float(r["carga"] or 0), 0),
            }
            for r in rows
        ],
    }


def catalogo_ext_fomento(
    conn, q: str, page: int, page_size: int, ano: int | None, grande_area: str, f1: str, f2: str
) -> dict[str, Any]:
    """Órgãos de fomento externo vs. recurso próprio (sem valores monetários inventados)."""
    from .inicio_portal import _paginate_meta, _search_clause

    # f1 = orgao_fomento, f2 = tipo_acao
    base_parts = [
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", ano),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("orgao_fomento", f1, exact_like=True),
        _eq_or_like("tipo_acao", f2, exact_like=True),
    ]
    w, p = _where(base_parts)
    fom_cond = "COALESCE(TRIM(orgao_fomento), '') NOT IN ('', 'Não Informado', 'Recurso Próprio / Sem Fomento')"
    k = _fetchone(
        conn,
        f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN {fom_cond} THEN 1 ELSE 0 END) AS fomentadas,
            SUM(CASE WHEN NOT ({fom_cond}) THEN 1 ELSE 0 END) AS proprias,
            COUNT(DISTINCT CASE WHEN {fom_cond} THEN TRIM(orgao_fomento) END) AS orgaos
        FROM vfact_extensao_acao_resolved{w}
        """,
        p,
    )
    total_all = int(k.get("total") or 0)
    fomentadas = int(k.get("fomentadas") or 0)
    pct = round((fomentadas / total_all) * 100) if total_all > 0 else 0

    org_rows = _fetchall(
        conn,
        f"""
        SELECT TRIM(orgao_fomento) AS label, COUNT(*) AS qtd
        FROM vfact_extensao_acao_resolved{w}
        {"AND" if w else "WHERE"} {fom_cond}
        GROUP BY label
        ORDER BY qtd DESC, label ASC
        LIMIT 8
        """,
        p,
    )

    w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano_cadastro", ano)])
    ano_rows = _fetchall(
        conn,
        f"""
        SELECT
            ano_cadastro AS ano,
            SUM(CASE WHEN {fom_cond} THEN 1 ELSE 0 END) AS fomento,
            SUM(CASE WHEN NOT ({fom_cond}) THEN 1 ELSE 0 END) AS proprio
        FROM vfact_extensao_acao_resolved{w_ano}
        GROUP BY ano_cadastro
        ORDER BY ano_cadastro ASC
        """,
        p_ano,
    )

    # Lista de ações com fomento externo (ou do órgão filtrado)
    list_parts = [*base_parts, (fom_cond, []), _search_clause(["titulo_acao", "coordenador_nome", "orgao_fomento", "processo"], q)]
    w_list, p_list = _where(list_parts)
    total_list = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_extensao_acao_resolved{w_list}", p_list).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT id_acao, titulo_acao, ano_cadastro, tipo_acao, grande_area, coordenador_nome, orgao_fomento
        FROM vfact_extensao_acao_resolved{w_list}
        ORDER BY COALESCE(ano_cadastro, 0) DESC, titulo_acao ASC
        LIMIT ? OFFSET ?
        """,
        [*p_list, page_size, offset],
    )

    w_base, p_base = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
    ])
    orgaos_disp = _distinct_clean(conn, f"SELECT DISTINCT orgao_fomento FROM vfact_extensao_acao_resolved{w_base}", p_base)
    tipos_disp = _distinct_clean(conn, f"SELECT DISTINCT tipo_acao FROM vfact_extensao_acao_resolved{w_base}", p_base)
    areas_disp = _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_extensao_acao_resolved{w_base}", p_base)
    anos_disp = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano_cadastro FROM vfact_extensao_acao_resolved{w_base} AND ano_cadastro IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "ext_fomento",
        **_paginate_meta(total_list, page, page_size),
        "filtros_disponiveis": {
            "orgaos": orgaos_disp,
            "tipos": tipos_disp,
            "grandes_areas": areas_disp,
            "anos": anos_disp,
        },
        "kpis": [
            _kpi("cat-extf-fom", "Com fomento externo", fomentadas, "Ações com órgão financiador"),
            _kpi("cat-extf-prop", "Recurso próprio", int(k.get("proprias") or 0), "Sem fomento externo registrado"),
            _kpi("cat-extf-org", "Órgãos de fomento", int(k.get("orgaos") or 0), "Instituições distintas"),
            _kpi("cat-extf-pct", "Taxa com fomento", pct, "Percentual sobre o recorte", fmt="percent"),
        ],
        "graficos": [
            _chart(
                "extf-orgaos",
                "Ações por órgão de fomento",
                "Apenas ações com fomento externo (sem valores em R$)",
                "horizontal_bar",
                [r["label"] for r in org_rows],
                [{"name": "Ações", "data": [int(r["qtd"]) for r in org_rows]}],
            ),
            _chart(
                "extf-ano",
                "Fomento externo vs. recurso próprio por ano",
                f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}",
                "bar",
                [str(int(r["ano"])) for r in ano_rows],
                [
                    {"name": "Fomento externo", "data": [int(r["fomento"] or 0) for r in ano_rows]},
                    {"name": "Recurso próprio", "data": [int(r["proprio"] or 0) for r in ano_rows]},
                ],
            ),
        ],
        "items": [
            {
                "id": str(r["id_acao"]),
                "titulo": r["titulo_acao"],
                "ano_cadastro": int(r["ano_cadastro"]) if r.get("ano_cadastro") is not None else None,
                "tipo_acao": _clean(r.get("tipo_acao")),
                "grande_area": _clean(r.get("grande_area")),
                "coordenador_nome": _clean(r.get("coordenador_nome")),
                "orgao_fomento": _clean(r.get("orgao_fomento")),
            }
            for r in rows
        ],
    }


def catalogo_ext_pendencias(
    conn, q: str, page: int, page_size: int, ano: int | None, f1: str, f2: str
) -> dict[str, Any]:
    """Governança: relatórios pendentes (flag_relatorio_aprovado = 0) e ações sem participação."""
    from .inicio_portal import _paginate_meta, _search_clause

    # f1 = tipo_pendencia ("relatorio" | "sem_participacao" | ""), f2 = tipo_acao
    base_parts = [
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO, alias="a"),
        _ano_clause("ano_cadastro", ano, alias="a"),
        _eq_or_like("tipo_acao", f2, exact_like=True, alias="a"),
    ]
    w_base_q, p_base_q = _where(base_parts)
    sem_part_expr = (
        "NOT EXISTS (SELECT 1 FROM vfact_extensao_participacao_resolved p "
        "WHERE p.id_acao = a.id_acao AND ('; ' || COALESCE(p.campus, '') || '; ') LIKE '%; Serra; %')"
    )
    rel_pend_expr = "COALESCE(a.flag_relatorio_aprovado, 0) = 0"

    k = _fetchone(
        conn,
        f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN {rel_pend_expr} THEN 1 ELSE 0 END) AS rel_pend,
            SUM(CASE WHEN {sem_part_expr} THEN 1 ELSE 0 END) AS sem_part,
            SUM(CASE WHEN COALESCE(a.flag_relatorio_aprovado, 0) = 1 THEN 1 ELSE 0 END) AS aprovados
        FROM vfact_extensao_acao_resolved a{w_base_q}
        """,
        p_base_q,
    )
    total_mon = int(k.get("total") or 0)
    aprov_pct = round((int(k.get("aprovados") or 0) / total_mon) * 100) if total_mon > 0 else 0

    w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano_cadastro", ano, alias="a")])
    ano_rows = _fetchall(
        conn,
        f"""
        SELECT
            a.ano_cadastro AS ano,
            SUM(CASE WHEN {rel_pend_expr} THEN 1 ELSE 0 END) AS rel_pend,
            SUM(CASE WHEN {sem_part_expr} THEN 1 ELSE 0 END) AS sem_part
        FROM vfact_extensao_acao_resolved a{w_ano}
        GROUP BY a.ano_cadastro
        ORDER BY a.ano_cadastro ASC
        """,
        p_ano,
    )
    tipo_rows = _fetchall(
        conn,
        f"""
        SELECT
            COALESCE(NULLIF(TRIM(a.tipo_acao), ''), 'Não informado') AS label,
            SUM(CASE WHEN {rel_pend_expr} OR {sem_part_expr} THEN 1 ELSE 0 END) AS qtd
        FROM vfact_extensao_acao_resolved a{w_base_q}
        GROUP BY label
        HAVING qtd > 0
        ORDER BY qtd DESC, label ASC
        LIMIT 8
        """,
        p_base_q,
    )

    # Filtro da lista
    pend_parts = list(base_parts)
    if f1 == "relatorio":
        pend_parts.append((rel_pend_expr, []))
    elif f1 == "sem_participacao":
        pend_parts.append((sem_part_expr, []))
    else:
        pend_parts.append((f"({rel_pend_expr} OR {sem_part_expr})", []))
    pend_parts.append(_search_clause(["a.titulo_acao", "a.coordenador_nome", "a.processo", "a.tipo_acao"], q))

    w_list, p_list = _where(pend_parts)
    total_list = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_extensao_acao_resolved a{w_list}", p_list).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            a.id_acao,
            a.titulo_acao,
            a.ano_cadastro,
            a.tipo_acao,
            a.coordenador_nome,
            CASE WHEN {rel_pend_expr} THEN 1 ELSE 0 END AS relatorio_pendente,
            CASE WHEN {sem_part_expr} THEN 1 ELSE 0 END AS sem_participacao
        FROM vfact_extensao_acao_resolved a{w_list}
        ORDER BY COALESCE(a.ano_cadastro, 0) DESC, a.titulo_acao ASC
        LIMIT ? OFFSET ?
        """,
        [*p_list, page_size, offset],
    )

    w_opt, p_opt = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
    ])
    tipos_disp = _distinct_clean(conn, f"SELECT DISTINCT tipo_acao FROM vfact_extensao_acao_resolved{w_opt}", p_opt)
    anos_disp = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano_cadastro FROM vfact_extensao_acao_resolved{w_opt} AND ano_cadastro IS NOT NULL", p_opt) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "ext_pendencias",
        **_paginate_meta(total_list, page, page_size),
        "filtros_disponiveis": {
            "tipos": tipos_disp,
            "anos": anos_disp,
        },
        "kpis": [
            _kpi("cat-extd-rel", "Relatórios pendentes", int(k.get("rel_pend") or 0), "Sem relatório aprovado"),
            _kpi("cat-extd-semp", "Sem participação", int(k.get("sem_part") or 0), "Ações sem público registrado"),
            _kpi("cat-extd-aprov", "Relatórios aprovados", aprov_pct, "Percentual de aprovação", fmt="percent"),
            _kpi("cat-extd-total", "Ações monitoradas", total_mon, "Total no recorte selecionado"),
        ],
        "graficos": [
            _chart(
                "extd-ano",
                "Pendências por ano de cadastro",
                f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}",
                "bar",
                [str(int(r["ano"])) for r in ano_rows],
                [
                    {"name": "Relatório pendente", "data": [int(r["rel_pend"] or 0) for r in ano_rows]},
                    {"name": "Sem participação", "data": [int(r["sem_part"] or 0) for r in ano_rows]},
                ],
            ),
            _chart(
                "extd-tipo",
                "Ações com pendência por tipo",
                "Relatório pendente ou sem participação registrada",
                "horizontal_bar",
                [r["label"] for r in tipo_rows],
                [{"name": "Ações", "data": [int(r["qtd"]) for r in tipo_rows]}],
            ),
        ],
        "items": [
            {
                "id": str(r["id_acao"]),
                "titulo": r["titulo_acao"],
                "ano_cadastro": int(r["ano_cadastro"]) if r.get("ano_cadastro") is not None else None,
                "tipo_acao": _clean(r.get("tipo_acao")),
                "coordenador_nome": _clean(r.get("coordenador_nome")),
                "relatorio_pendente": bool(r.get("relatorio_pendente")),
                "sem_participacao": bool(r.get("sem_participacao")),
            }
            for r in rows
        ],
    }


# ── Detalhes de Extensionista e Tema de Extensão ─────────────────────────────

def detalhe_extensionista(conn, raw_id: str) -> dict[str, Any]:
    from .inicio_portal import _parse_int_id, _serra_estudante_ids, _serra_pesquisador_ids

    pid = _parse_int_id(raw_id)
    w_c, p_c = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
        ("id_pessoa_coordenador = ?", [pid]),
    ])
    coord = _fetchall(
        conn,
        f"SELECT id_acao, titulo_acao, ano_cadastro, tipo_acao, natureza, coordenador_nome FROM vfact_extensao_acao_resolved{w_c} ORDER BY COALESCE(ano_cadastro, 0) DESC",
        p_c,
    )

    w_e, p_e = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_inicio", None),
        ("id_pessoa_membro = ?", [pid]),
    ])
    equipe = _fetchall(
        conn,
        f"""
        SELECT DISTINCT id_acao, titulo_acao, ano_inicio, tipo_acao, vinculo, papel_membro, nome_membro
        FROM vfact_extensao_equipe_execucao_resolved{w_e}
        ORDER BY COALESCE(ano_inicio, 0) DESC
        """,
        p_e,
    )

    if not coord and not equipe:
        raise ApiError(404, {"detail": "Extensionista não encontrado no Campus Serra."})

    nome = (
        (_clean(coord[0].get("coordenador_nome")) if coord else None)
        or (_clean(equipe[0].get("nome_membro")) if equipe else None)
        or f"Extensionista #{pid}"
    )
    vinculos = sorted({v for r in equipe if (v := _clean(r.get("vinculo")))}, key=lambda s: s.lower())
    papeis = sorted(
        ({"Coordenador(a)"} if coord else set()) | {pa for r in equipe if (pa := _clean(r.get("papel_membro")))},
        key=lambda s: s.lower(),
    )

    acoes_map: dict[int, dict[str, Any]] = {}
    anos: list[int] = []
    for r in coord:
        aid = int(r["id_acao"])
        if r.get("ano_cadastro") is not None:
            anos.append(int(r["ano_cadastro"]))
        acoes_map[aid] = {
            "id": str(aid),
            "titulo": r["titulo_acao"],
            "ano": int(r["ano_cadastro"]) if r.get("ano_cadastro") is not None else None,
            "tipo": _clean(r.get("tipo_acao")),
            "papel": "Coordenador(a)",
        }
    for r in equipe:
        aid = int(r["id_acao"])
        if r.get("ano_inicio") is not None:
            anos.append(int(r["ano_inicio"]))
        if aid not in acoes_map:
            acoes_map[aid] = {
                "id": str(aid),
                "titulo": r["titulo_acao"],
                "ano": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None,
                "tipo": _clean(r.get("tipo_acao")),
                "papel": _clean(r.get("papel_membro")) or "Equipe",
            }

    acoes_list = sorted(acoes_map.values(), key=lambda x: (-(x["ano"] or 0), x["titulo"].lower()))
    serra_pesq = _serra_pesquisador_ids(conn)
    serra_est = _serra_estudante_ids(conn)

    return {
        "tipo": "extensionista",
        "id": str(pid),
        "nome": nome,
        "vinculos": vinculos,
        "papeis": papeis,
        "pesquisador_route": f"/inicio/pesquisadores/{pid}" if pid in serra_pesq else None,
        "estudante_route": f"/inicio/estudantes/{pid}" if pid in serra_est else None,
        "resumo": {
            "total_acoes": len(acoes_list),
            "coordenadas": len(coord),
            "equipe": len({int(r["id_acao"]) for r in equipe if r.get("id_acao") is not None}),
            "periodo": f"{min(anos)}–{max(anos)}" if anos else "—",
        },
        "acoes": acoes_list,
    }


def detalhe_tema_extensao(conn, raw_slug: str) -> dict[str, Any]:
    from .inicio_portal import _slugify

    slug_target = _slugify(raw_slug)
    temas = _temas_extensao_summary(conn)
    match = next((t for t in temas if t["slug"] == slug_target), None)
    if match is None:
        raise ApiError(404, {"detail": "Tema de extensão não encontrado no Campus Serra."})

    w, p = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
        _eq_or_like("grande_area", match["nome"], exact_like=True),
    ])
    acoes = _fetchall(
        conn,
        f"""
        SELECT id_acao, titulo_acao, ano_cadastro, tipo_acao, coordenador_nome
        FROM vfact_extensao_acao_resolved{w}
        ORDER BY COALESCE(ano_cadastro, 0) DESC, titulo_acao ASC
        LIMIT 50
        """,
        p,
    )

    return {
        "tipo": "tema_extensao",
        **match,
        "lista_acoes": [
            {
                "id": str(r["id_acao"]),
                "titulo": r["titulo_acao"],
                "ano_cadastro": int(r["ano_cadastro"]) if r.get("ano_cadastro") is not None else None,
                "tipo": _clean(r.get("tipo_acao")),
                "coordenador": _clean(r.get("coordenador_nome")),
            }
            for r in acoes
        ],
    }
