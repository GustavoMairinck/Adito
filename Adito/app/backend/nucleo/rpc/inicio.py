"""Endpoints RPC somente-leitura da aba Início (Pesquisa e Produção e Extensão e Comunidade) sobre as views do dados.db."""
from __future__ import annotations

from typing import Any

from core.datastore import connect_dados

from .params import Int, Str, validate
from .registry import rpc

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


def _anos_minimos(
    conn,
    campus: str,
    specs: list[tuple[str, str, str, list[tuple[str | None, list[Any]]] | None]],
) -> dict[str, int | None]:
    """Busca em uma única query SQL o menor ano registrado (<= MAX_ANO_INICIO) de cada base."""
    selects: list[str] = []
    params: list[Any] = []
    for key, view, col, extra in specs:
        parts: list[tuple[str | None, list[Any]]] = [
            _campus_clause(view, campus),
            (f"{col} IS NOT NULL AND {col} <= ?", [MAX_ANO_INICIO]),
        ]
        if extra:
            parts.extend(extra)
        where_sql, sub_params = _where(parts)
        selects.append(f"(SELECT MIN({col}) FROM {view}{where_sql}) AS {key}")
        params.extend(sub_params)
    row = _fetchone(conn, "SELECT " + ", ".join(selects), params)
    return {key: (int(row[key]) if row.get(key) is not None else None) for key, _, _, _ in specs}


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
            ("id_pessoa_participante IS NOT NULL", []),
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

        # Evolução anual dos 4 indicadores principais da Visão Geral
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
                        "publico_atendido": 0,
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

        w_pub_y, p_pub_y = _where([
            _campus_clause("vfact_extensao_participacao_resolved", campus),
            _evolucao_ano_clause("ano_participacao", ano),
            _ano_clause("ano_participacao", ano),
            ("id_pessoa_participante IS NOT NULL", []),
        ])
        _acc(
            _fetchall(
                conn,
                f"SELECT ano_participacao AS ano, COUNT(DISTINCT id_pessoa_participante) AS total "
                f"FROM vfact_extensao_participacao_resolved{w_pub_y} GROUP BY ano_participacao",
                p_pub_y,
            ),
            "publico_atendido",
        )

        evolucao_anual = [series_map[y] for y in sorted(series_map.keys())]
        anos_minimos = _anos_minimos(
            conn,
            campus,
            [
                ("projetos_pesquisa", "vfact_projeto_pesquisa_resolved", "ano_inicio", [_nao_sigiloso_clause()]),
                ("acoes_extensao", "vfact_extensao_acao_resolved", "ano_cadastro", None),
                ("orientacoes_bolsas", "vfact_orientacao_bolsa_resolved", "ano", None),
                (
                    "publico_atendido",
                    "vfact_extensao_participacao_resolved",
                    "ano_participacao",
                    [("id_pessoa_participante IS NOT NULL", [])],
                ),
            ],
        )

    avisos = [
        "Valores monetários de bolsas representam estimativas calculadas a partir das datas e cotas registradas.",
    ]
    if ano is None:
        avisos.append(
            f"Os gráficos anuais exibem a série histórica a partir de {MIN_ANO_SERIE_HISTORICA}; os cartões consideram todo o histórico até {MAX_ANO_INICIO}."
        )
    else:
        avisos.append(
            "Projetos inferidos de orientações não possuem data de início e ficam fora do recorte por ano."
        )

    return {
        "kpis": {
            "projetos_pesquisa": int(projetos or 0),
            "acoes_extensao": int(acoes_src or 0),
            "publico_atendido": int(publico_distinto or 0),
            "orientacoes_bolsas": int(bolsa_row.get("total_orientacoes") or 0),
            "investimento_estimado": float(bolsa_row.get("investimento_estimado") or 0.0),
        },
        "anos_minimos": anos_minimos,
        "evolucao_anual": evolucao_anual,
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
                COUNT(DISTINCT CASE WHEN modalidade = 'VOLUNTARIO' THEN id_pessoa_orientado END) AS voluntarios_distintos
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
                COUNT(DISTINCT CASE WHEN flag_patente_software = 1 OR flag_software_sem_patente = 1 THEN id_producao END) AS softwares_patentes
            FROM vfact_producao_cientifica_resolved{w_prod}
            """,
            p_prod,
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

        anos_minimos = _anos_minimos(
            conn,
            campus,
            [
                ("projetos", "vfact_projeto_pesquisa_resolved", "ano_inicio", [_nao_sigiloso_clause()]),
                ("orientacoes", "vfact_orientacao_bolsa_resolved", "ano", None),
                ("producao", "vfact_producao_cientifica_resolved", "ano", None),
            ],
        )

    avisos = [
        "Projetos sigilosos e orientações vinculadas são excluídos da base analítica.",
    ]
    if ano is None:
        avisos.append(
            f"O gráfico de evolução anual exibe a série histórica a partir de {MIN_ANO_SERIE_HISTORICA}; os cartões de indicadores consideram todo o histórico até {MAX_ANO_INICIO}."
        )
    else:
        avisos.append(
            "Projetos inferidos de orientações não possuem data de início e ficam fora do filtro por ano; grupos certificados do CNPq refletem o total do campus."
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
            "projetos_aprovados": int(proj_kpis.get("projetos_aprovados") or 0),
            "total_orientacoes": int(bolsa_kpis.get("total_orientacoes") or 0),
            "bolsistas_distintos": int(bolsa_kpis.get("bolsistas_distintos") or 0),
            "voluntarios_distintos": int(bolsa_kpis.get("voluntarios_distintos") or 0),
            "obras_unicas": int(prod_kpis.get("obras_unicas") or 0),
            "artigos_periodico": int(prod_kpis.get("artigos_periodico") or 0),
            "softwares_patentes": int(prod_kpis.get("softwares_patentes") or 0),
            "grupos_certificados": int(grp_kpis.get("grupos_certificados") or 0),
            "membros_ativos_grupos": int(grp_kpis.get("membros_ativos_grupos") or 0),
            "lideres_grupos": int(grp_kpis.get("lideres_grupos") or 0),
        },
        "anos_minimos": anos_minimos,
        "evolucao_anual": evolucao_anual,
        "bolsas_por_programa": bolsas_por_programa,
        "producoes_por_tipo": producoes_por_tipo,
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
                COUNT(DISTINCT CASE WHEN a.natureza LIKE 'Extensão' THEN a.id_acao END) AS acoes_extensao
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

        # Evolução anual (ações cadastradas)
        w_ay, p_ay = _where([
            *_extensao_acao_filter_parts(campus, ano, grande_area, natureza, tipo_acao, alias="a"),
            _evolucao_ano_clause("ano_cadastro", ano, alias="a"),
        ])
        evolucao_anual = [
            {"ano": int(r["ano"]), "acoes": int(r["total"] or 0)}
            for r in _fetchall(
                conn,
                f"SELECT a.ano_cadastro AS ano, COUNT(DISTINCT a.id_acao) AS total "
                f"FROM vfact_extensao_acao_resolved a{w_ay} GROUP BY a.ano_cadastro ORDER BY a.ano_cadastro ASC",
                p_ay,
            )
            if r.get("ano") is not None
        ]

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
        anos_minimos = _anos_minimos(
            conn,
            campus,
            [
                ("acoes", "vfact_extensao_acao_resolved", "ano_cadastro", None),
                ("participacoes", "vfact_extensao_participacao_resolved", "ano_participacao", None),
                ("equipe", "vfact_extensao_equipe_execucao_resolved", "ano_inicio", None),
            ],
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
        },
        "anos_minimos": anos_minimos,
        "evolucao_anual": evolucao_anual,
        "acoes_por_tipo": acoes_por_tipo,
        "acoes_por_area": acoes_por_area,
        "equipe_por_vinculo": equipe_por_vinculo,
        "avisos": avisos_ext,
    }

