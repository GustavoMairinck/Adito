"""Endpoints RPC somente-leitura da aba Início (Pesquisa/Horizon e Extensão/SRC) sobre as 8 views do dados.db."""
from __future__ import annotations

from typing import Any

from core.datastore import connect_dados

from .params import Bool, Choice, Int, Str, validate
from .registry import rpc

EXPORT_MAX_ROWS = 5000
CAMPUS_INICIO = "Serra"
MIN_ANO_SERIE_HISTORICA = 2015
MAX_ANO_INICIO = 2026

_MULTI_CAMPUS_VIEWS: frozenset[str] = frozenset({
    "vfact_extensao_acao_resolved",
    "vfact_extensao_participacao_resolved",
    "vfact_extensao_equipe_execucao_resolved",
})

_SENTINEL_MISSING: tuple[str, ...] = (
    "Não Informado",
    "Recurso Próprio / Sem Fomento",
    "Sem Parceiro Demandante",
    "Sem Instituição Parceira",
    "Sem Grupo de Pesquisa Vinculado",
    "Sem Grupo Externo Vinculado",
    "Sem Linha de Pesquisa Informada",
    "Sem Ação Vinculante",
)

ENTIDADES_VALIDAS: tuple[str, ...] = (
    "projetos",
    "bolsas",
    "producoes",
    "pesquisadores",
    "grupos",
    "acoes",
    "fomento",
    "pendencias",
    "sem_participacao",
    "extensionistas",
)

_FILTROS_BASE_SPEC = {
    "campus": Str(default="", max_length=120, allow_blank=True, allow_null=True),
    "ano": Int(default=None, min_value=1900, allow_null=True),
}

_PESQUISA_SPEC = {
    **_FILTROS_BASE_SPEC,
    "grande_area": Str(default="", max_length=160, allow_blank=True, allow_null=True),
    "natureza_projeto": Str(default="", max_length=80, allow_blank=True, allow_null=True),
    "programa_fomento": Str(default="", max_length=80, allow_blank=True, allow_null=True),
}

_EXTENSAO_SPEC = {
    **_FILTROS_BASE_SPEC,
    "grande_area": Str(default="", max_length=160, allow_blank=True, allow_null=True),
    "natureza": Str(default="", max_length=80, allow_blank=True, allow_null=True),
    "tipo_acao": Str(default="", max_length=80, allow_blank=True, allow_null=True),
}

_LISTA_SPEC = {
    "entidade": Choice(required=True, choices=ENTIDADES_VALIDAS),
    **_PESQUISA_SPEC,
    "natureza": Str(default="", max_length=80, allow_blank=True, allow_null=True),
    "tipo_acao": Str(default="", max_length=80, allow_blank=True, allow_null=True),
    "busca": Str(default="", max_length=200, allow_blank=True, allow_null=True),
    "page": Int(default=1, min_value=1),
    "page_size": Choice(default=10, choices=(10, 20, 50)),
    "export": Bool(default=False),
}


def _norm_campus(_campus: str | None = None) -> str:
    """A aba Início é limitada exclusivamente ao Campus Serra (base completa)."""
    return CAMPUS_INICIO


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _campus_clause(view: str, campus: str, alias: str = "") -> tuple[str | None, list[Any]]:
    col = f"{alias}.campus" if alias else "campus"
    escaped = _escape_like(campus or CAMPUS_INICIO)
    if view in _MULTI_CAMPUS_VIEWS:
        # Delimitação exata por '; ' evita capturar 'Centro-Serrano' ao filtrar 'Serra'.
        return f"('; ' || COALESCE({col}, '') || '; ') LIKE ? ESCAPE '\\'", [f"%; {escaped}; %"]
    return f"{col} LIKE ? ESCAPE '\\'", [escaped]


def _eq_or_like(col: str, value: str | None, *, exact_like: bool = True, alias: str = "") -> tuple[str | None, list[Any]]:
    val = (value or "").strip()
    if not val:
        return None, []
    target = f"{alias}.{col}" if alias else col
    if exact_like:
        return f"{target} LIKE ? ESCAPE '\\'", [_escape_like(val)]
    return f"{target} LIKE ? ESCAPE '\\'", [f"%{_escape_like(val)}%"]


def _nao_sigiloso_clause(alias: str = "") -> tuple[str, list[Any]]:
    """Defesa em profundidade para dados.db antigos: garante exclusão de projetos sigilosos."""
    col = f"{alias}.flag_sigilo" if alias else "flag_sigilo"
    return f"COALESCE({col}, 0) = 0", []


def _ano_clause(col: str, ano: int | None, alias: str = "") -> tuple[str | None, list[Any]]:
    target = f"{alias}.{col}" if alias else col
    if ano is None:
        return f"({target} IS NULL OR {target} <= ?)", [MAX_ANO_INICIO]
    if ano > MAX_ANO_INICIO:
        return "1 = 0", []
    return f"{target} = ?", [ano]


def _evolucao_ano_clause(col: str, ano: int | None, alias: str = "") -> tuple[str, list[Any]]:
    """Mantém a série histórica a partir de 2015 em 'Todos os anos', mas respeita anos < 2015 quando selecionados."""
    target = f"{alias}.{col}" if alias else col
    if ano is None:
        return f"{target} IS NOT NULL AND {target} >= ?", [MIN_ANO_SERIE_HISTORICA]
    return f"{target} IS NOT NULL", []


def _search_clause(columns: tuple[str, ...], busca: str | None) -> tuple[str | None, list[Any]]:
    term = (busca or "").strip()
    if not term:
        return None, []
    pat = f"%{_escape_like(term)}%"
    sql = "(" + " OR ".join(f"{c} LIKE ? ESCAPE '\\'" for c in columns) + ")"
    return sql, [pat] * len(columns)


def _where(parts: list[tuple[str | None, list[Any]]]) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    values: list[Any] = []
    for clause, params in parts:
        if clause:
            clauses.append(clause)
            values.extend(params)
    if not clauses:
        return "", []
    return " WHERE " + " AND ".join(clauses), values


def _fetchall(conn, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(sql, params or []).fetchall()]


def _fetchone(conn, sql: str, params: list[Any] | None = None) -> dict[str, Any]:
    row = conn.execute(sql, params or []).fetchone()
    return dict(row) if row is not None else {}


def _distinct_clean(conn, sql: str, params: list[Any] | None = None) -> list[str]:
    vals = []
    for row in conn.execute(sql, params or []).fetchall():
        raw = row[0]
        if raw is None:
            continue
        text = str(raw).strip()
        if not text or text in _SENTINEL_MISSING:
            continue
        vals.append(text)
    return sorted(set(vals), key=lambda s: s.lower())


def _extensao_acao_where(
    campus: str,
    ano: int | None,
    grande_area: str = "",
    natureza: str = "",
    tipo_acao: str = "",
    alias: str = "",
) -> tuple[str, list[Any]]:
    return _where([
        _campus_clause("vfact_extensao_acao_resolved", campus, alias),
        _ano_clause("ano_cadastro", ano, alias),
        _eq_or_like("grande_area", grande_area, alias=alias),
        _eq_or_like("natureza", natureza, alias=alias),
        _eq_or_like("tipo_acao", tipo_acao, alias=alias),
    ])


def _extensao_acao_filter_parts(
    campus: str,
    ano: int | None,
    grande_area: str = "",
    natureza: str = "",
    tipo_acao: str = "",
    alias: str = "",
) -> list[tuple[str | None, list[Any]]]:
    return [
        _campus_clause("vfact_extensao_acao_resolved", campus, alias),
        _ano_clause("ano_cadastro", ano, alias),
        _eq_or_like("grande_area", grande_area, alias=alias),
        _eq_or_like("natureza", natureza, alias=alias),
        _eq_or_like("tipo_acao", tipo_acao, alias=alias),
    ]


@rpc("inicio.filtros")
def filtros(params: dict) -> dict[str, Any]:
    campus = CAMPUS_INICIO
    with connect_dados() as conn:
        w_proj, p_proj = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            ("ano_inicio IS NOT NULL", []),
        ])
        w_ext_a, p_ext_a = _where([
            _campus_clause("vfact_extensao_acao_resolved", campus),
            ("ano_cadastro IS NOT NULL", []),
        ])
        w_bolsa, p_bolsa = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            ("ano IS NOT NULL", []),
        ])
        w_prod, p_prod = _where([
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            ("ano IS NOT NULL", []),
        ])
        w_part, p_part = _where([
            _campus_clause("vfact_extensao_participacao_resolved", campus),
            ("ano_participacao IS NOT NULL", []),
        ])
        anos_rows = conn.execute(
            f"""
            SELECT ano FROM (
                SELECT DISTINCT ano_inicio AS ano FROM vfact_projeto_pesquisa_resolved{w_proj}
                UNION
                SELECT DISTINCT ano_cadastro AS ano FROM vfact_extensao_acao_resolved{w_ext_a}
                UNION
                SELECT DISTINCT ano FROM vfact_orientacao_bolsa_resolved{w_bolsa}
                UNION
                SELECT DISTINCT ano FROM vfact_producao_cientifica_resolved{w_prod}
                UNION
                SELECT DISTINCT ano_participacao AS ano FROM vfact_extensao_participacao_resolved{w_part}
            )
            WHERE ano BETWEEN 1980 AND ?
            ORDER BY ano DESC
            """,
            p_proj + p_ext_a + p_bolsa + p_prod + p_part + [MAX_ANO_INICIO],
        ).fetchall()
        anos = [int(r[0]) for r in anos_rows]

        wc_proj, pc_proj = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
        ])
        wc_bolsa, pc_bolsa = _where([_campus_clause("vfact_orientacao_bolsa_resolved", campus)])
        wc_grp, pc_grp = _where([_campus_clause("vfact_grupo_pesquisa_membro_resolved", campus)])
        wc_ext, pc_ext = _where([_campus_clause("vfact_extensao_acao_resolved", campus)])

        pesq_areas = sorted(
            set(
                _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_projeto_pesquisa_resolved{wc_proj}", pc_proj)
                + _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_orientacao_bolsa_resolved{wc_bolsa}", pc_bolsa)
                + _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_grupo_pesquisa_membro_resolved{wc_grp}", pc_grp)
            ),
            key=lambda s: s.lower(),
        )
        naturezas_projeto = _distinct_clean(
            conn, f"SELECT DISTINCT natureza_projeto FROM vfact_projeto_pesquisa_resolved{wc_proj}", pc_proj
        )
        programas_fomento = _distinct_clean(
            conn, f"SELECT DISTINCT programa_fomento FROM vfact_orientacao_bolsa_resolved{wc_bolsa}", pc_bolsa
        )

        ext_areas = _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_extensao_acao_resolved{wc_ext}", pc_ext)
        ext_naturezas = _distinct_clean(conn, f"SELECT DISTINCT natureza FROM vfact_extensao_acao_resolved{wc_ext}", pc_ext)
        ext_tipos = _distinct_clean(conn, f"SELECT DISTINCT tipo_acao FROM vfact_extensao_acao_resolved{wc_ext}", pc_ext)

    return {
        "campi": [campus],
        "campus_padrao": campus,
        "anos": anos,
        "pesquisa": {
            "grandes_areas": pesq_areas,
            "naturezas_projeto": naturezas_projeto,
            "programas_fomento": programas_fomento,
        },
        "extensao": {
            "grandes_areas": ext_areas,
            "naturezas": ext_naturezas,
            "tipos_acao": ext_tipos,
        },
    }


@rpc("inicio.visao_geral")
def visao_geral(params: dict) -> dict[str, Any]:
    clean = validate(_FILTROS_BASE_SPEC, params)
    campus = _norm_campus(clean.get("campus"))
    ano = clean.get("ano")

    with connect_dados() as conn:
        w_proj, p_proj = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
        ])
        projetos = _fetchone(
            conn,
            f"SELECT COUNT(DISTINCT id_projeto) AS total FROM vfact_projeto_pesquisa_resolved{w_proj}",
            p_proj,
        ).get("total", 0)

        w_ext, p_ext = _where([
            _campus_clause("vfact_extensao_acao_resolved", campus),
            _ano_clause("ano_cadastro", ano),
        ])
        acoes_src = _fetchone(
            conn,
            f"SELECT COUNT(DISTINCT id_acao) AS total FROM vfact_extensao_acao_resolved{w_ext}",
            p_ext,
        ).get("total", 0)

        w_part, p_part = _where([
            _campus_clause("vfact_extensao_participacao_resolved", campus),
            _ano_clause("ano_participacao", ano),
        ])
        publico_distinto = _fetchone(
            conn,
            f"SELECT COUNT(DISTINCT id_pessoa_participante) AS total FROM vfact_extensao_participacao_resolved{w_part}",
            p_part,
        ).get("total", 0)

        w_bolsa, p_bolsa = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            _ano_clause("ano", ano),
        ])
        bolsa_row = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_orientacao) AS total_orientacoes,
                ROUND(COALESCE(SUM(investimento_total_estimado), 0), 2) AS investimento_estimado
            FROM vfact_orientacao_bolsa_resolved{w_bolsa}
            """,
            p_bolsa,
        )

        w_prod, p_prod = _where([
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            _ano_clause("ano", ano),
        ])
        obras_unicas = _fetchone(
            conn,
            f"SELECT COUNT(DISTINCT id_producao) AS total FROM vfact_producao_cientifica_resolved{w_prod}",
            p_prod,
        ).get("total", 0)

        # Currículos Lattes não possuem ano de atuação — filtram apenas por campus.
        w_cv, p_cv = _where([_campus_clause("vfact_pesquisador_curriculo_resolved", campus)])
        pesquisadores_lattes = _fetchone(
            conn,
            f"SELECT COUNT(DISTINCT id_pessoa_pesquisador) AS total FROM vfact_pesquisador_curriculo_resolved{w_cv}",
            p_cv,
        ).get("total", 0)

        # Grupos certificados refletem o total do campus (sem filtro por ano de atuação), alinhado a inicio.pesquisa.
        w_grp, p_grp = _where([
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", campus),
            ("situacao_grupo LIKE ?", ["CERTIFICADO%"]),
            ("(ano_formacao IS NULL OR ano_formacao <= ?)", [MAX_ANO_INICIO]),
        ])
        grupos_certificados = _fetchone(
            conn,
            f"SELECT COUNT(DISTINCT id_grupo_pesquisa) AS total FROM vfact_grupo_pesquisa_membro_resolved{w_grp}",
            p_grp,
        ).get("total", 0)

        # Evolução anual comparada (últimos anos com registros)
        series_map: dict[int, dict[str, int]] = {}

        def _acc(rows: list[dict[str, Any]], key: str) -> None:
            for r in rows:
                y = r.get("ano")
                if y is None:
                    continue
                yi = int(y)
                bucket = series_map.setdefault(
                    yi,
                    {
                        "ano": yi,
                        "projetos_pesquisa": 0,
                        "acoes_extensao": 0,
                        "orientacoes_bolsas": 0,
                        "obras_unicas": 0,
                    },
                )
                bucket[key] = int(r.get("total") or 0)

        w_p_y, p_p_y = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _evolucao_ano_clause("ano_inicio", ano),
            _ano_clause("ano_inicio", ano),
        ])
        _acc(
            _fetchall(
                conn,
                f"SELECT ano_inicio AS ano, COUNT(DISTINCT id_projeto) AS total "
                f"FROM vfact_projeto_pesquisa_resolved{w_p_y} GROUP BY ano_inicio",
                p_p_y,
            ),
            "projetos_pesquisa",
        )

        w_e_y, p_e_y = _where([
            _campus_clause("vfact_extensao_acao_resolved", campus),
            _evolucao_ano_clause("ano_cadastro", ano),
            _ano_clause("ano_cadastro", ano),
        ])
        _acc(
            _fetchall(
                conn,
                f"SELECT ano_cadastro AS ano, COUNT(DISTINCT id_acao) AS total "
                f"FROM vfact_extensao_acao_resolved{w_e_y} GROUP BY ano_cadastro",
                p_e_y,
            ),
            "acoes_extensao",
        )

        w_b_y, p_b_y = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            _evolucao_ano_clause("ano", ano),
            _ano_clause("ano", ano),
        ])
        _acc(
            _fetchall(
                conn,
                f"SELECT ano, COUNT(DISTINCT id_orientacao) AS total "
                f"FROM vfact_orientacao_bolsa_resolved{w_b_y} GROUP BY ano",
                p_b_y,
            ),
            "orientacoes_bolsas",
        )

        w_l_y, p_l_y = _where([
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            _evolucao_ano_clause("ano", ano),
            _ano_clause("ano", ano),
        ])
        _acc(
            _fetchall(
                conn,
                f"SELECT ano, COUNT(DISTINCT id_producao) AS total "
                f"FROM vfact_producao_cientifica_resolved{w_l_y} GROUP BY ano",
                p_l_y,
            ),
            "obras_unicas",
        )

        evolucao_anual = [series_map[y] for y in sorted(series_map.keys())]

        # Grandes áreas (Pesquisa + Extensão)
        areas_map: dict[str, dict[str, Any]] = {}
        w_pa, p_pa = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            ("grande_area IS NOT NULL AND grande_area <> 'Não Informado'", []),
        ])
        for r in _fetchall(
            conn,
            f"SELECT grande_area, COUNT(DISTINCT id_projeto) AS total "
            f"FROM vfact_projeto_pesquisa_resolved{w_pa} GROUP BY grande_area",
            p_pa,
        ):
            ga = r["grande_area"]
            areas_map.setdefault(ga, {"grande_area": ga, "projetos_pesquisa": 0, "acoes_extensao": 0, "total": 0})
            areas_map[ga]["projetos_pesquisa"] = int(r["total"] or 0)

        w_ea, p_ea = _where([
            _campus_clause("vfact_extensao_acao_resolved", campus),
            _ano_clause("ano_cadastro", ano),
            ("grande_area IS NOT NULL AND grande_area <> 'Não Informado'", []),
        ])
        for r in _fetchall(
            conn,
            f"SELECT grande_area, COUNT(DISTINCT id_acao) AS total "
            f"FROM vfact_extensao_acao_resolved{w_ea} GROUP BY grande_area",
            p_ea,
        ):
            ga = r["grande_area"]
            areas_map.setdefault(ga, {"grande_area": ga, "projetos_pesquisa": 0, "acoes_extensao": 0, "total": 0})
            areas_map[ga]["acoes_extensao"] = int(r["total"] or 0)

        for item in areas_map.values():
            item["total"] = item["projetos_pesquisa"] + item["acoes_extensao"]
        grandes_areas = sorted(areas_map.values(), key=lambda x: (-x["total"], x["grande_area"].lower()))[:8]

    avisos = [
        "Valores monetários de bolsas representam estimativas calculadas a partir das datas e cotas registradas.",
    ]
    if ano is None:
        avisos.append(
            f"O gráfico de evolução anual exibe a série histórica a partir de {MIN_ANO_SERIE_HISTORICA}; os cartões de indicadores consideram todo o histórico até {MAX_ANO_INICIO}."
        )
    else:
        avisos.append(
            "Currículos Lattes e grupos certificados do CNPq não filtram por ano de atuação e refletem o total do campus; projetos inferidos de orientações não têm data de início e ficam fora do filtro por ano."
        )

    return {
        "kpis": {
            "projetos_pesquisa": int(projetos or 0),
            "acoes_extensao": int(acoes_src or 0),
            "publico_atendido": int(publico_distinto or 0),
            "orientacoes_bolsas": int(bolsa_row.get("total_orientacoes") or 0),
            "investimento_estimado": float(bolsa_row.get("investimento_estimado") or 0.0),
            "obras_unicas": int(obras_unicas or 0),
            "pesquisadores_lattes": int(pesquisadores_lattes or 0),
            "grupos_certificados": int(grupos_certificados or 0),
        },
        "evolucao_anual": evolucao_anual,
        "grandes_areas": grandes_areas,
        "avisos": avisos,
    }


@rpc("inicio.pesquisa")
def pesquisa(params: dict) -> dict[str, Any]:
    clean = validate(_PESQUISA_SPEC, params)
    campus = _norm_campus(clean.get("campus"))
    ano = clean.get("ano")
    grande_area = (clean.get("grande_area") or "").strip()
    natureza_projeto = (clean.get("natureza_projeto") or "").strip()
    programa_fomento = (clean.get("programa_fomento") or "").strip()

    with connect_dados() as conn:
        w_proj, p_proj = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("natureza_projeto", natureza_projeto),
        ])
        proj_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_projeto) AS total_projetos,
                COUNT(DISTINCT CASE WHEN flag_projeto_completo = 1 THEN id_projeto END) AS projetos_completos,
                COUNT(DISTINCT CASE WHEN flag_projeto_completo = 0 THEN id_projeto END) AS projetos_inferidos,
                COUNT(DISTINCT CASE WHEN flag_aprovado = 1 THEN id_projeto END) AS projetos_aprovados
            FROM vfact_projeto_pesquisa_resolved{w_proj}
            """,
            p_proj,
        )

        w_bolsa, p_bolsa = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            _ano_clause("ano", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("programa_fomento", programa_fomento),
        ])
        bolsa_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_orientacao) AS total_orientacoes,
                COUNT(DISTINCT CASE WHEN modalidade = 'BOLSISTA' THEN id_pessoa_orientado END) AS bolsistas_distintos,
                COUNT(DISTINCT CASE WHEN modalidade = 'VOLUNTARIO' THEN id_pessoa_orientado END) AS voluntarios_distintos,
                ROUND(COALESCE(SUM(investimento_total_estimado), 0), 2) AS investimento_estimado
            FROM vfact_orientacao_bolsa_resolved{w_bolsa}
            """,
            p_bolsa,
        )

        # Produção científica não possui grande_area (BR03 / rules.md)
        w_prod, p_prod = _where([
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            _ano_clause("ano", ano),
        ])
        prod_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_producao) AS obras_unicas,
                COUNT(DISTINCT CASE WHEN flag_artigo_periodico = 1 THEN id_producao END) AS artigos_periodico,
                COUNT(DISTINCT CASE WHEN flag_patente_software = 1 OR flag_software_sem_patente = 1 THEN id_producao END) AS softwares_patentes,
                COUNT(DISTINCT id_pessoa_autor) AS autores_distintos
            FROM vfact_producao_cientifica_resolved{w_prod}
            """,
            p_prod,
        )

        w_cv, p_cv = _where([
            _campus_clause("vfact_pesquisador_curriculo_resolved", campus),
            _eq_or_like("grandes_areas", grande_area, exact_like=False),
        ])
        cv_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_pessoa_pesquisador) AS pesquisadores_lattes,
                COUNT(DISTINCT CASE WHEN flag_bolsista_produtividade = 1 THEN id_pessoa_pesquisador END) AS bolsistas_produtividade
            FROM vfact_pesquisador_curriculo_resolved{w_cv}
            """,
            p_cv,
        )

        w_grp, p_grp = _where([
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", campus),
            _eq_or_like("grande_area", grande_area),
            ("(ano_formacao IS NULL OR ano_formacao <= ?)", [MAX_ANO_INICIO]),
            ("situacao_grupo LIKE ?", ["CERTIFICADO%"]),
        ])
        grp_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_grupo_pesquisa) AS grupos_certificados,
                COUNT(DISTINCT CASE WHEN flag_ativo = 1 THEN id_pessoa_membro END) AS membros_ativos_grupos,
                COUNT(DISTINCT CASE WHEN flag_lider = 1 THEN id_pessoa_membro END) AS lideres_grupos
            FROM vfact_grupo_pesquisa_membro_resolved{w_grp}
            """,
            p_grp,
        )

        # Evolução anual (Pesquisa)
        series_map: dict[int, dict[str, int]] = {}

        def _acc_p(rows: list[dict[str, Any]], key: str) -> None:
            for r in rows:
                y = r.get("ano")
                if y is None:
                    continue
                yi = int(y)
                bucket = series_map.setdefault(yi, {"ano": yi, "projetos": 0, "orientacoes": 0, "obras_unicas": 0})
                bucket[key] = int(r.get("total") or 0)

        w_py, p_py = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("natureza_projeto", natureza_projeto),
            _evolucao_ano_clause("ano_inicio", ano),
        ])
        _acc_p(
            _fetchall(
                conn,
                f"SELECT ano_inicio AS ano, COUNT(DISTINCT id_projeto) AS total "
                f"FROM vfact_projeto_pesquisa_resolved{w_py} GROUP BY ano_inicio",
                p_py,
            ),
            "projetos",
        )

        w_by, p_by = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            _ano_clause("ano", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("programa_fomento", programa_fomento),
            _evolucao_ano_clause("ano", ano),
        ])
        _acc_p(
            _fetchall(
                conn,
                f"SELECT ano, COUNT(DISTINCT id_orientacao) AS total "
                f"FROM vfact_orientacao_bolsa_resolved{w_by} GROUP BY ano",
                p_by,
            ),
            "orientacoes",
        )

        w_ly, p_ly = _where([
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            _ano_clause("ano", ano),
            _evolucao_ano_clause("ano", ano),
        ])
        _acc_p(
            _fetchall(
                conn,
                f"SELECT ano, COUNT(DISTINCT id_producao) AS total "
                f"FROM vfact_producao_cientifica_resolved{w_ly} GROUP BY ano",
                p_ly,
            ),
            "obras_unicas",
        )
        evolucao_anual = [series_map[y] for y in sorted(series_map.keys())]

        # Bolsas por programa
        w_bp, p_bp = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            _ano_clause("ano", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("programa_fomento", programa_fomento),
            ("programa_fomento IS NOT NULL AND programa_fomento <> 'Não Informado'", []),
        ])
        bolsas_por_programa = _fetchall(
            conn,
            f"""
            SELECT
                programa_fomento AS programa,
                COUNT(DISTINCT CASE WHEN modalidade = 'BOLSISTA' THEN id_orientacao END) AS bolsistas,
                COUNT(DISTINCT CASE WHEN modalidade = 'VOLUNTARIO' THEN id_orientacao END) AS voluntarios,
                COUNT(DISTINCT id_orientacao) AS total_orientacoes,
                ROUND(COALESCE(SUM(investimento_total_estimado), 0), 2) AS investimento_estimado
            FROM vfact_orientacao_bolsa_resolved{w_bp}
            GROUP BY programa_fomento
            ORDER BY total_orientacoes DESC, programa_fomento ASC
            LIMIT 10
            """,
            p_bp,
        )

        # Produções por tipo macro (obras únicas)
        w_pt, p_pt = _where([
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            _ano_clause("ano", ano),
            ("tipo_macro_producao IS NOT NULL AND tipo_macro_producao <> 'Não Informado'", []),
        ])
        producoes_por_tipo = _fetchall(
            conn,
            f"""
            SELECT
                tipo_macro_producao AS tipo,
                COUNT(DISTINCT id_producao) AS obras_unicas
            FROM vfact_producao_cientifica_resolved{w_pt}
            GROUP BY tipo_macro_producao
            ORDER BY obras_unicas DESC, tipo_macro_producao ASC
            """,
            p_pt,
        )

        # Projetos por natureza e por parecer
        w_pn, p_pn = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("natureza_projeto", natureza_projeto),
            ("natureza_projeto IS NOT NULL AND natureza_projeto <> 'Não Informado'", []),
        ])
        projetos_por_natureza = _fetchall(
            conn,
            f"""
            SELECT natureza_projeto AS natureza, COUNT(DISTINCT id_projeto) AS total
            FROM vfact_projeto_pesquisa_resolved{w_pn}
            GROUP BY natureza_projeto
            ORDER BY total DESC, natureza_projeto ASC
            """,
            p_pn,
        )

    avisos = [
        "Investimento em bolsas é uma estimativa calculada (não folha de pagamento comprovada). Projetos sigilosos e orientações vinculadas são excluídos da base analítica.",
    ]
    if ano is None:
        avisos.append(
            f"O gráfico de evolução anual exibe a série histórica a partir de {MIN_ANO_SERIE_HISTORICA}; os cartões de indicadores consideram todo o histórico até {MAX_ANO_INICIO}."
        )
    else:
        avisos.append(
            "Projetos inferidos de orientações não possuem data de início e ficam fora do filtro por ano; currículos Lattes e grupos certificados do CNPq refletem o total do campus."
        )
    if grande_area:
        avisos.append("A frente de produção científica (Lattes) não possui coluna de grande área e exibe o recorte por campus/ano.")
    if natureza_projeto:
        avisos.append("O filtro de natureza do projeto aplica-se apenas a Projetos de Pesquisa (SigPesq).")
    if programa_fomento:
        avisos.append("O filtro de programa de fomento aplica-se apenas a Orientações e Bolsas.")

    return {
        "kpis": {
            "total_projetos": int(proj_kpis.get("total_projetos") or 0),
            "projetos_completos": int(proj_kpis.get("projetos_completos") or 0),
            "projetos_inferidos": int(proj_kpis.get("projetos_inferidos") or 0),
            "projetos_aprovados": int(proj_kpis.get("projetos_aprovados") or 0),
            "total_orientacoes": int(bolsa_kpis.get("total_orientacoes") or 0),
            "bolsistas_distintos": int(bolsa_kpis.get("bolsistas_distintos") or 0),
            "voluntarios_distintos": int(bolsa_kpis.get("voluntarios_distintos") or 0),
            "investimento_estimado": float(bolsa_kpis.get("investimento_estimado") or 0.0),
            "obras_unicas": int(prod_kpis.get("obras_unicas") or 0),
            "artigos_periodico": int(prod_kpis.get("artigos_periodico") or 0),
            "softwares_patentes": int(prod_kpis.get("softwares_patentes") or 0),
            "autores_distintos": int(prod_kpis.get("autores_distintos") or 0),
            "pesquisadores_lattes": int(cv_kpis.get("pesquisadores_lattes") or 0),
            "bolsistas_produtividade": int(cv_kpis.get("bolsistas_produtividade") or 0),
            "grupos_certificados": int(grp_kpis.get("grupos_certificados") or 0),
            "membros_ativos_grupos": int(grp_kpis.get("membros_ativos_grupos") or 0),
            "lideres_grupos": int(grp_kpis.get("lideres_grupos") or 0),
        },
        "evolucao_anual": evolucao_anual,
        "bolsas_por_programa": bolsas_por_programa,
        "producoes_por_tipo": producoes_por_tipo,
        "projetos_por_natureza": projetos_por_natureza,
        "avisos": avisos,
    }


@rpc("inicio.extensao")
def extensao(params: dict) -> dict[str, Any]:
    clean = validate(_EXTENSAO_SPEC, params)
    campus = _norm_campus(clean.get("campus"))
    ano = clean.get("ano")
    grande_area = (clean.get("grande_area") or "").strip()
    natureza = (clean.get("natureza") or "").strip()
    tipo_acao = (clean.get("tipo_acao") or "").strip()

    with connect_dados() as conn:
        w_acao, p_acao = _extensao_acao_where(campus, ano, grande_area, natureza, tipo_acao, alias="a")
        acao_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT a.id_acao) AS total_acoes,
                COUNT(DISTINCT CASE WHEN a.natureza LIKE 'Extensão' THEN a.id_acao END) AS acoes_extensao,
                COUNT(DISTINCT CASE WHEN a.orgao_fomento <> 'Recurso Próprio / Sem Fomento' AND a.orgao_fomento <> 'Não Informado' THEN a.id_acao END) AS acoes_fomento_externo,
                COUNT(DISTINCT CASE WHEN a.flag_relatorio_aprovado = 0 THEN a.id_acao END) AS pendencias_relatorio,
                COUNT(DISTINCT CASE WHEN NOT EXISTS (
                    SELECT 1 FROM vfact_extensao_participacao_resolved p WHERE p.id_acao = a.id_acao
                ) THEN a.id_acao END) AS acoes_sem_participacao
            FROM vfact_extensao_acao_resolved a{w_acao}
            """,
            p_acao,
        )

        # Participações vinculadas às ações do filtro (quando natureza/tipo/área são usados, cruza via id_acao)
        w_part, p_part = _where([
            _campus_clause("vfact_extensao_participacao_resolved", campus, alias="p"),
            _ano_clause("ano_participacao", ano, alias="p"),
            _eq_or_like("grande_area", grande_area, alias="p"),
            _eq_or_like("tipo_acao", tipo_acao, alias="p"),
            _eq_or_like("natureza", natureza, alias="a") if natureza else (None, []),
        ])
        join_a_part = " INNER JOIN vfact_extensao_acao_resolved a ON p.id_acao = a.id_acao" if natureza else ""
        part_kpis = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(*) AS total_participacoes,
                COUNT(DISTINCT p.id_pessoa_participante) AS publico_distinto,
                COALESCE(SUM(p.flag_certificado), 0) AS total_certificados,
                ROUND(COALESCE(SUM(p.carga_horaria), 0), 1) AS carga_horaria_total
            FROM vfact_extensao_participacao_resolved p{join_a_part}{w_part}
            """,
            p_part,
        )

        # Extensionistas distintos (coordenadores + equipe de execução, sem público atendido — BR05)
        w_coord, p_coord = _where([
            *_extensao_acao_filter_parts(campus, ano, grande_area, natureza, tipo_acao, alias="a"),
            ("a.id_pessoa_coordenador IS NOT NULL", []),
        ])
        w_eq, p_eq = _where([
            _campus_clause("vfact_extensao_equipe_execucao_resolved", campus, alias="e"),
            _ano_clause("ano_inicio", ano, alias="e"),
            _eq_or_like("grande_area", grande_area, alias="e"),
            _eq_or_like("tipo_acao", tipo_acao, alias="e"),
            _eq_or_like("natureza", natureza, alias="a") if natureza else (None, []),
            ("e.id_pessoa_membro IS NOT NULL", []),
        ])
        join_a_eq = " INNER JOIN vfact_extensao_acao_resolved a ON e.id_acao = a.id_acao" if natureza else ""
        extensionistas_distintos = _fetchone(
            conn,
            f"""
            SELECT COUNT(*) AS total FROM (
                SELECT DISTINCT a.id_pessoa_coordenador AS id_pessoa
                FROM vfact_extensao_acao_resolved a{w_coord}
                UNION
                SELECT DISTINCT e.id_pessoa_membro AS id_pessoa
                FROM vfact_extensao_equipe_execucao_resolved e{join_a_eq}{w_eq}
            )
            """,
            [*p_coord, *p_eq],
        ).get("total", 0)

        # Evolução anual (ações e público atendido)
        series_map: dict[int, dict[str, int]] = {}
        w_ay, p_ay = _where([
            *_extensao_acao_filter_parts(campus, ano, grande_area, natureza, tipo_acao, alias="a"),
            _evolucao_ano_clause("ano_cadastro", ano, alias="a"),
        ])
        for r in _fetchall(
            conn,
            f"SELECT a.ano_cadastro AS ano, COUNT(DISTINCT a.id_acao) AS total "
            f"FROM vfact_extensao_acao_resolved a{w_ay} GROUP BY a.ano_cadastro",
            p_ay,
        ):
            yi = int(r["ano"])
            series_map.setdefault(yi, {"ano": yi, "acoes": 0, "participacoes": 0, "publico_distinto": 0})
            series_map[yi]["acoes"] = int(r["total"] or 0)

        w_py, p_py = _where([
            _campus_clause("vfact_extensao_participacao_resolved", campus, alias="p"),
            _ano_clause("ano_participacao", ano, alias="p"),
            _eq_or_like("grande_area", grande_area, alias="p"),
            _eq_or_like("tipo_acao", tipo_acao, alias="p"),
            _eq_or_like("natureza", natureza, alias="a") if natureza else (None, []),
            _evolucao_ano_clause("ano_participacao", ano, alias="p"),
        ])
        for r in _fetchall(
            conn,
            f"SELECT p.ano_participacao AS ano, COUNT(*) AS participacoes, COUNT(DISTINCT p.id_pessoa_participante) AS publico "
            f"FROM vfact_extensao_participacao_resolved p{join_a_part}{w_py} GROUP BY p.ano_participacao",
            p_py,
        ):
            yi = int(r["ano"])
            series_map.setdefault(yi, {"ano": yi, "acoes": 0, "participacoes": 0, "publico_distinto": 0})
            series_map[yi]["participacoes"] = int(r["participacoes"] or 0)
            series_map[yi]["publico_distinto"] = int(r["publico"] or 0)
        evolucao_anual = [series_map[y] for y in sorted(series_map.keys())]

        # Distribuições
        acoes_por_tipo = _fetchall(
            conn,
            f"""
            SELECT a.tipo_acao, COUNT(DISTINCT a.id_acao) AS total
            FROM vfact_extensao_acao_resolved a{w_acao}
            GROUP BY a.tipo_acao
            ORDER BY total DESC, a.tipo_acao ASC
            """,
            p_acao,
        )
        w_area, p_area = _where([
            *_extensao_acao_filter_parts(campus, ano, grande_area, natureza, tipo_acao, alias="a"),
            ("a.grande_area IS NOT NULL AND a.grande_area <> 'Não Informado'", []),
        ])
        acoes_por_area = _fetchall(
            conn,
            f"""
            SELECT a.grande_area, COUNT(DISTINCT a.id_acao) AS total
            FROM vfact_extensao_acao_resolved a{w_area}
            GROUP BY a.grande_area
            ORDER BY total DESC, a.grande_area ASC
            LIMIT 8
            """,
            p_area,
        )

        w_eq_v, p_eq_v = _where([
            _campus_clause("vfact_extensao_equipe_execucao_resolved", campus, alias="e"),
            _ano_clause("ano_inicio", ano, alias="e"),
            _eq_or_like("grande_area", grande_area, alias="e"),
            _eq_or_like("tipo_acao", tipo_acao, alias="e"),
            _eq_or_like("natureza", natureza, alias="a") if natureza else (None, []),
            ("e.vinculo IS NOT NULL AND e.vinculo <> 'Não Informado'", []),
        ])
        equipe_por_vinculo = _fetchall(
            conn,
            f"""
            SELECT
                e.vinculo,
                COUNT(*) AS vinculos,
                COUNT(DISTINCT e.id_pessoa_membro) AS pessoas_distintas
            FROM vfact_extensao_equipe_execucao_resolved e{join_a_eq}{w_eq_v}
            GROUP BY e.vinculo
            ORDER BY pessoas_distintas DESC, e.vinculo ASC
            """,
            p_eq_v,
        )

    avisos_ext = [
        "Ações de extensão não possuem valores monetários (R$) nem data de término registrada; o recorte anual utiliza ano_cadastro (ações), ano_participacao (público) e ano_inicio (equipe).",
    ]
    if ano is None:
        avisos_ext.append(
            f"O gráfico de evolução anual exibe a série histórica a partir de {MIN_ANO_SERIE_HISTORICA}; os cartões de indicadores consideram todo o histórico até {MAX_ANO_INICIO}."
        )

    return {
        "kpis": {
            "total_acoes": int(acao_kpis.get("total_acoes") or 0),
            "acoes_extensao": int(acao_kpis.get("acoes_extensao") or 0),
            "total_participacoes": int(part_kpis.get("total_participacoes") or 0),
            "publico_distinto": int(part_kpis.get("publico_distinto") or 0),
            "total_certificados": int(part_kpis.get("total_certificados") or 0),
            "carga_horaria_total": float(part_kpis.get("carga_horaria_total") or 0.0),
            "extensionistas_distintos": int(extensionistas_distintos or 0),
            "acoes_fomento_externo": int(acao_kpis.get("acoes_fomento_externo") or 0),
            "pendencias_relatorio": int(acao_kpis.get("pendencias_relatorio") or 0),
            "acoes_sem_participacao": int(acao_kpis.get("acoes_sem_participacao") or 0),
        },
        "evolucao_anual": evolucao_anual,
        "acoes_por_tipo": acoes_por_tipo,
        "acoes_por_area": acoes_por_area,
        "equipe_por_vinculo": equipe_por_vinculo,
        "avisos": avisos_ext,
    }


def _lista_query_config(
    entidade: str,
    campus: str,
    ano: int | None,
    grande_area: str,
    natureza_projeto: str,
    programa_fomento: str,
    natureza: str,
    tipo_acao: str,
    busca: str,
) -> tuple[str, str, list[Any], list[dict[str, str]], dict[str, str]]:
    """Devolve (count_sql, data_sql_sem_limit, params, columns_meta, field_formats)."""
    if entidade == "projetos":
        w, p = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", campus),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("natureza_projeto", natureza_projeto),
            _search_clause(
                ("titulo_projeto", "coordenador_nome", "grande_area", "area_conhecimento", "parceiros_demandantes", "palavras_chave"),
                busca,
            ),
        ])
        count_sql = f"SELECT COUNT(DISTINCT id_projeto) FROM vfact_projeto_pesquisa_resolved{w}"
        data_sql = f"""
            SELECT
                titulo_projeto,
                coordenador_nome,
                natureza_projeto,
                parecer_diretoria,
                grande_area,
                ano_inicio,
                campus,
                parceiros_demandantes
            FROM vfact_projeto_pesquisa_resolved{w}
            ORDER BY COALESCE(ano_inicio, 0) DESC, titulo_projeto ASC
        """
        cols = [
            {"key": "titulo_projeto", "label": "Título do projeto"},
            {"key": "coordenador_nome", "label": "Coordenador"},
            {"key": "natureza_projeto", "label": "Natureza"},
            {"key": "parecer_diretoria", "label": "Parecer"},
            {"key": "grande_area", "label": "Grande área"},
            {"key": "ano_inicio", "label": "Ano"},
            {"key": "campus", "label": "Campus"},
            {"key": "parceiros_demandantes", "label": "Parceiros demandantes"},
        ]
        fmts = {"ano_inicio": "text"}
        return count_sql, data_sql, p, cols, fmts

    if entidade == "bolsas":
        w, p = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", campus),
            _ano_clause("ano", ano),
            _eq_or_like("grande_area", grande_area),
            _eq_or_like("programa_fomento", programa_fomento),
            _search_clause(
                ("titulo_plano_trabalho", "titulo_projeto", "nome_orientado", "nome_orientador", "programa_fomento", "agencia_financiadora"),
                busca,
            ),
        ])
        count_sql = f"SELECT COUNT(DISTINCT id_orientacao) FROM vfact_orientacao_bolsa_resolved{w}"
        data_sql = f"""
            SELECT
                titulo_plano_trabalho,
                titulo_projeto,
                nome_orientado,
                nome_orientador,
                programa_fomento,
                modalidade,
                ano,
                ROUND(COALESCE(investimento_total_estimado, 0), 2) AS investimento_total_estimado,
                campus
            FROM vfact_orientacao_bolsa_resolved{w}
            ORDER BY COALESCE(ano, 0) DESC, investimento_total_estimado DESC, titulo_plano_trabalho ASC
        """
        cols = [
            {"key": "titulo_plano_trabalho", "label": "Plano de trabalho"},
            {"key": "titulo_projeto", "label": "Projeto"},
            {"key": "nome_orientado", "label": "Orientando"},
            {"key": "nome_orientador", "label": "Orientador"},
            {"key": "programa_fomento", "label": "Programa"},
            {"key": "modalidade", "label": "Modalidade"},
            {"key": "ano", "label": "Ano"},
            {"key": "investimento_total_estimado", "label": "Investimento estimado (R$)"},
            {"key": "campus", "label": "Campus"},
        ]
        fmts = {"ano": "text", "investimento_total_estimado": "currency"}
        return count_sql, data_sql, p, cols, fmts

    if entidade == "producoes":
        base_parts = [
            _campus_clause("vfact_producao_cientifica_resolved", campus),
            _ano_clause("ano", ano),
        ]
        search_part = _search_clause(
            ("titulo_producao", "nome_autor", "veiculo_publicacao", "tipo_macro_producao", "subtipo_producao"),
            busca,
        )
        if search_part[0]:
            # Filtra primeiro os id_producao que casam com a busca para preservar todos os coautores no GROUP_CONCAT.
            w_match, p_match = _where([*base_parts, search_part])
            w, p = _where([
                *base_parts,
                (f"id_producao IN (SELECT DISTINCT id_producao FROM vfact_producao_cientifica_resolved{w_match})", p_match),
            ])
        else:
            w, p = _where(base_parts)
        count_sql = f"SELECT COUNT(DISTINCT id_producao) FROM vfact_producao_cientifica_resolved{w}"
        data_sql = f"""
            SELECT
                MAX(titulo_producao) AS titulo_producao,
                MAX(ano) AS ano,
                MAX(tipo_macro_producao) AS tipo_macro_producao,
                MAX(subtipo_producao) AS subtipo_producao,
                MAX(veiculo_publicacao) AS veiculo_publicacao,
                REPLACE(GROUP_CONCAT(DISTINCT nome_autor), ',', ', ') AS autores,
                MAX(campus) AS campus
            FROM vfact_producao_cientifica_resolved{w}
            GROUP BY id_producao
            ORDER BY COALESCE(MAX(ano), 0) DESC, MAX(titulo_producao) ASC
        """
        cols = [
            {"key": "titulo_producao", "label": "Título da obra"},
            {"key": "ano", "label": "Ano"},
            {"key": "tipo_macro_producao", "label": "Tipo"},
            {"key": "subtipo_producao", "label": "Subtipo"},
            {"key": "veiculo_publicacao", "label": "Veículo"},
            {"key": "autores", "label": "Autores"},
            {"key": "campus", "label": "Campus"},
        ]
        fmts = {"ano": "text"}
        return count_sql, data_sql, p, cols, fmts

    if entidade == "pesquisadores":
        w, p = _where([
            _campus_clause("vfact_pesquisador_curriculo_resolved", campus),
            _eq_or_like("grandes_areas", grande_area, exact_like=False),
            _search_clause(
                ("nome_pesquisador", "titulacao", "grandes_areas", "areas_atuacao", "linhas_pesquisa", "idiomas", "bolsa_produtividade"),
                busca,
            ),
        ])
        count_sql = f"SELECT COUNT(DISTINCT id_pessoa_pesquisador) FROM vfact_pesquisador_curriculo_resolved{w}"
        data_sql = f"""
            SELECT
                nome_pesquisador,
                titulacao,
                bolsa_produtividade,
                grandes_areas,
                linhas_pesquisa,
                campus,
                CASE
                    WHEN id_lattes IS NOT NULL
                         AND LENGTH(TRIM(id_lattes)) = 16
                         AND TRIM(id_lattes) NOT GLOB '*[^0-9]*'
                    THEN 'http://lattes.cnpq.br/' || TRIM(id_lattes)
                    ELSE ''
                END AS link_lattes
            FROM vfact_pesquisador_curriculo_resolved{w}
            ORDER BY flag_bolsista_produtividade DESC, nome_pesquisador ASC
        """
        cols = [
            {"key": "nome_pesquisador", "label": "Pesquisador"},
            {"key": "titulacao", "label": "Titulação"},
            {"key": "bolsa_produtividade", "label": "Bolsa PQ"},
            {"key": "grandes_areas", "label": "Grandes áreas"},
            {"key": "linhas_pesquisa", "label": "Linhas de pesquisa"},
            {"key": "campus", "label": "Campus"},
            {"key": "link_lattes", "label": "Currículo Lattes"},
        ]
        return count_sql, data_sql, p, cols, {}

    if entidade == "grupos":
        base_parts = [
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", campus),
            _eq_or_like("grande_area", grande_area),
            ("(ano_formacao IS NULL OR ano_formacao <= ?)", [MAX_ANO_INICIO]),
        ]
        search_part = _search_clause(
            ("nome_grupo", "sigla_grupo", "nome_membro", "grande_area", "area_conhecimento", "linhas_pesquisa", "instituicoes_parceiras"),
            busca,
        )
        if search_part[0]:
            # Filtra primeiro os id_grupo_pesquisa que casam com a busca para preservar membros_ativos e lideres completos.
            w_match, p_match = _where([*base_parts, search_part])
            w, p = _where([
                *base_parts,
                (
                    f"id_grupo_pesquisa IN (SELECT DISTINCT id_grupo_pesquisa FROM vfact_grupo_pesquisa_membro_resolved{w_match})",
                    p_match,
                ),
            ])
        else:
            w, p = _where(base_parts)
        count_sql = f"SELECT COUNT(DISTINCT id_grupo_pesquisa) FROM vfact_grupo_pesquisa_membro_resolved{w}"
        data_sql = f"""
            SELECT
                nome_grupo,
                MAX(situacao_grupo) AS situacao_grupo,
                MAX(ano_formacao) AS ano_formacao,
                MAX(grande_area) AS grande_area,
                COUNT(DISTINCT CASE WHEN flag_ativo = 1 THEN id_pessoa_membro END) AS membros_ativos,
                COALESCE(REPLACE(GROUP_CONCAT(DISTINCT CASE WHEN flag_lider = 1 THEN nome_membro END), ',', ', '), 'Não Informado') AS lideres,
                MAX(instituicoes_parceiras) AS instituicoes_parceiras,
                MAX(campus) AS campus
            FROM vfact_grupo_pesquisa_membro_resolved{w}
            GROUP BY id_grupo_pesquisa, nome_grupo
            ORDER BY membros_ativos DESC, nome_grupo ASC
        """
        cols = [
            {"key": "nome_grupo", "label": "Grupo de pesquisa"},
            {"key": "situacao_grupo", "label": "Situação"},
            {"key": "ano_formacao", "label": "Ano formação"},
            {"key": "grande_area", "label": "Grande área"},
            {"key": "membros_ativos", "label": "Membros ativos"},
            {"key": "lideres", "label": "Líderes"},
            {"key": "instituicoes_parceiras", "label": "Instituições parceiras"},
            {"key": "campus", "label": "Campus"},
        ]
        fmts = {"ano_formacao": "text", "membros_ativos": "integer"}
        return count_sql, data_sql, p, cols, fmts

    if entidade in ("acoes", "fomento", "pendencias", "sem_participacao"):
        extra: list[tuple[str | None, list[Any]]] = []
        if entidade == "fomento":
            extra.append(("a.orgao_fomento <> 'Recurso Próprio / Sem Fomento' AND a.orgao_fomento <> 'Não Informado'", []))
        elif entidade == "pendencias":
            extra.append(("a.flag_relatorio_aprovado = 0", []))
        elif entidade == "sem_participacao":
            extra.append((
                "NOT EXISTS (SELECT 1 FROM vfact_extensao_participacao_resolved p WHERE p.id_acao = a.id_acao)",
                [],
            ))

        w, p = _where([
            *_extensao_acao_filter_parts(campus, ano, grande_area, natureza, tipo_acao, alias="a"),
            *extra,
            _search_clause(
                ("a.titulo_acao", "a.coordenador_nome", "a.tipo_acao", "a.natureza", "a.grande_area", "a.orgao_fomento"),
                busca,
            ),
        ])
        count_sql = f"SELECT COUNT(DISTINCT a.id_acao) FROM vfact_extensao_acao_resolved a{w}"
        data_sql = f"""
            SELECT
                a.titulo_acao,
                a.tipo_acao,
                a.natureza,
                a.coordenador_nome,
                a.grande_area,
                a.ano_cadastro,
                a.orgao_fomento,
                CASE WHEN a.flag_relatorio_aprovado = 1 THEN 'Aprovado' ELSE 'Pendente' END AS status_relatorio,
                a.qtd_equipe_execucao,
                a.campus
            FROM vfact_extensao_acao_resolved a{w}
            ORDER BY COALESCE(a.ano_cadastro, 0) DESC, a.titulo_acao ASC
        """
        cols = [
            {"key": "titulo_acao", "label": "Título da ação"},
            {"key": "tipo_acao", "label": "Tipo"},
            {"key": "natureza", "label": "Natureza"},
            {"key": "coordenador_nome", "label": "Coordenador"},
            {"key": "grande_area", "label": "Grande área"},
            {"key": "ano_cadastro", "label": "Ano"},
            {"key": "orgao_fomento", "label": "Órgão de fomento"},
            {"key": "status_relatorio", "label": "Relatório"},
            {"key": "qtd_equipe_execucao", "label": "Equipe"},
            {"key": "campus", "label": "Campus"},
        ]
        fmts = {"ano_cadastro": "text", "qtd_equipe_execucao": "integer"}
        return count_sql, data_sql, p, cols, fmts

    # entidade == "extensionistas" (coordenadores + equipe de execução, sem público atendido — BR05)
    coord_base_parts = [
        *_extensao_acao_filter_parts(campus, ano, grande_area, natureza, tipo_acao, alias="a"),
        ("a.id_pessoa_coordenador IS NOT NULL", []),
    ]
    join_a_eq = " INNER JOIN vfact_extensao_acao_resolved a ON e.id_acao = a.id_acao" if natureza else ""
    eq_base_parts = [
        _campus_clause("vfact_extensao_equipe_execucao_resolved", campus, alias="e"),
        _ano_clause("ano_inicio", ano, alias="e"),
        _eq_or_like("grande_area", grande_area, alias="e"),
        _eq_or_like("tipo_acao", tipo_acao, alias="e"),
        _eq_or_like("natureza", natureza, alias="a") if natureza else (None, []),
        ("e.id_pessoa_membro IS NOT NULL", []),
    ]
    w_coord, p_coord = _where(coord_base_parts)
    w_eq, p_eq = _where(eq_base_parts)
    coord_search = _search_clause(("a.coordenador_nome", "a.titulo_acao", "'Coordenador(a)'"), busca)
    eq_search = _search_clause(("e.nome_membro", "e.vinculo", "e.papel_membro", "e.titulo_acao"), busca)

    pessoas_cte = f"""
        pessoas AS (
            SELECT
                a.id_pessoa_coordenador AS id_pessoa,
                a.coordenador_nome AS nome,
                'Coordenador(a)' AS papel,
                a.id_acao AS id_acao,
                NULL AS id_membro_equipe,
                a.campus AS campus
            FROM vfact_extensao_acao_resolved a{w_coord}
            UNION ALL
            SELECT
                e.id_pessoa_membro AS id_pessoa,
                e.nome_membro AS nome,
                COALESCE(NULLIF(TRIM(e.papel_membro), ''), e.vinculo, 'Equipe') AS papel,
                e.id_acao AS id_acao,
                e.id_membro_equipe AS id_membro_equipe,
                e.campus AS campus
            FROM vfact_extensao_equipe_execucao_resolved e{join_a_eq}{w_eq}
        )
    """
    if coord_search[0] and eq_search[0]:
        # Filtra primeiro os id_pessoa que casam com a busca para preservar papeis, acoes_distintas e vinculos_equipe completos.
        w_coord_m, p_coord_m = _where([*coord_base_parts, coord_search])
        w_eq_m, p_eq_m = _where([*eq_base_parts, eq_search])
        cte = f"""
            WITH {pessoas_cte},
            matched_ids AS (
                SELECT a.id_pessoa_coordenador AS id_pessoa
                FROM vfact_extensao_acao_resolved a{w_coord_m}
                UNION
                SELECT e.id_pessoa_membro AS id_pessoa
                FROM vfact_extensao_equipe_execucao_resolved e{join_a_eq}{w_eq_m}
            )
        """
        filter_matched = " WHERE id_pessoa IN (SELECT id_pessoa FROM matched_ids)"
        params_all = [*p_coord, *p_eq, *p_coord_m, *p_eq_m]
    else:
        cte = f"WITH {pessoas_cte}"
        filter_matched = ""
        params_all = [*p_coord, *p_eq]

    count_sql = f"{cte} SELECT COUNT(DISTINCT id_pessoa) FROM pessoas{filter_matched}"
    data_sql = f"""
        {cte}
        SELECT
            MAX(nome) AS nome,
            REPLACE(GROUP_CONCAT(DISTINCT papel), ',', ', ') AS papeis,
            COUNT(DISTINCT id_acao) AS acoes_distintas,
            COUNT(DISTINCT id_membro_equipe) AS vinculos_equipe,
            MAX(campus) AS campus
        FROM pessoas{filter_matched}
        GROUP BY id_pessoa
        ORDER BY acoes_distintas DESC, vinculos_equipe DESC, nome ASC
    """
    cols = [
        {"key": "nome", "label": "Extensionista"},
        {"key": "papeis", "label": "Papéis / Vínculos"},
        {"key": "acoes_distintas", "label": "Ações distintas"},
        {"key": "vinculos_equipe", "label": "Vínculos em atividades"},
        {"key": "campus", "label": "Campus"},
    ]
    fmts = {"acoes_distintas": "integer", "vinculos_equipe": "integer"}
    return count_sql, data_sql, params_all, cols, fmts


@rpc("inicio.lista")
def lista(params: dict) -> dict[str, Any]:
    clean = validate(_LISTA_SPEC, params)
    entidade = clean["entidade"]
    campus = _norm_campus(clean.get("campus"))
    ano = clean.get("ano")
    grande_area = (clean.get("grande_area") or "").strip()
    natureza_projeto = (clean.get("natureza_projeto") or "").strip()
    programa_fomento = (clean.get("programa_fomento") or "").strip()
    natureza = (clean.get("natureza") or "").strip()
    tipo_acao = (clean.get("tipo_acao") or "").strip()
    busca = (clean.get("busca") or "").strip()
    page = int(clean["page"])
    page_size = int(clean["page_size"])
    export_mode = bool(clean["export"])

    count_sql, data_sql, query_params, cols, fmts = _lista_query_config(
        entidade=entidade,
        campus=campus,
        ano=ano,
        grande_area=grande_area,
        natureza_projeto=natureza_projeto,
        programa_fomento=programa_fomento,
        natureza=natureza,
        tipo_acao=tipo_acao,
        busca=busca,
    )

    with connect_dados() as conn:
        total = int(conn.execute(count_sql, query_params).fetchone()[0] or 0)
        if export_mode:
            rows = _fetchall(conn, f"{data_sql} LIMIT ?", [*query_params, EXPORT_MAX_ROWS])
            truncated = total > EXPORT_MAX_ROWS
        else:
            offset = (page - 1) * page_size
            rows = _fetchall(conn, f"{data_sql} LIMIT ? OFFSET ?", [*query_params, page_size, offset])
            truncated = False

    return {
        "entidade": entidade,
        "columns": cols,
        "field_formats": fmts,
        "rows": rows,
        "total": total,
        "page": 1 if export_mode else page,
        "page_size": EXPORT_MAX_ROWS if export_mode else page_size,
        "truncated": truncated,
        "export_limit": EXPORT_MAX_ROWS,
    }
