"""Endpoints RPC somente-leitura do Portal Início (estilo Horizon) sobre as 8 views do dados.db.

Cobre exclusivamente o IFES Campus Serra com teto temporal <= MAX_ANO_INICIO (2026),
exclusão de projetos sigilosos (flag_sigilo = 0), deduplicação de produções científicas
por id_producao, filtro multivalor '; Serra; ' nas views do SRC e busca sem acento
(herdada da função LIKE customizada em core.datastore.connect_dados).
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from typing import Any

from core.datastore import connect_dados, strip_accents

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
    _escape_like,
    _evolucao_ano_clause,
    _fetchall,
    _fetchone,
    _nao_sigiloso_clause,
    _where,
)
from .params import Int, Str, validate
from .registry import rpc

_RE_LATTES = re.compile(r"^\d{16}$")
_RE_SAFE_URL = re.compile(r"^https?://\S+$", re.IGNORECASE)
_RE_DOI_PREFIX = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)
_RE_SLUG_CLEAN = re.compile(r"[^a-z0-9]+")

_CATALOGO_TIPOS = frozenset({
    "pesquisadores",
    "estudantes",
    "grupos",
    "projetos",
    "bolsas",
    "producoes",
    "areas",
    "extensao",
    "ext_extensionistas",
    "ext_temas",
    "ext_comunidade",
    "ext_fomento",
    "ext_pendencias",
})

_DETALHE_TIPOS = frozenset({
    "pesquisador",
    "estudante",
    "grupo",
    "projeto",
    "bolsa",
    "producao",
    "area",
    "extensao",
    "extensionista",
    "tema_extensao",
})


def _clean_text(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s in _SENTINEL_MISSING:
        return None
    return s


def _split_semicolon(val: Any) -> list[str]:
    text = _clean_text(val)
    if not text:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for part in re.split(r"\s*[;|]\s*", text):
        item = part.strip()
        if not item or item in _SENTINEL_MISSING:
            continue
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def _safe_lattes_url(id_lattes: Any) -> str | None:
    raw = str(id_lattes or "").strip()
    if _RE_LATTES.match(raw):
        return f"http://lattes.cnpq.br/{raw}"
    return None


def _safe_http_url(url: Any) -> str | None:
    raw = str(url or "").strip()
    if _RE_SAFE_URL.match(raw):
        return raw
    return None


def _safe_doi_url(doi: Any) -> str | None:
    raw = _clean_text(doi)
    if not raw:
        return None
    cleaned = _RE_DOI_PREFIX.sub("", raw).strip()
    if not cleaned or " " in cleaned or not cleaned.startswith("10."):
        return None
    return f"https://doi.org/{cleaned}"


def _slugify(text: str) -> str:
    norm = strip_accents(text).strip()
    slug = _RE_SLUG_CLEAN.sub("-", norm).strip("-")
    return slug or "area"


def _search_clause(cols: list[str], q: str | None) -> tuple[str | None, list[Any]]:
    term = (q or "").strip()
    if not term:
        return None, []
    pattern = f"%{_escape_like(term)}%"
    expr = " OR ".join(f"COALESCE({c}, '') LIKE ? ESCAPE '\\'" for c in cols)
    return f"({expr})", [pattern] * len(cols)


def _paginate_meta(total: int, page: int, page_size: int) -> dict[str, int]:
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return {
        "total": int(total),
        "page": int(page),
        "page_size": int(page_size),
        "total_pages": int(total_pages),
    }


def _serra_pesquisador_ids(conn) -> set[int]:
    """IDs de pessoas com currículo Lattes ou atuação principal no Campus Serra (para links clicáveis)."""
    ids: set[int] = set()
    queries = [
        ("vfact_pesquisador_curriculo_resolved", "id_pessoa_pesquisador", []),
        ("vfact_projeto_pesquisa_resolved", "id_pessoa_coordenador", [_nao_sigiloso_clause(), _ano_clause("ano_inicio", None)]),
        ("vfact_orientacao_bolsa_resolved", "id_pessoa_orientador", [_ano_clause("ano", None)]),
        ("vfact_grupo_pesquisa_membro_resolved", "id_pessoa_membro", []),
    ]
    for view, col, extra in queries:
        w, p = _where([_campus_clause(view, CAMPUS_INICIO), (f"{col} IS NOT NULL", []), *extra])
        for r in conn.execute(f"SELECT DISTINCT {col} FROM {view}{w}", p).fetchall():
            if r[0] is not None:
                ids.add(int(r[0]))
    return ids


def _serra_estudante_ids(conn) -> set[int]:
    w, p = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_pessoa_orientado IS NOT NULL", []),
    ])
    return {
        int(r[0])
        for r in conn.execute(
            f"SELECT DISTINCT id_pessoa_orientado FROM vfact_orientacao_bolsa_resolved{w}", p
        ).fetchall()
        if r[0] is not None
    }


def _collect_areas_summary(conn) -> list[dict[str, Any]]:
    """Agrega grandes áreas transversalmente nas bases do Campus Serra."""
    buckets: dict[str, dict[str, Any]] = {}

    def _ensure(area_name: str) -> dict[str, Any]:
        key = strip_accents(area_name).strip()
        if key not in buckets:
            buckets[key] = {
                "nome": area_name.strip(),
                "slug": _slugify(area_name),
                "pesquisadores": 0,
                "grupos": 0,
                "projetos": 0,
                "bolsas": 0,
                "extensao": 0,
                "subareas": set(),
            }
        return buckets[key]

    # Pesquisadores (grandes_areas separadas por '; ')
    w, p = _where([_campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO)])
    for r in conn.execute(f"SELECT grandes_areas, areas_atuacao FROM vfact_pesquisador_curriculo_resolved{w}", p).fetchall():
        for ga in _split_semicolon(r[0]):
            _ensure(ga)["pesquisadores"] += 1

    # Grupos certificados
    w, p = _where([
        _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
        ("UPPER(COALESCE(situacao_grupo, '')) LIKE 'CERTIFICADO%'", []),
    ])
    for r in conn.execute(
        f"""
        SELECT grande_area, area_conhecimento, COUNT(DISTINCT id_grupo_pesquisa) AS qtd
        FROM vfact_grupo_pesquisa_membro_resolved{w}
        GROUP BY grande_area, area_conhecimento
        """,
        p,
    ).fetchall():
        ga = _clean_text(r[0])
        if not ga:
            continue
        b = _ensure(ga)
        b["grupos"] += int(r[2] or 0)
        sub = _clean_text(r[1])
        if sub:
            b["subareas"].add(sub)

    # Projetos não sigilosos <= 2026
    w, p = _where([
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", None),
    ])
    for r in conn.execute(
        f"""
        SELECT grande_area, area_conhecimento, COUNT(*) AS qtd
        FROM vfact_projeto_pesquisa_resolved{w}
        GROUP BY grande_area, area_conhecimento
        """,
        p,
    ).fetchall():
        ga = _clean_text(r[0])
        if not ga:
            continue
        b = _ensure(ga)
        b["projetos"] += int(r[2] or 0)
        sub = _clean_text(r[1])
        if sub:
            b["subareas"].add(sub)

    # Bolsas <= 2026
    w, p = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
    ])
    for r in conn.execute(
        f"""
        SELECT grande_area, area_conhecimento, COUNT(*) AS qtd
        FROM vfact_orientacao_bolsa_resolved{w}
        GROUP BY grande_area, area_conhecimento
        """,
        p,
    ).fetchall():
        ga = _clean_text(r[0])
        if not ga:
            continue
        b = _ensure(ga)
        b["bolsas"] += int(r[2] or 0)
        sub = _clean_text(r[1])
        if sub:
            b["subareas"].add(sub)

    items = []
    for b in buckets.values():
        total = b["pesquisadores"] + b["grupos"] + b["projetos"] + b["bolsas"]
        if total == 0:
            continue
        items.append({
            "nome": b["nome"],
            "slug": b["slug"],
            "pesquisadores": b["pesquisadores"],
            "grupos": b["grupos"],
            "projetos": b["projetos"],
            "bolsas": b["bolsas"],
            "total": total,
            "subareas": sorted(b["subareas"], key=lambda s: s.lower()),
        })
    items.sort(key=lambda item: (-item["total"], item["nome"].lower()))
    return items


# ── 1. Resumo da Home do Portal ──────────────────────────────────────────────

@rpc("inicio.portal_resumo")
def portal_resumo(params: dict) -> dict[str, Any]:
    """Retorna os contadores reais dos 8 catálogos do Portal Início (Campus Serra, <= 2026)."""
    validate({}, params)
    with connect_dados() as conn:
        w_pesq, p_pesq = _where([_campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO)])
        pesquisadores = int(
            _fetchone(conn, f"SELECT COUNT(DISTINCT id_pessoa_pesquisador) AS c FROM vfact_pesquisador_curriculo_resolved{w_pesq}", p_pesq).get("c") or 0
        )

        w_est, p_est = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
            ("id_pessoa_orientado IS NOT NULL", []),
        ])
        estudantes = int(
            _fetchone(conn, f"SELECT COUNT(DISTINCT id_pessoa_orientado) AS c FROM vfact_orientacao_bolsa_resolved{w_est}", p_est).get("c") or 0
        )

        w_grp, p_grp = _where([
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
            ("UPPER(COALESCE(situacao_grupo, '')) LIKE 'CERTIFICADO%'", []),
        ])
        grupos = int(
            _fetchone(conn, f"SELECT COUNT(DISTINCT id_grupo_pesquisa) AS c FROM vfact_grupo_pesquisa_membro_resolved{w_grp}", p_grp).get("c") or 0
        )

        w_proj, p_proj = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", None),
        ])
        projetos = int(
            _fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_projeto_pesquisa_resolved{w_proj}", p_proj).get("c") or 0
        )

        w_bol, p_bol = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
        ])
        bolsas = int(
            _fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_orientacao_bolsa_resolved{w_bol}", p_bol).get("c") or 0
        )

        w_prod, p_prod = _where([
            _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
        ])
        producoes = int(
            _fetchone(conn, f"SELECT COUNT(DISTINCT id_producao) AS c FROM vfact_producao_cientifica_resolved{w_prod}", p_prod).get("c") or 0
        )

        w_ext, p_ext = _where([
            _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
            _ano_clause("ano_cadastro", None),
        ])
        extensao = int(
            _fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_extensao_acao_resolved{w_ext}", p_ext).get("c") or 0
        )

        areas = len(_collect_areas_summary(conn))

    return {
        "campus": CAMPUS_INICIO,
        "ano_limite": MAX_ANO_INICIO,
        "contadores": {
            "pesquisadores": pesquisadores,
            "estudantes": estudantes,
            "grupos": grupos,
            "projetos": projetos,
            "bolsas": bolsas,
            "producoes": producoes,
            "areas": areas,
            "extensao": extensao,
        },
    }


# ── 2. Busca Global Unificada ────────────────────────────────────────────────

@rpc("inicio.buscar")
def buscar(params: dict) -> dict[str, Any]:
    """Busca textual unificada (sem acento/caixa) agrupada pelas 8 frentes do Campus Serra."""
    clean = validate(
        {
            "q": Str(default="", max_length=160, allow_blank=True, allow_null=True),
            "limit": Int(default=5, min_value=1),
        },
        params,
    )
    q = (clean["q"] or "").strip()
    limit = min(int(clean["limit"]), 15)
    if not q:
        return {"query": "", "total": 0, "grupos": []}

    grupos_out: list[dict[str, Any]] = []
    total_geral = 0

    with connect_dados() as conn:
        # 1. Pesquisadores
        w, p = _where([
            _campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO),
            _search_clause(["nome_pesquisador", "titulacao", "grandes_areas", "areas_atuacao", "linhas_pesquisa"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_pesquisador_curriculo_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT id_pessoa_pesquisador, nome_pesquisador, titulacao, grandes_areas, flag_bolsista_produtividade, categoria_bolsa_produtividade
                FROM vfact_pesquisador_curriculo_resolved{w}
                ORDER BY nome_pesquisador ASC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "pesquisadores",
                "label": "Pesquisadores",
                "route": "/inicio/pesquisadores",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_pessoa_pesquisador"]),
                        "titulo": r["nome_pesquisador"],
                        "subtitulo": _clean_text(r.get("titulacao")) or "Pesquisador(a)",
                        "meta": f"Bolsista PQ {r['categoria_bolsa_produtividade']}" if r.get("flag_bolsista_produtividade") else (_clean_text(r.get("grandes_areas")) or ""),
                        "route": f"/inicio/pesquisadores/{r['id_pessoa_pesquisador']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

        # 2. Estudantes
        w, p = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
            ("id_pessoa_orientado IS NOT NULL", []),
            _search_clause(["nome_orientado", "curso_orientado", "nivel_treinamento_aluno", "nome_orientador"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(DISTINCT id_pessoa_orientado) AS c FROM vfact_orientacao_bolsa_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT
                    id_pessoa_orientado,
                    MAX(nome_orientado) AS nome_orientado,
                    MAX(curso_orientado) AS curso_orientado,
                    MAX(nivel_treinamento_aluno) AS nivel,
                    COUNT(*) AS qtd_orientacoes
                FROM vfact_orientacao_bolsa_resolved{w}
                GROUP BY id_pessoa_orientado
                ORDER BY nome_orientado ASC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "estudantes",
                "label": "Estudantes",
                "route": "/inicio/estudantes",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_pessoa_orientado"]),
                        "titulo": r["nome_orientado"],
                        "subtitulo": _clean_text(r.get("curso_orientado")) or _clean_text(r.get("nivel")) or "Orientando(a)",
                        "meta": f"{r['qtd_orientacoes']} orientação(ões)",
                        "route": f"/inicio/estudantes/{r['id_pessoa_orientado']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

        # 3. Grupos de Pesquisa
        w, p = _where([
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
            _search_clause(["nome_grupo", "sigla_grupo", "grande_area", "linhas_pesquisa", "nome_membro", "instituicoes_parceiras"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(DISTINCT id_grupo_pesquisa) AS c FROM vfact_grupo_pesquisa_membro_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT
                    id_grupo_pesquisa,
                    MAX(nome_grupo) AS nome_grupo,
                    MAX(sigla_grupo) AS sigla_grupo,
                    MAX(grande_area) AS grande_area,
                    MAX(situacao_grupo) AS situacao_grupo
                FROM vfact_grupo_pesquisa_membro_resolved{w}
                GROUP BY id_grupo_pesquisa
                ORDER BY nome_grupo ASC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "grupos",
                "label": "Grupos de Pesquisa",
                "route": "/inicio/grupos",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_grupo_pesquisa"]),
                        "titulo": r["nome_grupo"],
                        "subtitulo": _clean_text(r.get("grande_area")) or _clean_text(r.get("situacao_grupo")) or "",
                        "meta": _clean_text(r.get("sigla_grupo")) or "",
                        "route": f"/inicio/grupos/{r['id_grupo_pesquisa']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

        # 4. Projetos de Pesquisa
        w, p = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", None),
            _search_clause(["titulo_projeto", "coordenador_nome", "grande_area", "palavras_chave", "parceiros_demandantes", "grupos_pesquisa"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_projeto_pesquisa_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT id_projeto, titulo_projeto, coordenador_nome, ano_inicio, natureza_projeto
                FROM vfact_projeto_pesquisa_resolved{w}
                ORDER BY COALESCE(ano_inicio, 0) DESC, titulo_projeto ASC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "projetos",
                "label": "Projetos de Pesquisa",
                "route": "/inicio/projetos",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_projeto"]),
                        "titulo": r["titulo_projeto"],
                        "subtitulo": _clean_text(r.get("coordenador_nome")) or "",
                        "meta": " · ".join(x for x in [str(r["ano_inicio"]) if r.get("ano_inicio") else "", _clean_text(r.get("natureza_projeto")) or ""] if x),
                        "route": f"/inicio/projetos/{r['id_projeto']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

        # 5. Bolsas e Orientações
        w, p = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
            _search_clause(["titulo_plano_trabalho", "titulo_projeto", "nome_orientador", "nome_orientado", "programa_fomento", "titulo_edital"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_orientacao_bolsa_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT id_orientacao, titulo_plano_trabalho, titulo_projeto, nome_orientado, programa_fomento, ano
                FROM vfact_orientacao_bolsa_resolved{w}
                ORDER BY COALESCE(ano, 0) DESC, id_orientacao DESC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "bolsas",
                "label": "Bolsas e Orientações",
                "route": "/inicio/bolsas",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_orientacao"]),
                        "titulo": _clean_text(r.get("titulo_plano_trabalho")) or _clean_text(r.get("titulo_projeto")) or f"Orientação #{r['id_orientacao']}",
                        "subtitulo": _clean_text(r.get("nome_orientado")) or "",
                        "meta": " · ".join(x for x in [_clean_text(r.get("programa_fomento")) or "", str(r["ano"]) if r.get("ano") else ""] if x),
                        "route": f"/inicio/bolsas/{r['id_orientacao']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

        # 6. Produção Científica (deduplicada por id_producao)
        w, p = _where([
            _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
            _search_clause(["titulo_producao", "nome_autor", "veiculo_publicacao", "doi", "subtipo_producao"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(DISTINCT id_producao) AS c FROM vfact_producao_cientifica_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT
                    id_producao,
                    MAX(titulo_producao) AS titulo_producao,
                    MAX(ano) AS ano,
                    MAX(tipo_macro_producao) AS tipo_macro,
                    MAX(veiculo_publicacao) AS veiculo
                FROM vfact_producao_cientifica_resolved{w}
                GROUP BY id_producao
                ORDER BY COALESCE(MAX(ano), 0) DESC, titulo_producao ASC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "producoes",
                "label": "Produção Científica",
                "route": "/inicio/producoes",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_producao"]),
                        "titulo": r["titulo_producao"],
                        "subtitulo": _clean_text(r.get("veiculo")) or _clean_text(r.get("tipo_macro")) or "",
                        "meta": str(r["ano"]) if r.get("ano") else "",
                        "route": f"/inicio/producoes/{r['id_producao']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

        # 7. Áreas de Conhecimento
        q_norm = strip_accents(q)
        areas_all = _collect_areas_summary(conn)
        areas_match = [
            a for a in areas_all
            if q_norm in strip_accents(a["nome"]) or any(q_norm in strip_accents(s) for s in a["subareas"])
        ]
        if areas_match:
            grupos_out.append({
                "key": "areas",
                "label": "Áreas de Conhecimento",
                "route": "/inicio/areas",
                "total": len(areas_match),
                "items": [
                    {
                        "id": a["slug"],
                        "titulo": a["nome"],
                        "subtitulo": f"{a['projetos']} projetos · {a['grupos']} grupos · {a['bolsas']} bolsas",
                        "meta": f"{a['total']} registros",
                        "route": f"/inicio/areas/{a['slug']}",
                    }
                    for a in areas_match[:limit]
                ],
            })
            total_geral += len(areas_match)

        # 8. Extensão e Comunidade
        w, p = _where([
            _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
            _ano_clause("ano_cadastro", None),
            _search_clause(["titulo_acao", "coordenador_nome", "tipo_acao", "natureza", "grande_area", "orgao_fomento", "processo"], q),
        ])
        total_cat = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_extensao_acao_resolved{w}", p).get("c") or 0)
        if total_cat > 0:
            rows = _fetchall(
                conn,
                f"""
                SELECT id_acao, titulo_acao, coordenador_nome, ano_cadastro, tipo_acao
                FROM vfact_extensao_acao_resolved{w}
                ORDER BY COALESCE(ano_cadastro, 0) DESC, titulo_acao ASC
                LIMIT ?
                """,
                [*p, limit],
            )
            grupos_out.append({
                "key": "extensao",
                "label": "Extensão e Comunidade",
                "route": "/inicio/extensao/acoes",
                "total": total_cat,
                "items": [
                    {
                        "id": str(r["id_acao"]),
                        "titulo": r["titulo_acao"],
                        "subtitulo": _clean_text(r.get("coordenador_nome")) or "",
                        "meta": " · ".join(x for x in [str(r["ano_cadastro"]) if r.get("ano_cadastro") else "", _clean_text(r.get("tipo_acao")) or ""] if x),
                        "route": f"/inicio/extensao/acoes/{r['id_acao']}",
                    }
                    for r in rows
                ],
            })
            total_geral += total_cat

    return {
        "query": q,
        "total": total_geral,
        "grupos": grupos_out,
    }


# ── 3. Catálogos Paginados e Filtráveis ──────────────────────────────────────

def _catalogo_pesquisadores(conn, q: str, page: int, page_size: int, grande_area: str, f1: str, f2: str) -> dict[str, Any]:
    # f1 = titulacao, f2 = bolsista_pq ("sim" | "nao")
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO),
        _search_clause(["nome_pesquisador", "titulacao", "grandes_areas", "areas_atuacao", "linhas_pesquisa"], q),
        _eq_or_like("grandes_areas", grande_area, exact_like=False),
        _eq_or_like("titulacao", f1, exact_like=True),
    ]
    if f2.lower() == "sim":
        parts.append(("COALESCE(flag_bolsista_produtividade, 0) = 1", []))
    elif f2.lower() == "nao":
        parts.append(("COALESCE(flag_bolsista_produtividade, 0) = 0", []))

    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_pesquisador_curriculo_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_pessoa_pesquisador,
            nome_pesquisador,
            id_lattes,
            titulacao,
            flag_bolsista_produtividade,
            categoria_bolsa_produtividade,
            grandes_areas,
            linhas_pesquisa
        FROM vfact_pesquisador_curriculo_resolved{w}
        ORDER BY COALESCE(flag_bolsista_produtividade, 0) DESC, nome_pesquisador ASC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    ids = [int(r["id_pessoa_pesquisador"]) for r in rows if r.get("id_pessoa_pesquisador") is not None]
    proj_counts: dict[int, int] = {}
    ori_counts: dict[int, int] = {}
    prod_counts: dict[int, int] = {}
    grp_counts: dict[int, int] = {}
    if ids:
        ph = ",".join("?" * len(ids))
        wp, pp = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", None),
            (f"id_pessoa_coordenador IN ({ph})", ids),
        ])
        for r in conn.execute(f"SELECT id_pessoa_coordenador, COUNT(*) FROM vfact_projeto_pesquisa_resolved{wp} GROUP BY id_pessoa_coordenador", pp):
            proj_counts[int(r[0])] = int(r[1])

        wo, po = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
            (f"id_pessoa_orientador IN ({ph})", ids),
        ])
        for r in conn.execute(f"SELECT id_pessoa_orientador, COUNT(*) FROM vfact_orientacao_bolsa_resolved{wo} GROUP BY id_pessoa_orientador", po):
            ori_counts[int(r[0])] = int(r[1])

        wpr, ppr = _where([
            _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
            _ano_clause("ano", None),
            (f"id_pessoa_autor IN ({ph})", ids),
        ])
        for r in conn.execute(f"SELECT id_pessoa_autor, COUNT(DISTINCT id_producao) FROM vfact_producao_cientifica_resolved{wpr} GROUP BY id_pessoa_autor", ppr):
            prod_counts[int(r[0])] = int(r[1])

        wg, pg = _where([
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
            (f"id_pessoa_membro IN ({ph})", ids),
        ])
        for r in conn.execute(f"SELECT id_pessoa_membro, COUNT(DISTINCT id_grupo_pesquisa) FROM vfact_grupo_pesquisa_membro_resolved{wg} GROUP BY id_pessoa_membro", pg):
            grp_counts[int(r[0])] = int(r[1])

    w_base, p_base = _where([_campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO)])
    titulacoes = _distinct_clean(conn, f"SELECT DISTINCT titulacao FROM vfact_pesquisador_curriculo_resolved{w_base}", p_base)
    areas_set: set[str] = set()
    for r in conn.execute(f"SELECT grandes_areas FROM vfact_pesquisador_curriculo_resolved{w_base}", p_base):
        for ga in _split_semicolon(r[0]):
            areas_set.add(ga)

    items = []
    for r in rows:
        pid = int(r["id_pessoa_pesquisador"])
        items.append({
            "id": str(pid),
            "nome": r["nome_pesquisador"],
            "titulacao": _clean_text(r.get("titulacao")),
            "bolsista_pq": bool(r.get("flag_bolsista_produtividade")),
            "categoria_pq": _clean_text(r.get("categoria_bolsa_produtividade")),
            "lattes_url": _safe_lattes_url(r.get("id_lattes")),
            "grandes_areas": _split_semicolon(r.get("grandes_areas")),
            "qtd_projetos": proj_counts.get(pid, 0),
            "qtd_orientacoes": ori_counts.get(pid, 0),
            "qtd_producoes": prod_counts.get(pid, 0),
            "qtd_grupos": grp_counts.get(pid, 0),
        })

    return {
        "tipo": "pesquisadores",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "titulacoes": titulacoes,
            "grandes_areas": sorted(areas_set, key=lambda s: s.lower()),
        },
        "items": items,
    }


def _catalogo_estudantes(conn, q: str, page: int, page_size: int, ano: int | None, f1: str, f2: str, f3: str) -> dict[str, Any]:
    # f1 = nivel_treinamento_aluno, f2 = curso_orientado, f3 = programa_fomento
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", ano),
        ("id_pessoa_orientado IS NOT NULL", []),
        _search_clause(["nome_orientado", "curso_orientado", "nome_orientador", "programa_fomento"], q),
        _eq_or_like("nivel_treinamento_aluno", f1, exact_like=True),
        _eq_or_like("curso_orientado", f2, exact_like=True),
        _eq_or_like("programa_fomento", f3, exact_like=True),
    ]
    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(DISTINCT id_pessoa_orientado) AS c FROM vfact_orientacao_bolsa_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_pessoa_orientado,
            MAX(nome_orientado) AS nome_orientado,
            GROUP_CONCAT(DISTINCT curso_orientado) AS cursos,
            GROUP_CONCAT(DISTINCT nivel_treinamento_aluno) AS niveis,
            GROUP_CONCAT(DISTINCT programa_fomento) AS programas,
            COUNT(*) AS qtd_orientacoes,
            COUNT(DISTINCT id_projeto) AS qtd_projetos,
            MIN(ano) AS ano_inicio,
            MAX(ano) AS ano_fim
        FROM vfact_orientacao_bolsa_resolved{w}
        GROUP BY id_pessoa_orientado
        ORDER BY qtd_orientacoes DESC, nome_orientado ASC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    w_base, p_base = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_pessoa_orientado IS NOT NULL", []),
    ])
    niveis = _distinct_clean(conn, f"SELECT DISTINCT nivel_treinamento_aluno FROM vfact_orientacao_bolsa_resolved{w_base}", p_base)
    cursos = _distinct_clean(conn, f"SELECT DISTINCT curso_orientado FROM vfact_orientacao_bolsa_resolved{w_base}", p_base)
    programas = _distinct_clean(conn, f"SELECT DISTINCT programa_fomento FROM vfact_orientacao_bolsa_resolved{w_base}", p_base)
    anos = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano FROM vfact_orientacao_bolsa_resolved{w_base} AND ano IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    def _clean_csv(raw: Any) -> list[str]:
        if not raw:
            return []
        return [x.strip() for x in str(raw).split(",") if x.strip() and x.strip() not in _SENTINEL_MISSING]

    return {
        "tipo": "estudantes",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "niveis": niveis,
            "cursos": cursos,
            "programas": programas,
            "anos": anos,
        },
        "items": [
            {
                "id": str(r["id_pessoa_orientado"]),
                "nome": r["nome_orientado"],
                "cursos": _clean_csv(r.get("cursos")),
                "niveis": _clean_csv(r.get("niveis")),
                "programas": _clean_csv(r.get("programas")),
                "qtd_orientacoes": int(r["qtd_orientacoes"] or 0),
                "qtd_projetos": int(r["qtd_projetos"] or 0),
                "ano_inicio": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None,
                "ano_fim": int(r["ano_fim"]) if r.get("ano_fim") is not None else None,
            }
            for r in rows
        ],
    }


def _catalogo_grupos(conn, q: str, page: int, page_size: int, grande_area: str, f1: str) -> dict[str, Any]:
    # f1 = situacao_grupo
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
        _search_clause(["nome_grupo", "sigla_grupo", "grande_area", "linhas_pesquisa", "nome_membro", "instituicoes_parceiras"], q),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("situacao_grupo", f1, exact_like=True),
    ]
    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(DISTINCT id_grupo_pesquisa) AS c FROM vfact_grupo_pesquisa_membro_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_grupo_pesquisa,
            MAX(nome_grupo) AS nome_grupo,
            MAX(sigla_grupo) AS sigla_grupo,
            MAX(situacao_grupo) AS situacao_grupo,
            MAX(ano_formacao) AS ano_formacao,
            MAX(grande_area) AS grande_area,
            MAX(url_cnpq) AS url_cnpq,
            COUNT(DISTINCT CASE WHEN COALESCE(flag_ativo, 0) = 1 THEN id_pessoa_membro END) AS qtd_ativos,
            COUNT(DISTINCT id_pessoa_membro) AS qtd_membros,
            REPLACE(GROUP_CONCAT(DISTINCT CASE WHEN COALESCE(flag_lider, 0) = 1 THEN nome_membro END), ',', ', ') AS lideres
        FROM vfact_grupo_pesquisa_membro_resolved{w}
        GROUP BY id_grupo_pesquisa
        ORDER BY nome_grupo ASC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    w_base, p_base = _where([_campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO)])
    situacoes = _distinct_clean(conn, f"SELECT DISTINCT situacao_grupo FROM vfact_grupo_pesquisa_membro_resolved{w_base}", p_base)
    grandes_areas = _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_grupo_pesquisa_membro_resolved{w_base}", p_base)

    return {
        "tipo": "grupos",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "situacoes": situacoes,
            "grandes_areas": grandes_areas,
        },
        "items": [
            {
                "id": str(r["id_grupo_pesquisa"]),
                "nome": r["nome_grupo"],
                "sigla": _clean_text(r.get("sigla_grupo")),
                "situacao": _clean_text(r.get("situacao_grupo")),
                "ano_formacao": int(r["ano_formacao"]) if r.get("ano_formacao") is not None else None,
                "grande_area": _clean_text(r.get("grande_area")),
                "url_cnpq": _safe_http_url(r.get("url_cnpq")),
                "qtd_ativos": int(r["qtd_ativos"] or 0),
                "qtd_membros": int(r["qtd_membros"] or 0),
                "lideres": _clean_text(r.get("lideres")),
            }
            for r in rows
        ],
    }


def _catalogo_projetos(conn, q: str, page: int, page_size: int, ano: int | None, grande_area: str, f1: str, f2: str) -> dict[str, Any]:
    # f1 = natureza_projeto, f2 = parecer_diretoria
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", ano),
        _search_clause(["titulo_projeto", "coordenador_nome", "palavras_chave", "parceiros_demandantes", "grupos_pesquisa"], q),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("natureza_projeto", f1, exact_like=True),
        _eq_or_like("parecer_diretoria", f2, exact_like=True),
    ]
    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_projeto_pesquisa_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_projeto,
            titulo_projeto,
            natureza_projeto,
            parecer_diretoria,
            flag_aprovado,
            ano_inicio,
            ano_fim,
            grande_area,
            id_pessoa_coordenador,
            coordenador_nome,
            qtd_planos_trabalho
        FROM vfact_projeto_pesquisa_resolved{w}
        ORDER BY COALESCE(ano_inicio, 0) DESC, titulo_projeto ASC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    w_base, p_base = _where([
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", None),
    ])
    naturezas = _distinct_clean(conn, f"SELECT DISTINCT natureza_projeto FROM vfact_projeto_pesquisa_resolved{w_base}", p_base)
    pareceres = _distinct_clean(conn, f"SELECT DISTINCT parecer_diretoria FROM vfact_projeto_pesquisa_resolved{w_base}", p_base)
    grandes_areas = _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_projeto_pesquisa_resolved{w_base}", p_base)
    anos = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano_inicio FROM vfact_projeto_pesquisa_resolved{w_base} AND ano_inicio IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "projetos",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "naturezas": naturezas,
            "pareceres": pareceres,
            "grandes_areas": grandes_areas,
            "anos": anos,
        },
        "items": [
            {
                "id": str(r["id_projeto"]),
                "titulo": r["titulo_projeto"],
                "natureza": _clean_text(r.get("natureza_projeto")),
                "parecer": _clean_text(r.get("parecer_diretoria")),
                "aprovado": bool(r.get("flag_aprovado")),
                "ano_inicio": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None,
                "ano_fim": int(r["ano_fim"]) if r.get("ano_fim") is not None else None,
                "grande_area": _clean_text(r.get("grande_area")),
                "coordenador_id": str(r["id_pessoa_coordenador"]) if r.get("id_pessoa_coordenador") is not None else None,
                "coordenador_nome": _clean_text(r.get("coordenador_nome")),
                "qtd_planos_trabalho": int(r["qtd_planos_trabalho"] or 0),
            }
            for r in rows
        ],
    }


def _catalogo_bolsas(conn, q: str, page: int, page_size: int, ano: int | None, grande_area: str, f1: str, f2: str, f3: str) -> dict[str, Any]:
    # f1 = programa_fomento, f2 = modalidade, f3 = agencia_financiadora
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", ano),
        _search_clause(["titulo_plano_trabalho", "titulo_projeto", "nome_orientador", "nome_orientado", "titulo_edital", "programa_fomento"], q),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("programa_fomento", f1, exact_like=True),
        _eq_or_like("modalidade", f2, exact_like=True),
        _eq_or_like("agencia_financiadora", f3, exact_like=True),
    ]
    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_orientacao_bolsa_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_orientacao,
            ano,
            programa_fomento,
            modalidade,
            agencia_financiadora,
            titulo_plano_trabalho,
            titulo_projeto,
            nome_orientador,
            nome_orientado,
            investimento_total_estimado,
            flag_cancelado
        FROM vfact_orientacao_bolsa_resolved{w}
        ORDER BY COALESCE(ano, 0) DESC, id_orientacao DESC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    w_base, p_base = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
    ])
    programas = _distinct_clean(conn, f"SELECT DISTINCT programa_fomento FROM vfact_orientacao_bolsa_resolved{w_base}", p_base)
    modalidades = _distinct_clean(conn, f"SELECT DISTINCT modalidade FROM vfact_orientacao_bolsa_resolved{w_base}", p_base)
    agencias = _distinct_clean(conn, f"SELECT DISTINCT agencia_financiadora FROM vfact_orientacao_bolsa_resolved{w_base}", p_base)
    anos = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano FROM vfact_orientacao_bolsa_resolved{w_base} AND ano IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "bolsas",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "programas": programas,
            "modalidades": modalidades,
            "agencias": agencias,
            "anos": anos,
        },
        "items": [
            {
                "id": str(r["id_orientacao"]),
                "ano": int(r["ano"]) if r.get("ano") is not None else None,
                "programa": _clean_text(r.get("programa_fomento")),
                "modalidade": _clean_text(r.get("modalidade")),
                "agencia": _clean_text(r.get("agencia_financiadora")),
                "titulo_plano": _clean_text(r.get("titulo_plano_trabalho")) or _clean_text(r.get("titulo_projeto")) or f"Orientação #{r['id_orientacao']}",
                "orientador": _clean_text(r.get("nome_orientador")),
                "estudante": _clean_text(r.get("nome_orientado")),
                "investimento_estimado": float(r["investimento_total_estimado"]) if r.get("investimento_total_estimado") is not None else None,
                "cancelado": bool(r.get("flag_cancelado")),
            }
            for r in rows
        ],
    }


def _catalogo_producoes(conn, q: str, page: int, page_size: int, ano: int | None, f1: str, f2: str) -> dict[str, Any]:
    # f1 = tipo_macro_producao, f2 = subtipo_producao
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
        _ano_clause("ano", ano),
        _search_clause(["titulo_producao", "nome_autor", "veiculo_publicacao", "doi", "issn_isbn"], q),
        _eq_or_like("tipo_macro_producao", f1, exact_like=True),
        _eq_or_like("subtipo_producao", f2, exact_like=True),
    ]
    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(DISTINCT id_producao) AS c FROM vfact_producao_cientifica_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_producao,
            MAX(titulo_producao) AS titulo_producao,
            MAX(ano) AS ano,
            MAX(tipo_macro_producao) AS tipo_macro,
            MAX(subtipo_producao) AS subtipo,
            MAX(veiculo_publicacao) AS veiculo,
            MAX(doi) AS doi,
            REPLACE(GROUP_CONCAT(DISTINCT nome_autor), ',', ', ') AS autores
        FROM vfact_producao_cientifica_resolved{w}
        GROUP BY id_producao
        ORDER BY COALESCE(MAX(ano), 0) DESC, titulo_producao ASC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    w_base, p_base = _where([
        _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
    ])
    tipos = _distinct_clean(conn, f"SELECT DISTINCT tipo_macro_producao FROM vfact_producao_cientifica_resolved{w_base}", p_base)
    subtipos = _distinct_clean(conn, f"SELECT DISTINCT subtipo_producao FROM vfact_producao_cientifica_resolved{w_base}", p_base)
    anos = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano FROM vfact_producao_cientifica_resolved{w_base} AND ano IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "producoes",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "tipos": tipos,
            "subtipos": subtipos,
            "anos": anos,
        },
        "items": [
            {
                "id": str(r["id_producao"]),
                "titulo": r["titulo_producao"],
                "ano": int(r["ano"]) if r.get("ano") is not None else None,
                "tipo_macro": _clean_text(r.get("tipo_macro")),
                "subtipo": _clean_text(r.get("subtipo")),
                "veiculo": _clean_text(r.get("veiculo")),
                "doi_url": _safe_doi_url(r.get("doi")),
                "autores": _clean_text(r.get("autores")),
            }
            for r in rows
        ],
    }


def _catalogo_areas(conn, q: str) -> dict[str, Any]:
    all_areas = _collect_areas_summary(conn)
    if q:
        q_norm = strip_accents(q)
        all_areas = [
            a for a in all_areas
            if q_norm in strip_accents(a["nome"]) or any(q_norm in strip_accents(s) for s in a["subareas"])
        ]
    return {
        "tipo": "areas",
        **_paginate_meta(len(all_areas), 1, max(1, len(all_areas))),
        "filtros_disponiveis": {},
        "items": all_areas,
    }


def _catalogo_extensao(conn, q: str, page: int, page_size: int, ano: int | None, grande_area: str, f1: str, f2: str) -> dict[str, Any]:
    # f1 = tipo_acao, f2 = natureza
    parts: list[tuple[str | None, list[Any]]] = [
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", ano),
        _search_clause(["titulo_acao", "coordenador_nome", "processo", "orgao_fomento", "tipo_acao"], q),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("tipo_acao", f1, exact_like=True),
        _eq_or_like("natureza", f2, exact_like=True),
    ]
    w, p = _where(parts)
    total = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_extensao_acao_resolved{w}", p).get("c") or 0)
    offset = (page - 1) * page_size
    rows = _fetchall(
        conn,
        f"""
        SELECT
            id_acao,
            titulo_acao,
            ano_cadastro,
            tipo_acao,
            natureza,
            grande_area,
            coordenador_nome,
            orgao_fomento,
            flag_relatorio_aprovado,
            qtd_equipe_execucao
        FROM vfact_extensao_acao_resolved{w}
        ORDER BY COALESCE(ano_cadastro, 0) DESC, titulo_acao ASC
        LIMIT ? OFFSET ?
        """,
        [*p, page_size, offset],
    )

    acao_ids = [int(r["id_acao"]) for r in rows if r.get("id_acao") is not None]
    pub_counts: dict[int, int] = {}
    if acao_ids:
        ph = ",".join("?" * len(acao_ids))
        wp, pp = _where([
            _campus_clause("vfact_extensao_participacao_resolved", CAMPUS_INICIO),
            (f"id_acao IN ({ph})", acao_ids),
        ])
        for r in conn.execute(
            f"SELECT id_acao, COUNT(DISTINCT id_pessoa_participante) FROM vfact_extensao_participacao_resolved{wp} GROUP BY id_acao",
            pp,
        ):
            pub_counts[int(r[0])] = int(r[1] or 0)

    w_base, p_base = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
    ])
    tipos = _distinct_clean(conn, f"SELECT DISTINCT tipo_acao FROM vfact_extensao_acao_resolved{w_base}", p_base)
    naturezas = _distinct_clean(conn, f"SELECT DISTINCT natureza FROM vfact_extensao_acao_resolved{w_base}", p_base)
    grandes_areas = _distinct_clean(conn, f"SELECT DISTINCT grande_area FROM vfact_extensao_acao_resolved{w_base}", p_base)
    anos = sorted(
        {int(r[0]) for r in conn.execute(f"SELECT DISTINCT ano_cadastro FROM vfact_extensao_acao_resolved{w_base} AND ano_cadastro IS NOT NULL", p_base) if r[0] is not None},
        reverse=True,
    )

    return {
        "tipo": "extensao",
        **_paginate_meta(total, page, page_size),
        "filtros_disponiveis": {
            "tipos": tipos,
            "naturezas": naturezas,
            "grandes_areas": grandes_areas,
            "anos": anos,
        },
        "items": [
            {
                "id": str(r["id_acao"]),
                "titulo": r["titulo_acao"],
                "ano_cadastro": int(r["ano_cadastro"]) if r.get("ano_cadastro") is not None else None,
                "tipo_acao": _clean_text(r.get("tipo_acao")),
                "natureza": _clean_text(r.get("natureza")),
                "grande_area": _clean_text(r.get("grande_area")),
                "coordenador_nome": _clean_text(r.get("coordenador_nome")),
                "orgao_fomento": _clean_text(r.get("orgao_fomento")),
                "relatorio_aprovado": bool(r.get("flag_relatorio_aprovado")),
                "qtd_equipe": int(r["qtd_equipe_execucao"] or 0),
                "publico_atendido": pub_counts.get(int(r["id_acao"]), 0),
            }
            for r in rows
        ],
    }


def _chart_obj(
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


def _graficos_catalogo(
    conn,
    tipo: str,
    ano: int | None,
    grande_area: str,
    f1: str,
    f2: str,
    f3: str,
) -> list[dict[str, Any]]:
    """Retorna 2 gráficos no padrão InicioChartCard reagindo apenas aos filtros estruturados da aba."""
    if tipo == "pesquisadores":
        parts: list[tuple[str | None, list[Any]]] = [
            _campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO),
            _eq_or_like("grandes_areas", grande_area, exact_like=False),
            _eq_or_like("titulacao", f1, exact_like=True),
        ]
        if f2.lower() == "sim":
            parts.append(("COALESCE(flag_bolsista_produtividade, 0) = 1", []))
        elif f2.lower() == "nao":
            parts.append(("COALESCE(flag_bolsista_produtividade, 0) = 0", []))
        w, p = _where(parts)
        tit_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(titulacao), ''), 'Não informado') AS label, COUNT(*) AS qtd
            FROM vfact_pesquisador_curriculo_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        area_counts: dict[str, int] = defaultdict(int)
        for r in conn.execute(f"SELECT grandes_areas FROM vfact_pesquisador_curriculo_resolved{w}", p):
            for ga in _split_semicolon(r[0]):
                area_counts[ga] += 1
        top_areas = sorted(area_counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:8]
        return [
            _chart_obj(
                "pesquisadores-titulacao",
                "Pesquisadores por titulação",
                "Currículos Lattes no Campus Serra",
                "horizontal_bar",
                [r["label"] for r in tit_rows],
                [{"name": "Pesquisadores", "data": [int(r["qtd"]) for r in tit_rows]}],
            ),
            _chart_obj(
                "pesquisadores-area",
                "Pesquisadores por grande área",
                "Um pesquisador pode atuar em mais de uma grande área",
                "horizontal_bar",
                [a[0] for a in top_areas],
                [{"name": "Pesquisadores", "data": [int(a[1]) for a in top_areas]}],
            ),
        ]

    if tipo == "estudantes":
        parts = [
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", ano),
            ("id_pessoa_orientado IS NOT NULL", []),
            _eq_or_like("nivel_treinamento_aluno", f1, exact_like=True),
            _eq_or_like("curso_orientado", f2, exact_like=True),
            _eq_or_like("programa_fomento", f3, exact_like=True),
        ]
        w, p = _where(parts)
        niv_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(nivel_treinamento_aluno), ''), 'Não informado') AS label,
                   COUNT(DISTINCT id_pessoa_orientado) AS qtd
            FROM vfact_orientacao_bolsa_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        cur_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(curso_orientado), ''), 'Não informado') AS label,
                   COUNT(DISTINCT id_pessoa_orientado) AS qtd
            FROM vfact_orientacao_bolsa_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        return [
            _chart_obj(
                "estudantes-nivel",
                "Estudantes por nível de treinamento",
                "Pessoas distintas no recorte selecionado",
                "horizontal_bar",
                [r["label"] for r in niv_rows],
                [{"name": "Estudantes", "data": [int(r["qtd"]) for r in niv_rows]}],
            ),
            _chart_obj(
                "estudantes-curso",
                "Principais cursos",
                "Top 8 cursos por estudantes distintos",
                "horizontal_bar",
                [r["label"] for r in cur_rows],
                [{"name": "Estudantes", "data": [int(r["qtd"]) for r in cur_rows]}],
            ),
        ]

    if tipo == "grupos":
        parts = [
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
            _eq_or_like("grande_area", grande_area, exact_like=True),
            _eq_or_like("situacao_grupo", f1, exact_like=True),
        ]
        w, p = _where(parts)
        area_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(grande_area), ''), 'Não informado') AS label,
                   COUNT(DISTINCT id_grupo_pesquisa) AS qtd
            FROM vfact_grupo_pesquisa_membro_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        ano_rows = _fetchall(
            conn,
            f"""
            SELECT ano_formacao AS ano, COUNT(DISTINCT id_grupo_pesquisa) AS qtd
            FROM vfact_grupo_pesquisa_membro_resolved{w}
            {"AND" if w else "WHERE"} ano_formacao IS NOT NULL AND ano_formacao <= ?
            GROUP BY ano_formacao
            ORDER BY ano_formacao ASC
            """,
            [*p, MAX_ANO_INICIO],
        )
        return [
            _chart_obj(
                "grupos-area",
                "Grupos por grande área",
                "Grupos de pesquisa do Campus Serra",
                "horizontal_bar",
                [r["label"] for r in area_rows],
                [{"name": "Grupos", "data": [int(r["qtd"]) for r in area_rows]}],
            ),
            _chart_obj(
                "grupos-ano",
                "Grupos por ano de formação",
                "Criação histórica dos grupos no CNPq",
                "bar",
                [str(int(r["ano"])) for r in ano_rows],
                [{"name": "Grupos", "data": [int(r["qtd"]) for r in ano_rows]}],
            ),
        ]

    if tipo == "projetos":
        base_parts = [
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            _eq_or_like("grande_area", grande_area, exact_like=True),
            _eq_or_like("natureza_projeto", f1, exact_like=True),
            _eq_or_like("parecer_diretoria", f2, exact_like=True),
        ]
        w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano_inicio", ano)])
        ano_rows = _fetchall(
            conn,
            f"SELECT ano_inicio AS ano, COUNT(*) AS qtd FROM vfact_projeto_pesquisa_resolved{w_ano} GROUP BY ano_inicio ORDER BY ano_inicio ASC",
            p_ano,
        )
        w, p = _where(base_parts)
        area_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(grande_area), ''), 'Não informado') AS label, COUNT(*) AS qtd
            FROM vfact_projeto_pesquisa_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        sub_ano = f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}"
        return [
            _chart_obj(
                "projetos-ano",
                "Projetos por ano de início",
                sub_ano,
                "bar",
                [str(int(r["ano"])) for r in ano_rows],
                [{"name": "Projetos", "data": [int(r["qtd"]) for r in ano_rows]}],
            ),
            _chart_obj(
                "projetos-area",
                "Projetos por grande área",
                "Distribuição de projetos públicos no campus",
                "horizontal_bar",
                [r["label"] for r in area_rows],
                [{"name": "Projetos", "data": [int(r["qtd"]) for r in area_rows]}],
            ),
        ]

    if tipo == "bolsas":
        base_parts = [
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", ano),
            _eq_or_like("grande_area", grande_area, exact_like=True),
            _eq_or_like("programa_fomento", f1, exact_like=True),
            _eq_or_like("modalidade", f2, exact_like=True),
            _eq_or_like("agencia_financiadora", f3, exact_like=True),
        ]
        w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano", ano)])
        ano_rows = _fetchall(
            conn,
            f"SELECT ano, COUNT(*) AS qtd FROM vfact_orientacao_bolsa_resolved{w_ano} GROUP BY ano ORDER BY ano ASC",
            p_ano,
        )
        w, p = _where(base_parts)
        prog_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(programa_fomento), ''), 'Não informado') AS label, COUNT(*) AS qtd
            FROM vfact_orientacao_bolsa_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        sub_ano = f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}"
        return [
            _chart_obj(
                "bolsas-ano",
                "Orientações por ano",
                sub_ano,
                "line",
                [str(int(r["ano"])) for r in ano_rows],
                [{"name": "Orientações", "data": [int(r["qtd"]) for r in ano_rows]}],
            ),
            _chart_obj(
                "bolsas-programa",
                "Orientações por programa de fomento",
                "Top 8 programas no recorte selecionado",
                "horizontal_bar",
                [r["label"] for r in prog_rows],
                [{"name": "Orientações", "data": [int(r["qtd"]) for r in prog_rows]}],
            ),
        ]

    if tipo == "producoes":
        base_parts = [
            _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
            _ano_clause("ano", ano),
            _eq_or_like("tipo_macro_producao", f1, exact_like=True),
            _eq_or_like("subtipo_producao", f2, exact_like=True),
        ]
        w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano", ano)])
        ano_rows = _fetchall(
            conn,
            f"SELECT ano, COUNT(DISTINCT id_producao) AS qtd FROM vfact_producao_cientifica_resolved{w_ano} GROUP BY ano ORDER BY ano ASC",
            p_ano,
        )
        w, p = _where(base_parts)
        tipo_rows = _fetchall(
            conn,
            f"""
            SELECT COALESCE(NULLIF(TRIM(tipo_macro_producao), ''), 'Não informado') AS label,
                   COUNT(DISTINCT id_producao) AS qtd
            FROM vfact_producao_cientifica_resolved{w}
            GROUP BY label
            ORDER BY qtd DESC, label ASC
            LIMIT 8
            """,
            p,
        )
        sub_ano = f"Obras únicas de {MIN_ANO_SERIE_HISTORICA} a {MAX_ANO_INICIO}" if ano is None else f"Obras únicas no ano {ano}"
        return [
            _chart_obj(
                "producoes-ano",
                "Obras únicas por ano",
                sub_ano,
                "bar",
                [str(int(r["ano"])) for r in ano_rows],
                [{"name": "Obras únicas", "data": [int(r["qtd"]) for r in ano_rows]}],
            ),
            _chart_obj(
                "producoes-tipo",
                "Obras únicas por tipo",
                "Deduplicadas por obra no Campus Serra",
                "horizontal_bar",
                [r["label"] for r in tipo_rows],
                [{"name": "Obras únicas", "data": [int(r["qtd"]) for r in tipo_rows]}],
            ),
        ]

    if tipo == "areas":
        areas = _collect_areas_summary(conn)[:9]
        return [
            _chart_obj(
                "areas-frentes",
                "Comparativo por grande área (Pesquisa)",
                "Projetos, orientações/bolsas e grupos por grande área no Campus Serra",
                "horizontal_bar",
                [a["nome"] for a in areas],
                [
                    {"name": "Projetos", "data": [int(a["projetos"]) for a in areas]},
                    {"name": "Bolsas", "data": [int(a["bolsas"]) for a in areas]},
                    {"name": "Grupos", "data": [int(a["grupos"]) for a in areas]},
                ],
            ),
        ]

    # extensao
    base_parts = [
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", ano),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("tipo_acao", f1, exact_like=True),
        _eq_or_like("natureza", f2, exact_like=True),
    ]
    w_ano, p_ano = _where([*base_parts, _evolucao_ano_clause("ano_cadastro", ano)])
    ano_rows = _fetchall(
        conn,
        f"SELECT ano_cadastro AS ano, COUNT(*) AS qtd FROM vfact_extensao_acao_resolved{w_ano} GROUP BY ano_cadastro ORDER BY ano_cadastro ASC",
        p_ano,
    )
    w, p = _where(base_parts)
    tipo_rows = _fetchall(
        conn,
        f"""
        SELECT COALESCE(NULLIF(TRIM(tipo_acao), ''), 'Não informado') AS label, COUNT(*) AS qtd
        FROM vfact_extensao_acao_resolved{w}
        GROUP BY label
        ORDER BY qtd DESC, label ASC
        LIMIT 8
        """,
        p,
    )
    sub_ano = f"Série a partir de {MIN_ANO_SERIE_HISTORICA} até {MAX_ANO_INICIO}" if ano is None else f"Recorte do ano {ano}"
    return [
        _chart_obj(
            "extensao-ano",
            "Ações cadastradas por ano",
            sub_ano,
            "bar",
            [str(int(r["ano"])) for r in ano_rows],
            [{"name": "Ações", "data": [int(r["qtd"]) for r in ano_rows]}],
        ),
        _chart_obj(
            "extensao-tipo",
            "Ações por tipo",
            "Distribuição no Campus Serra",
            "horizontal_bar",
            [r["label"] for r in tipo_rows],
            [{"name": "Ações", "data": [int(r["qtd"]) for r in tipo_rows]}],
        ),
    ]


def _kpi_obj(key: str, title: str, value: int | float, subtitle: str, fmt: str = "int") -> dict[str, Any]:
    return {"key": key, "title": title, "value": value, "subtitle": subtitle, "format": fmt}


def _kpis_catalogo(
    conn,
    tipo: str,
    ano: int | None,
    grande_area: str,
    f1: str,
    f2: str,
    f3: str,
) -> list[dict[str, Any]]:
    """Retorna 4 KPIs padronizados para o topo da aba, reagindo aos filtros de seleção."""
    if tipo == "grupos":
        w, p = _where([
            _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
            _eq_or_like("grande_area", grande_area, exact_like=True),
            _eq_or_like("situacao_grupo", f1, exact_like=True),
        ])
        r = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_grupo_pesquisa) AS total,
                COUNT(DISTINCT CASE WHEN UPPER(COALESCE(situacao_grupo, '')) LIKE 'CERTIFICADO%' THEN id_grupo_pesquisa END) AS certificados,
                COUNT(DISTINCT CASE WHEN COALESCE(flag_ativo, 0) = 1 THEN id_pessoa_membro END) AS ativos,
                COUNT(DISTINCT CASE WHEN COALESCE(flag_lider, 0) = 1 THEN id_pessoa_membro END) AS lideres
            FROM vfact_grupo_pesquisa_membro_resolved{w}
            """,
            p,
        )
        return [
            _kpi_obj("cat-grupos-total", "Grupos de pesquisa", int(r.get("total") or 0), "No recorte selecionado"),
            _kpi_obj("cat-grupos-cert", "Certificados", int(r.get("certificados") or 0), "Situação certificada no CNPq"),
            _kpi_obj("cat-grupos-ativos", "Membros ativos", int(r.get("ativos") or 0), "Pessoas distintas ativas"),
            _kpi_obj("cat-grupos-lideres", "Líderes", int(r.get("lideres") or 0), "Pesquisadores na liderança"),
        ]

    if tipo == "pesquisadores":
        parts: list[tuple[str | None, list[Any]]] = [
            _campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO),
            _eq_or_like("grandes_areas", grande_area, exact_like=False),
            _eq_or_like("titulacao", f1, exact_like=True),
        ]
        if f2.lower() == "sim":
            parts.append(("COALESCE(flag_bolsista_produtividade, 0) = 1", []))
        elif f2.lower() == "nao":
            parts.append(("COALESCE(flag_bolsista_produtividade, 0) = 0", []))
        w, p = _where(parts)
        r = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN LOWER(COALESCE(titulacao, '')) LIKE '%doutor%' THEN 1 ELSE 0 END) AS doutores,
                SUM(CASE WHEN COALESCE(flag_bolsista_produtividade, 0) = 1 THEN 1 ELSE 0 END) AS pq
            FROM vfact_pesquisador_curriculo_resolved{w}
            """,
            p,
        )
        areas_set: set[str] = set()
        for row in conn.execute(f"SELECT grandes_areas FROM vfact_pesquisador_curriculo_resolved{w}", p):
            for ga in _split_semicolon(row[0]):
                areas_set.add(ga)
        return [
            _kpi_obj("cat-pesq-total", "Pesquisadores", int(r.get("total") or 0), "Currículos Lattes no campus"),
            _kpi_obj("cat-pesq-doutores", "Doutores", int(r.get("doutores") or 0), "Titulação de doutorado"),
            _kpi_obj("cat-pesq-pq", "Bolsistas PQ", int(r.get("pq") or 0), "Produtividade em pesquisa"),
            _kpi_obj("cat-pesq-areas", "Grandes áreas", len(areas_set), "Áreas de atuação cobertas"),
        ]

    if tipo == "estudantes":
        w, p = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", ano),
            ("id_pessoa_orientado IS NOT NULL", []),
            _eq_or_like("nivel_treinamento_aluno", f1, exact_like=True),
            _eq_or_like("curso_orientado", f2, exact_like=True),
            _eq_or_like("programa_fomento", f3, exact_like=True),
        ])
        r = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_pessoa_orientado) AS estudantes,
                COUNT(*) AS orientacoes,
                COUNT(DISTINCT id_projeto) AS projetos,
                COUNT(DISTINCT NULLIF(TRIM(curso_orientado), '')) AS cursos
            FROM vfact_orientacao_bolsa_resolved{w}
            """,
            p,
        )
        return [
            _kpi_obj("cat-est-total", "Estudantes distintos", int(r.get("estudantes") or 0), "Orientandos no recorte"),
            _kpi_obj("cat-est-ori", "Orientações", int(r.get("orientacoes") or 0), "Vínculos de orientação"),
            _kpi_obj("cat-est-proj", "Projetos vinculados", int(r.get("projetos") or 0), "Projetos com orientandos"),
            _kpi_obj("cat-est-cursos", "Cursos", int(r.get("cursos") or 0), "Cursos representados"),
        ]

    if tipo == "areas":
        areas = _collect_areas_summary(conn)
        subareas = {s for a in areas for s in a["subareas"]}
        return [
            _kpi_obj("cat-areas-total", "Grandes áreas", len(areas), "Cobertas na pesquisa"),
            _kpi_obj("cat-areas-sub", "Subáreas", len(subareas), "Áreas de conhecimento"),
            _kpi_obj("cat-areas-proj", "Projetos mapeados", sum(int(a["projetos"]) for a in areas), "Pesquisa com área informada"),
            _kpi_obj("cat-areas-bolsas", "Bolsas e orientações", sum(int(a["bolsas"]) for a in areas), "Orientações com área informada"),
        ]

    if tipo == "projetos":
        w, p = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            _ano_clause("ano_inicio", ano),
            _eq_or_like("grande_area", grande_area, exact_like=True),
            _eq_or_like("natureza_projeto", f1, exact_like=True),
            _eq_or_like("parecer_diretoria", f2, exact_like=True),
        ])
        r = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN COALESCE(flag_aprovado, 0) = 1 THEN 1 ELSE 0 END) AS aprovados,
                COUNT(DISTINCT id_pessoa_coordenador) AS coordenadores,
                COALESCE(SUM(COALESCE(qtd_planos_trabalho, 0)), 0) AS planos
            FROM vfact_projeto_pesquisa_resolved{w}
            """,
            p,
        )
        return [
            _kpi_obj("cat-proj-total", "Projetos de pesquisa", int(r.get("total") or 0), "Projetos públicos no campus"),
            _kpi_obj("cat-proj-aprov", "Aprovados", int(r.get("aprovados") or 0), "Com parecer favorável"),
            _kpi_obj("cat-proj-coord", "Coordenadores", int(r.get("coordenadores") or 0), "Pesquisadores distintos"),
            _kpi_obj("cat-proj-planos", "Planos de trabalho", int(r.get("planos") or 0), "Planos vinculados"),
        ]

    if tipo == "bolsas":
        w, p = _where([
            _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
            _ano_clause("ano", ano),
            _eq_or_like("grande_area", grande_area, exact_like=True),
            _eq_or_like("programa_fomento", f1, exact_like=True),
            _eq_or_like("modalidade", f2, exact_like=True),
            _eq_or_like("agencia_financiadora", f3, exact_like=True),
        ])
        r = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN LOWER(COALESCE(modalidade, '')) LIKE '%bols%' THEN 1 ELSE 0 END) AS bolsistas,
                SUM(CASE WHEN LOWER(COALESCE(modalidade, '')) LIKE '%volunt%' THEN 1 ELSE 0 END) AS voluntarios,
                COALESCE(SUM(COALESCE(investimento_total_estimado, 0)), 0) AS fomento
            FROM vfact_orientacao_bolsa_resolved{w}
            """,
            p,
        )
        return [
            _kpi_obj("cat-bol-total", "Orientações e bolsas", int(r.get("total") or 0), "No recorte selecionado"),
            _kpi_obj("cat-bol-bols", "Bolsistas", int(r.get("bolsistas") or 0), "Orientações com bolsa"),
            _kpi_obj("cat-bol-vol", "Voluntários", int(r.get("voluntarios") or 0), "Orientações voluntárias"),
            _kpi_obj("cat-bol-fomento", "Fomento estimado", round(float(r.get("fomento") or 0), 2), "Estimativa calculada", fmt="currency"),
        ]

    if tipo == "producoes":
        w, p = _where([
            _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
            _ano_clause("ano", ano),
            _eq_or_like("tipo_macro_producao", f1, exact_like=True),
            _eq_or_like("subtipo_producao", f2, exact_like=True),
        ])
        r = _fetchone(
            conn,
            f"""
            SELECT
                COUNT(DISTINCT id_producao) AS obras,
                COUNT(DISTINCT CASE WHEN COALESCE(flag_artigo_periodico, 0) = 1 THEN id_producao END) AS artigos,
                COUNT(DISTINCT CASE WHEN COALESCE(flag_patente_software, 0) = 1 OR COALESCE(flag_software_sem_patente, 0) = 1 THEN id_producao END) AS soft_pat,
                COUNT(DISTINCT id_pessoa_autor) AS autores
            FROM vfact_producao_cientifica_resolved{w}
            """,
            p,
        )
        return [
            _kpi_obj("cat-prod-obras", "Obras únicas", int(r.get("obras") or 0), "Deduplicadas por publicação"),
            _kpi_obj("cat-prod-artigos", "Artigos em periódicos", int(r.get("artigos") or 0), "Publicações em periódicos"),
            _kpi_obj("cat-prod-soft", "Softwares e patentes", int(r.get("soft_pat") or 0), "Produção técnica e registros"),
            _kpi_obj("cat-prod-autores", "Autores distintos", int(r.get("autores") or 0), "Pesquisadores do campus"),
        ]

    # extensao
    w, p = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", ano),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("tipo_acao", f1, exact_like=True),
        _eq_or_like("natureza", f2, exact_like=True),
    ])
    total_acoes = int(_fetchone(conn, f"SELECT COUNT(*) AS c FROM vfact_extensao_acao_resolved{w}", p).get("c") or 0)
    wp, pp = _where([
        _campus_clause("vfact_extensao_participacao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_participacao", ano),
        _eq_or_like("grande_area", grande_area, exact_like=True),
        _eq_or_like("tipo_acao", f1, exact_like=True),
        _eq_or_like("natureza", f2, exact_like=True),
    ])
    rp = _fetchone(
        conn,
        f"""
        SELECT
            COUNT(DISTINCT id_pessoa_participante) AS publico,
            SUM(CASE WHEN COALESCE(flag_certificado, 0) = 1 THEN 1 ELSE 0 END) AS certificados,
            COALESCE(SUM(COALESCE(carga_horaria, 0)), 0) AS carga
        FROM vfact_extensao_participacao_resolved{wp}
        """,
        pp,
    )
    return [
        _kpi_obj("cat-ext-acoes", "Ações cadastradas", total_acoes, "No Campus Serra"),
        _kpi_obj("cat-ext-publico", "Público atendido", int(rp.get("publico") or 0), "Pessoas distintas"),
        _kpi_obj("cat-ext-cert", "Certificados emitidos", int(rp.get("certificados") or 0), "Participações certificadas"),
        _kpi_obj("cat-ext-carga", "Carga horária", round(float(rp.get("carga") or 0), 0), "Total acumulado", fmt="hours"),
    ]


@rpc("inicio.catalogo")
def catalogo(params: dict) -> dict[str, Any]:
    """Listagem paginada e filtrável para qualquer um dos 8 catálogos do Portal Início."""
    clean = validate(
        {
            "tipo": Str(required=True, max_length=40),
            "q": Str(default="", max_length=160, allow_blank=True, allow_null=True),
            "page": Int(default=1, min_value=1),
            "page_size": Int(default=20, min_value=1),
            "ano": Int(default=None, min_value=1900, allow_null=True),
            "grande_area": Str(default="", max_length=160, allow_blank=True, allow_null=True),
            "filtro1": Str(default="", max_length=160, allow_blank=True, allow_null=True),
            "filtro2": Str(default="", max_length=160, allow_blank=True, allow_null=True),
            "filtro3": Str(default="", max_length=160, allow_blank=True, allow_null=True),
        },
        params,
    )
    tipo = clean["tipo"].strip().lower()
    if tipo not in _CATALOGO_TIPOS:
        raise ApiError(400, {"detail": f"Catálogo inválido: {tipo}"})

    q = (clean["q"] or "").strip()
    page = min(int(clean["page"]), 10000)
    page_size = min(int(clean["page_size"]), 50)
    ano = clean["ano"]
    grande_area = (clean["grande_area"] or "").strip()
    f1 = (clean["filtro1"] or "").strip()
    f2 = (clean["filtro2"] or "").strip()
    f3 = (clean["filtro3"] or "").strip()

    with connect_dados() as conn:
        if tipo == "ext_extensionistas":
            from .inicio_extensao_portal import catalogo_ext_extensionistas
            return catalogo_ext_extensionistas(conn, q, page, page_size, ano, f1, f2)
        if tipo == "ext_temas":
            from .inicio_extensao_portal import catalogo_ext_temas
            return catalogo_ext_temas(conn, q)
        if tipo == "ext_comunidade":
            from .inicio_extensao_portal import catalogo_ext_comunidade
            return catalogo_ext_comunidade(conn, q, page, page_size, ano, grande_area, f1, f2)
        if tipo == "ext_fomento":
            from .inicio_extensao_portal import catalogo_ext_fomento
            return catalogo_ext_fomento(conn, q, page, page_size, ano, grande_area, f1, f2)
        if tipo == "ext_pendencias":
            from .inicio_extensao_portal import catalogo_ext_pendencias
            return catalogo_ext_pendencias(conn, q, page, page_size, ano, f1, f2)

        if tipo == "pesquisadores":
            res = _catalogo_pesquisadores(conn, q, page, page_size, grande_area, f1, f2)
        elif tipo == "estudantes":
            res = _catalogo_estudantes(conn, q, page, page_size, ano, f1, f2, f3)
        elif tipo == "grupos":
            res = _catalogo_grupos(conn, q, page, page_size, grande_area, f1)
        elif tipo == "projetos":
            res = _catalogo_projetos(conn, q, page, page_size, ano, grande_area, f1, f2)
        elif tipo == "bolsas":
            res = _catalogo_bolsas(conn, q, page, page_size, ano, grande_area, f1, f2, f3)
        elif tipo == "producoes":
            res = _catalogo_producoes(conn, q, page, page_size, ano, f1, f2)
        elif tipo == "areas":
            res = _catalogo_areas(conn, q)
        else:
            res = _catalogo_extensao(conn, q, page, page_size, ano, grande_area, f1, f2)
        res["kpis"] = _kpis_catalogo(conn, tipo, ano, grande_area, f1, f2, f3)
        res["graficos"] = _graficos_catalogo(conn, tipo, ano, grande_area, f1, f2, f3)
        return res


# ── 4. Páginas de Detalhe Interligadas ───────────────────────────────────────

def _parse_int_id(raw_id: str) -> int:
    try:
        val = int(raw_id.strip())
    except ValueError as exc:
        raise ApiError(404, {"detail": "Registro não encontrado no Campus Serra."}) from exc
    if val <= 0:
        raise ApiError(404, {"detail": "Registro não encontrado no Campus Serra."})
    return val


def _detalhe_pesquisador(conn, raw_id: str) -> dict[str, Any]:
    pid = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO),
        ("id_pessoa_pesquisador = ?", [pid]),
    ])
    cv = _fetchone(conn, f"SELECT * FROM vfact_pesquisador_curriculo_resolved{w}", p)

    # Projetos coordenados
    wp, pp = _where([
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", None),
        ("id_pessoa_coordenador = ?", [pid]),
    ])
    projetos = _fetchall(
        conn,
        f"""
        SELECT id_projeto, titulo_projeto, ano_inicio, ano_fim, natureza_projeto, parecer_diretoria, grande_area, coordenador_nome
        FROM vfact_projeto_pesquisa_resolved{wp}
        ORDER BY COALESCE(ano_inicio, 0) DESC, titulo_projeto ASC
        """,
        pp,
    )

    # Orientações como orientador
    wo, po = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_pessoa_orientador = ?", [pid]),
    ])
    orientacoes = _fetchall(
        conn,
        f"""
        SELECT id_orientacao, ano, programa_fomento, modalidade, titulo_plano_trabalho, id_pessoa_orientado, nome_orientado, nome_orientador, investimento_total_estimado
        FROM vfact_orientacao_bolsa_resolved{wo}
        ORDER BY COALESCE(ano, 0) DESC, id_orientacao DESC
        """,
        po,
    )

    # Grupos CNPq
    wg, pg = _where([
        _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
        ("id_pessoa_membro = ?", [pid]),
    ])
    grupos = _fetchall(
        conn,
        f"""
        SELECT id_grupo_pesquisa, nome_grupo, sigla_grupo, situacao_grupo, papel_membro, flag_lider, flag_ativo, nome_membro
        FROM vfact_grupo_pesquisa_membro_resolved{wg}
        ORDER BY COALESCE(flag_lider, 0) DESC, nome_grupo ASC
        """,
        pg,
    )

    # Produções científicas (deduplicadas)
    wpr, ppr = _where([
        _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_pessoa_autor = ?", [pid]),
    ])
    producoes = _fetchall(
        conn,
        f"""
        SELECT id_producao, MAX(titulo_producao) AS titulo_producao, MAX(ano) AS ano, MAX(tipo_macro_producao) AS tipo_macro, MAX(veiculo_publicacao) AS veiculo, MAX(nome_autor) AS nome_autor
        FROM vfact_producao_cientifica_resolved{wpr}
        GROUP BY id_producao
        ORDER BY COALESCE(MAX(ano), 0) DESC, titulo_producao ASC
        """,
        ppr,
    )

    # Coautores frequentes (top 12)
    serra_pesq_ids = _serra_pesquisador_ids(conn)
    coautores_rows = _fetchall(
        conn,
        f"""
        SELECT
            b.id_pessoa_autor,
            MAX(b.nome_autor) AS nome_autor,
            COUNT(DISTINCT b.id_producao) AS qtd_obras
        FROM vfact_producao_cientifica_resolved a
        JOIN vfact_producao_cientifica_resolved b
          ON a.id_producao = b.id_producao
        WHERE a.id_pessoa_autor = ?
          AND (a.ano IS NULL OR a.ano <= ?)
          AND (b.id_pessoa_autor IS NULL OR b.id_pessoa_autor != ?)
          AND COALESCE(b.nome_autor, '') != ''
        GROUP BY COALESCE(CAST(b.id_pessoa_autor AS TEXT), LOWER(b.nome_autor))
        ORDER BY qtd_obras DESC, nome_autor ASC
        LIMIT 12
        """,
        [pid, MAX_ANO_INICIO, pid],
    )

    # Ações de extensão (coordenador ou equipe)
    wec, pec = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
        ("id_pessoa_coordenador = ?", [pid]),
    ])
    ext_coord = _fetchall(
        conn,
        f"SELECT id_acao, titulo_acao, ano_cadastro, tipo_acao, coordenador_nome FROM vfact_extensao_acao_resolved{wec}",
        pec,
    )
    wee, pee = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_inicio", None),
        ("id_pessoa_membro = ?", [pid]),
    ])
    ext_equipe = _fetchall(
        conn,
        f"""
        SELECT DISTINCT id_acao, titulo_acao, ano_inicio AS ano, tipo_acao, papel_membro, nome_membro
        FROM vfact_extensao_equipe_execucao_resolved{wee}
        """,
        pee,
    )

    ext_by_id: dict[int, dict[str, Any]] = {}
    for r in ext_coord:
        ext_by_id[int(r["id_acao"])] = {
            "id": str(r["id_acao"]),
            "titulo": r["titulo_acao"],
            "ano": int(r["ano_cadastro"]) if r.get("ano_cadastro") is not None else None,
            "tipo": _clean_text(r.get("tipo_acao")),
            "papel": "Coordenador(a)",
        }
    for r in ext_equipe:
        aid = int(r["id_acao"])
        if aid not in ext_by_id:
            ext_by_id[aid] = {
                "id": str(aid),
                "titulo": r["titulo_acao"],
                "ano": int(r["ano"]) if r.get("ano") is not None else None,
                "tipo": _clean_text(r.get("tipo_acao")),
                "papel": _clean_text(r.get("papel_membro")) or "Equipe",
            }
    extensao_list = sorted(ext_by_id.values(), key=lambda x: (-(x["ano"] or 0), x["titulo"].lower()))

    if not cv and not projetos and not orientacoes and not grupos and not producoes and not extensao_list:
        raise ApiError(404, {"detail": "Pesquisador não encontrado no Campus Serra."})

    nome = (
        _clean_text(cv.get("nome_pesquisador"))
        or (projetos[0].get("coordenador_nome") if projetos else None)
        or (orientacoes[0].get("nome_orientador") if orientacoes else None)
        or (grupos[0].get("nome_membro") if grupos else None)
        or (producoes[0].get("nome_autor") if producoes else None)
        or (ext_coord[0].get("coordenador_nome") if ext_coord else None)
        or (ext_equipe[0].get("nome_membro") if ext_equipe else None)
        or f"Pesquisador #{pid}"
    )

    estudante_ids = _serra_estudante_ids(conn)
    return {
        "tipo": "pesquisador",
        "id": str(pid),
        "nome": nome,
        "tem_lattes": bool(cv),
        "titulacao": _clean_text(cv.get("titulacao")),
        "bolsista_pq": bool(cv.get("flag_bolsista_produtividade")),
        "categoria_pq": _clean_text(cv.get("categoria_bolsa_produtividade")),
        "lattes_url": _safe_lattes_url(cv.get("id_lattes")),
        "data_atualizacao_cv": _clean_text(cv.get("data_atualizacao_cv")),
        "grandes_areas": _split_semicolon(cv.get("grandes_areas")),
        "areas_atuacao": _split_semicolon(cv.get("areas_atuacao")),
        "linhas_pesquisa": _split_semicolon(cv.get("linhas_pesquisa")),
        "idiomas": _split_semicolon(cv.get("idiomas")),
        "formacoes": _split_semicolon(cv.get("formacoes_academicas")),
        "resumo": {
            "projetos": len(projetos),
            "orientacoes": len(orientacoes),
            "grupos": len(grupos),
            "producoes": len(producoes),
            "extensao": len(extensao_list),
        },
        "projetos": [
            {
                "id": str(r["id_projeto"]),
                "titulo": r["titulo_projeto"],
                "ano_inicio": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None,
                "ano_fim": int(r["ano_fim"]) if r.get("ano_fim") is not None else None,
                "natureza": _clean_text(r.get("natureza_projeto")),
                "grande_area": _clean_text(r.get("grande_area")),
            }
            for r in projetos
        ],
        "orientacoes": [
            {
                "id": str(r["id_orientacao"]),
                "ano": int(r["ano"]) if r.get("ano") is not None else None,
                "programa": _clean_text(r.get("programa_fomento")),
                "modalidade": _clean_text(r.get("modalidade")),
                "titulo_plano": _clean_text(r.get("titulo_plano_trabalho")),
                "estudante_id": str(r["id_pessoa_orientado"]) if r.get("id_pessoa_orientado") is not None and int(r["id_pessoa_orientado"]) in estudante_ids else None,
                "estudante_nome": _clean_text(r.get("nome_orientado")),
                "investimento_estimado": float(r["investimento_total_estimado"]) if r.get("investimento_total_estimado") is not None else None,
            }
            for r in orientacoes
        ],
        "grupos": [
            {
                "id": str(r["id_grupo_pesquisa"]),
                "nome": r["nome_grupo"],
                "sigla": _clean_text(r.get("sigla_grupo")),
                "situacao": _clean_text(r.get("situacao_grupo")),
                "papel": _clean_text(r.get("papel_membro")),
                "lider": bool(r.get("flag_lider")),
                "ativo": bool(r.get("flag_ativo")),
            }
            for r in grupos
        ],
        "producoes": [
            {
                "id": str(r["id_producao"]),
                "titulo": r["titulo_producao"],
                "ano": int(r["ano"]) if r.get("ano") is not None else None,
                "tipo_macro": _clean_text(r.get("tipo_macro")),
                "veiculo": _clean_text(r.get("veiculo")),
            }
            for r in producoes[:50]
        ],
        "total_producoes": len(producoes),
        "coautores": [
            {
                "id": str(r["id_pessoa_autor"]) if r.get("id_pessoa_autor") is not None and int(r["id_pessoa_autor"]) in serra_pesq_ids else None,
                "nome": r["nome_autor"],
                "qtd_obras": int(r["qtd_obras"] or 0),
            }
            for r in coautores_rows
        ],
        "extensao": extensao_list,
    }


def _detalhe_estudante(conn, raw_id: str) -> dict[str, Any]:
    eid = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_pessoa_orientado = ?", [eid]),
    ])
    orientacoes = _fetchall(
        conn,
        f"""
        SELECT
            id_orientacao, ano, programa_fomento, modalidade, agencia_financiadora,
            titulo_plano_trabalho, id_projeto, titulo_projeto,
            id_pessoa_orientador, nome_orientador, curso_orientado, nivel_treinamento_aluno,
            investimento_total_estimado, flag_cancelado, nome_orientado
        FROM vfact_orientacao_bolsa_resolved{w}
        ORDER BY COALESCE(ano, 0) DESC, id_orientacao DESC
        """,
        p,
    )
    if not orientacoes:
        raise ApiError(404, {"detail": "Estudante não encontrado no Campus Serra."})

    serra_pesq_ids = _serra_pesquisador_ids(conn)
    # Projetos não sigilosos existentes para validar link
    proj_ids = list({int(r["id_projeto"]) for r in orientacoes if r.get("id_projeto") is not None})
    valid_proj_ids: set[int] = set()
    if proj_ids:
        ph = ",".join("?" * len(proj_ids))
        wp, pp = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            (f"id_projeto IN ({ph})", proj_ids),
        ])
        valid_proj_ids = {int(r[0]) for r in conn.execute(f"SELECT id_projeto FROM vfact_projeto_pesquisa_resolved{wp}", pp)}

    # Grupos CNPq vinculados ao mesmo id_pessoa
    wg, pg = _where([
        _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
        ("id_pessoa_membro = ?", [eid]),
    ])
    grupos = _fetchall(
        conn,
        f"SELECT DISTINCT id_grupo_pesquisa, nome_grupo, sigla_grupo, papel_membro, flag_ativo FROM vfact_grupo_pesquisa_membro_resolved{wg}",
        pg,
    )

    # Extensão vinculada ao mesmo id_pessoa
    we, pe = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_inicio", None),
        ("id_pessoa_membro = ?", [eid]),
    ])
    extensao = _fetchall(
        conn,
        f"SELECT DISTINCT id_acao, titulo_acao, ano_inicio, papel_membro FROM vfact_extensao_equipe_execucao_resolved{we} ORDER BY COALESCE(ano_inicio, 0) DESC",
        pe,
    )

    cursos = sorted({c for r in orientacoes if (c := _clean_text(r.get("curso_orientado")))}, key=lambda s: s.lower())
    niveis = sorted({n for r in orientacoes if (n := _clean_text(r.get("nivel_treinamento_aluno")))}, key=lambda s: s.lower())
    orientadores_map: dict[str, dict[str, Any]] = {}
    for r in orientacoes:
        onome = _clean_text(r.get("nome_orientador"))
        if not onome:
            continue
        oid = int(r["id_pessoa_orientador"]) if r.get("id_pessoa_orientador") is not None else None
        key = str(oid) if oid is not None else onome.lower()
        if key not in orientadores_map:
            orientadores_map[key] = {
                "id": str(oid) if oid is not None and oid in serra_pesq_ids else None,
                "nome": onome,
            }

    return {
        "tipo": "estudante",
        "id": str(eid),
        "nome": orientacoes[0]["nome_orientado"],
        "cursos": cursos,
        "niveis": niveis,
        "orientadores": list(orientadores_map.values()),
        "bolsas": [
            {
                "id": str(r["id_orientacao"]),
                "ano": int(r["ano"]) if r.get("ano") is not None else None,
                "programa": _clean_text(r.get("programa_fomento")),
                "modalidade": _clean_text(r.get("modalidade")),
                "agencia": _clean_text(r.get("agencia_financiadora")),
                "titulo_plano": _clean_text(r.get("titulo_plano_trabalho")) or _clean_text(r.get("titulo_projeto")),
                "projeto_id": str(r["id_projeto"]) if r.get("id_projeto") is not None and int(r["id_projeto"]) in valid_proj_ids else None,
                "projeto_titulo": _clean_text(r.get("titulo_projeto")),
                "orientador_id": str(r["id_pessoa_orientador"]) if r.get("id_pessoa_orientador") is not None and int(r["id_pessoa_orientador"]) in serra_pesq_ids else None,
                "orientador_nome": _clean_text(r.get("nome_orientador")),
                "investimento_estimado": float(r["investimento_total_estimado"]) if r.get("investimento_total_estimado") is not None else None,
                "cancelado": bool(r.get("flag_cancelado")),
            }
            for r in orientacoes
        ],
        "grupos": [
            {
                "id": str(r["id_grupo_pesquisa"]),
                "nome": r["nome_grupo"],
                "sigla": _clean_text(r.get("sigla_grupo")),
                "papel": _clean_text(r.get("papel_membro")),
                "ativo": bool(r.get("flag_ativo")),
            }
            for r in grupos
        ],
        "extensao": [
            {
                "id": str(r["id_acao"]),
                "titulo": r["titulo_acao"],
                "ano": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None,
                "papel": _clean_text(r.get("papel_membro")),
            }
            for r in extensao
        ],
    }


def _detalhe_grupo(conn, raw_id: str) -> dict[str, Any]:
    gid = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
        ("id_grupo_pesquisa = ?", [gid]),
    ])
    rows = _fetchall(
        conn,
        f"""
        SELECT * FROM vfact_grupo_pesquisa_membro_resolved{w}
        ORDER BY COALESCE(flag_lider, 0) DESC, COALESCE(flag_ativo, 0) DESC, nome_membro ASC
        """,
        p,
    )
    if not rows:
        raise ApiError(404, {"detail": "Grupo de pesquisa não encontrado no Campus Serra."})

    head = rows[0]
    serra_pesq_ids = _serra_pesquisador_ids(conn)
    estudante_ids = _serra_estudante_ids(conn)

    membros = []
    seen_m: set[tuple[Any, str]] = set()
    for r in rows:
        nome_m = _clean_text(r.get("nome_membro"))
        if not nome_m:
            continue
        mid = int(r["id_pessoa_membro"]) if r.get("id_pessoa_membro") is not None else None
        key = (mid, nome_m.lower())
        if key in seen_m:
            continue
        seen_m.add(key)
        route = None
        if mid is not None:
            if mid in serra_pesq_ids:
                route = f"/inicio/pesquisadores/{mid}"
            elif mid in estudante_ids:
                route = f"/inicio/estudantes/{mid}"
        membros.append({
            "id": str(mid) if mid is not None else None,
            "nome": nome_m,
            "papel": _clean_text(r.get("papel_membro")),
            "titulacao": _clean_text(r.get("titulacao_membro")),
            "status": _clean_text(r.get("status_participacao")),
            "lider": bool(r.get("flag_lider")),
            "ativo": bool(r.get("flag_ativo")),
            "route": route,
        })

    # Projetos relacionados por nome ou sigla do grupo
    nome_grp = _clean_text(head.get("nome_grupo")) or ""
    sigla_grp = _clean_text(head.get("sigla_grupo")) or ""
    proj_filters = [f"COALESCE(grupos_pesquisa, '') LIKE ? ESCAPE '\\'"]
    proj_params: list[Any] = [f"%{_escape_like(nome_grp)}%"]
    if sigla_grp and len(sigla_grp) >= 2:
        proj_filters.append("COALESCE(grupos_pesquisa, '') LIKE ? ESCAPE '\\'")
        proj_params.append(f"%{_escape_like(sigla_grp)}%")
    wp, pp = _where([
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", None),
        ("(" + " OR ".join(proj_filters) + ")", proj_params),
    ])
    projetos = _fetchall(
        conn,
        f"""
        SELECT id_projeto, titulo_projeto, ano_inicio, coordenador_nome, natureza_projeto
        FROM vfact_projeto_pesquisa_resolved{wp}
        ORDER BY COALESCE(ano_inicio, 0) DESC, titulo_projeto ASC
        LIMIT 30
        """,
        pp,
    )

    return {
        "tipo": "grupo",
        "id": str(gid),
        "nome": head["nome_grupo"],
        "sigla": _clean_text(head.get("sigla_grupo")),
        "situacao": _clean_text(head.get("situacao_grupo")),
        "ano_formacao": int(head["ano_formacao"]) if head.get("ano_formacao") is not None else None,
        "data_situacao": _clean_text(head.get("data_situacao")),
        "data_ultimo_envio": _clean_text(head.get("data_ultimo_envio")),
        "url_cnpq": _safe_http_url(head.get("url_cnpq")),
        "grande_area": _clean_text(head.get("grande_area")),
        "area_conhecimento": _clean_text(head.get("area_conhecimento")),
        "linhas_pesquisa": _split_semicolon(head.get("linhas_pesquisa")),
        "instituicoes_parceiras": _split_semicolon(head.get("instituicoes_parceiras")),
        "membros": membros,
        "projetos": [
            {
                "id": str(r["id_projeto"]),
                "titulo": r["titulo_projeto"],
                "ano_inicio": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None,
                "coordenador": _clean_text(r.get("coordenador_nome")),
                "natureza": _clean_text(r.get("natureza_projeto")),
            }
            for r in projetos
        ],
    }


def _detalhe_projeto(conn, raw_id: str) -> dict[str, Any]:
    pid = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", None),
        ("id_projeto = ?", [pid]),
    ])
    row = _fetchone(conn, f"SELECT * FROM vfact_projeto_pesquisa_resolved{w}", p)
    if not row:
        raise ApiError(404, {"detail": "Projeto de pesquisa não encontrado no Campus Serra."})

    serra_pesq_ids = _serra_pesquisador_ids(conn)
    estudante_ids = _serra_estudante_ids(conn)

    # Bolsas/planos vinculados
    wb, pb = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_projeto = ?", [pid]),
    ])
    bolsas = _fetchall(
        conn,
        f"""
        SELECT id_orientacao, ano, programa_fomento, modalidade, titulo_plano_trabalho, id_pessoa_orientado, nome_orientado, investimento_total_estimado
        FROM vfact_orientacao_bolsa_resolved{wb}
        ORDER BY COALESCE(ano, 0) DESC, id_orientacao DESC
        """,
        pb,
    )

    coord_id = int(row["id_pessoa_coordenador"]) if row.get("id_pessoa_coordenador") is not None else None
    return {
        "tipo": "projeto",
        "id": str(pid),
        "titulo": row["titulo_projeto"],
        "origem_registro": _clean_text(row.get("origem_registro")),
        "natureza": _clean_text(row.get("natureza_projeto")),
        "parecer": _clean_text(row.get("parecer_diretoria")),
        "aprovado": bool(row.get("flag_aprovado")),
        "data_inicio": _clean_text(row.get("data_inicio")),
        "data_fim": _clean_text(row.get("data_fim")),
        "ano_inicio": int(row["ano_inicio"]) if row.get("ano_inicio") is not None else None,
        "ano_fim": int(row["ano_fim"]) if row.get("ano_fim") is not None else None,
        "duracao_meses": int(row["duracao_meses_prevista"]) if row.get("duracao_meses_prevista") is not None else None,
        "grande_area": _clean_text(row.get("grande_area")),
        "area_conhecimento": _clean_text(row.get("area_conhecimento")),
        "coordenador": {
            "id": str(coord_id) if coord_id is not None and coord_id in serra_pesq_ids else None,
            "nome": _clean_text(row.get("coordenador_nome")),
            "titulacao": _clean_text(row.get("titulacao_coordenador")),
        },
        "palavras_chave": _split_semicolon(row.get("palavras_chave")),
        "parceiros_demandantes": _split_semicolon(row.get("parceiros_demandantes")),
        "grupos_pesquisa": _split_semicolon(row.get("grupos_pesquisa")),
        "grupos_externos": _split_semicolon(row.get("grupos_externos")),
        "qtd_planos_trabalho": int(row["qtd_planos_trabalho"] or 0),
        "qtd_pesquisadores_equipe": int(row["qtd_pesquisadores_equipe"] or 0),
        "qtd_estudantes_equipe": int(row["qtd_estudantes_equipe"] or 0),
        "bolsas": [
            {
                "id": str(b["id_orientacao"]),
                "ano": int(b["ano"]) if b.get("ano") is not None else None,
                "programa": _clean_text(b.get("programa_fomento")),
                "modalidade": _clean_text(b.get("modalidade")),
                "titulo_plano": _clean_text(b.get("titulo_plano_trabalho")),
                "estudante_id": str(b["id_pessoa_orientado"]) if b.get("id_pessoa_orientado") is not None and int(b["id_pessoa_orientado"]) in estudante_ids else None,
                "estudante_nome": _clean_text(b.get("nome_orientado")),
                "investimento_estimado": float(b["investimento_total_estimado"]) if b.get("investimento_total_estimado") is not None else None,
            }
            for b in bolsas
        ],
    }


def _detalhe_bolsa(conn, raw_id: str) -> dict[str, Any]:
    oid = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_orientacao_bolsa_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_orientacao = ?", [oid]),
    ])
    row = _fetchone(conn, f"SELECT * FROM vfact_orientacao_bolsa_resolved{w}", p)
    if not row:
        raise ApiError(404, {"detail": "Bolsa/orientação não encontrada no Campus Serra."})

    serra_pesq_ids = _serra_pesquisador_ids(conn)
    estudante_ids = _serra_estudante_ids(conn)
    proj_id = int(row["id_projeto"]) if row.get("id_projeto") is not None else None
    proj_clicavel = False
    if proj_id is not None:
        wp, pp = _where([
            _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
            _nao_sigiloso_clause(),
            ("id_projeto = ?", [proj_id]),
        ])
        proj_clicavel = bool(_fetchone(conn, f"SELECT 1 AS ok FROM vfact_projeto_pesquisa_resolved{wp}", pp))

    orientador_id = int(row["id_pessoa_orientador"]) if row.get("id_pessoa_orientador") is not None else None
    estudante_id = int(row["id_pessoa_orientado"]) if row.get("id_pessoa_orientado") is not None else None

    return {
        "tipo": "bolsa",
        "id": str(oid),
        "ano": int(row["ano"]) if row.get("ano") is not None else None,
        "titulo_plano": _clean_text(row.get("titulo_plano_trabalho")) or _clean_text(row.get("titulo_projeto")) or f"Orientação #{oid}",
        "codigo_plano": _clean_text(row.get("codigo_plano_trabalho")),
        "titulo_edital": _clean_text(row.get("titulo_edital")),
        "programa": _clean_text(row.get("programa_fomento")),
        "modalidade": _clean_text(row.get("modalidade")),
        "agencia": _clean_text(row.get("agencia_financiadora")),
        "grande_area": _clean_text(row.get("grande_area")),
        "area_conhecimento": _clean_text(row.get("area_conhecimento")),
        "data_inicio": _clean_text(row.get("data_inicio")),
        "data_fim": _clean_text(row.get("data_fim")),
        "duracao_meses": float(row["duracao_meses_efetiva"]) if row.get("duracao_meses_efetiva") is not None else (float(row["duracao_meses"]) if row.get("duracao_meses") is not None else None),
        "valor_bolsa_mensal_estimado": float(row["valor_bolsa_mensal"]) if row.get("valor_bolsa_mensal") is not None else None,
        "investimento_total_estimado": float(row["investimento_total_estimado"]) if row.get("investimento_total_estimado") is not None else None,
        "cancelado": bool(row.get("flag_cancelado")),
        "relatorio_enviado": bool(row.get("flag_relatorio_enviado")),
        "orientador": {
            "id": str(orientador_id) if orientador_id is not None and orientador_id in serra_pesq_ids else None,
            "nome": _clean_text(row.get("nome_orientador")),
            "titulacao": _clean_text(row.get("titulacao_orientador")),
        },
        "estudante": {
            "id": str(estudante_id) if estudante_id is not None and estudante_id in estudante_ids else None,
            "nome": _clean_text(row.get("nome_orientado")),
            "curso": _clean_text(row.get("curso_orientado")),
            "nivel": _clean_text(row.get("nivel_treinamento_aluno")),
        },
        "projeto": {
            "id": str(proj_id) if proj_clicavel and proj_id is not None else None,
            "titulo": _clean_text(row.get("titulo_projeto")),
        },
    }


def _detalhe_producao(conn, raw_id: str) -> dict[str, Any]:
    prod_id = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_producao_cientifica_resolved", CAMPUS_INICIO),
        _ano_clause("ano", None),
        ("id_producao = ?", [prod_id]),
    ])
    serra_rows = _fetchall(conn, f"SELECT * FROM vfact_producao_cientifica_resolved{w}", p)
    if not serra_rows:
        raise ApiError(404, {"detail": "Produção científica não encontrada no Campus Serra."})

    # Buscar todos os coautores da mesma obra (inclusive externos, marcando clicável apenas os do campus)
    all_rows = _fetchall(
        conn,
        "SELECT id_pessoa_autor, nome_autor, id_lattes_autor, campus, instituicao_vinculo FROM vfact_producao_cientifica_resolved WHERE id_producao = ? ORDER BY nome_autor ASC",
        [prod_id],
    )
    head = serra_rows[0]
    serra_pesq_ids = _serra_pesquisador_ids(conn)
    autores = []
    seen_a: set[tuple[Any, str]] = set()
    for r in all_rows:
        nome_a = _clean_text(r.get("nome_autor"))
        if not nome_a:
            continue
        aid = int(r["id_pessoa_autor"]) if r.get("id_pessoa_autor") is not None else None
        key = (aid, nome_a.lower())
        if key in seen_a:
            continue
        seen_a.add(key)
        autores.append({
            "id": str(aid) if aid is not None and aid in serra_pesq_ids else None,
            "nome": nome_a,
            "campus": _clean_text(r.get("campus")),
            "lattes_url": _safe_lattes_url(r.get("id_lattes_autor")),
        })

    return {
        "tipo": "producao",
        "id": str(prod_id),
        "titulo": head["titulo_producao"],
        "ano": int(head["ano"]) if head.get("ano") is not None else None,
        "tipo_macro": _clean_text(head.get("tipo_macro_producao")),
        "subtipo": _clean_text(head.get("subtipo_producao")),
        "natureza_artigo": _clean_text(head.get("natureza_artigo")),
        "veiculo": _clean_text(head.get("veiculo_publicacao")),
        "doi": _clean_text(head.get("doi")),
        "doi_url": _safe_doi_url(head.get("doi")),
        "issn_isbn": _clean_text(head.get("issn_isbn")),
        "autores": autores,
    }


def _detalhe_area(conn, raw_slug: str) -> dict[str, Any]:
    slug_target = _slugify(raw_slug)
    areas = _collect_areas_summary(conn)
    match = next((a for a in areas if a["slug"] == slug_target), None)
    if match is None:
        raise ApiError(404, {"detail": "Área de conhecimento não encontrada no Campus Serra."})

    nome = match["nome"]

    w_pesq, p_pesq = _where([
        _campus_clause("vfact_pesquisador_curriculo_resolved", CAMPUS_INICIO),
        _eq_or_like("grandes_areas", nome, exact_like=False),
    ])
    pesquisadores = _fetchall(
        conn,
        f"SELECT id_pessoa_pesquisador, nome_pesquisador, titulacao FROM vfact_pesquisador_curriculo_resolved{w_pesq} ORDER BY nome_pesquisador ASC LIMIT 25",
        p_pesq,
    )

    w_grp, p_grp = _where([
        _campus_clause("vfact_grupo_pesquisa_membro_resolved", CAMPUS_INICIO),
        ("UPPER(COALESCE(situacao_grupo, '')) LIKE 'CERTIFICADO%'", []),
        _eq_or_like("grande_area", nome, exact_like=True),
    ])
    grupos = _fetchall(
        conn,
        f"SELECT id_grupo_pesquisa, MAX(nome_grupo) AS nome_grupo, MAX(sigla_grupo) AS sigla_grupo FROM vfact_grupo_pesquisa_membro_resolved{w_grp} GROUP BY id_grupo_pesquisa ORDER BY nome_grupo ASC LIMIT 25",
        p_grp,
    )

    w_proj, p_proj = _where([
        _campus_clause("vfact_projeto_pesquisa_resolved", CAMPUS_INICIO),
        _nao_sigiloso_clause(),
        _ano_clause("ano_inicio", None),
        _eq_or_like("grande_area", nome, exact_like=True),
    ])
    projetos = _fetchall(
        conn,
        f"SELECT id_projeto, titulo_projeto, ano_inicio, coordenador_nome FROM vfact_projeto_pesquisa_resolved{w_proj} ORDER BY COALESCE(ano_inicio, 0) DESC, titulo_projeto ASC LIMIT 25",
        p_proj,
    )

    return {
        "tipo": "area",
        **match,
        "lista_pesquisadores": [
            {"id": str(r["id_pessoa_pesquisador"]), "nome": r["nome_pesquisador"], "titulacao": _clean_text(r.get("titulacao"))}
            for r in pesquisadores
        ],
        "lista_grupos": [
            {"id": str(r["id_grupo_pesquisa"]), "nome": r["nome_grupo"], "sigla": _clean_text(r.get("sigla_grupo"))}
            for r in grupos
        ],
        "lista_projetos": [
            {"id": str(r["id_projeto"]), "titulo": r["titulo_projeto"], "ano_inicio": int(r["ano_inicio"]) if r.get("ano_inicio") is not None else None, "coordenador": _clean_text(r.get("coordenador_nome"))}
            for r in projetos
        ],
    }


def _detalhe_extensao(conn, raw_id: str) -> dict[str, Any]:
    aid = _parse_int_id(raw_id)
    w, p = _where([
        _campus_clause("vfact_extensao_acao_resolved", CAMPUS_INICIO),
        _ano_clause("ano_cadastro", None),
        ("id_acao = ?", [aid]),
    ])
    row = _fetchone(conn, f"SELECT * FROM vfact_extensao_acao_resolved{w}", p)
    if not row:
        raise ApiError(404, {"detail": "Ação de extensão não encontrada no Campus Serra."})

    # KPIs de participação
    wp, pp = _where([
        _campus_clause("vfact_extensao_participacao_resolved", CAMPUS_INICIO),
        ("id_acao = ?", [aid]),
    ])
    part = _fetchone(
        conn,
        f"""
        SELECT
            COUNT(DISTINCT id_pessoa_participante) AS publico_distinto,
            COUNT(*) AS participacoes,
            SUM(CASE WHEN COALESCE(flag_certificado, 0) = 1 THEN 1 ELSE 0 END) AS certificados,
            COALESCE(SUM(COALESCE(carga_horaria, 0)), 0) AS carga_horaria
        FROM vfact_extensao_participacao_resolved{wp}
        """,
        pp,
    )

    # Equipe de execução
    we, pe = _where([
        _campus_clause("vfact_extensao_equipe_execucao_resolved", CAMPUS_INICIO),
        ("id_acao = ?", [aid]),
    ])
    equipe_rows = _fetchall(
        conn,
        f"""
        SELECT
            id_pessoa_membro,
            MAX(nome_membro) AS nome_membro,
            MAX(vinculo) AS vinculo,
            REPLACE(GROUP_CONCAT(DISTINCT papel_membro), ',', ', ') AS papeis,
            MIN(data_inicio) AS data_inicio,
            MAX(data_fim) AS data_fim
        FROM vfact_extensao_equipe_execucao_resolved{we}
        GROUP BY COALESCE(CAST(id_pessoa_membro AS TEXT), LOWER(COALESCE(nome_membro, '')))
        ORDER BY nome_membro ASC
        """,
        pe,
    )

    serra_pesq_ids = _serra_pesquisador_ids(conn)
    estudante_ids = _serra_estudante_ids(conn)
    coord_id = int(row["id_pessoa_coordenador"]) if row.get("id_pessoa_coordenador") is not None else None

    equipe = []
    for r in equipe_rows:
        nome_m = _clean_text(r.get("nome_membro"))
        if not nome_m:
            continue
        mid = int(r["id_pessoa_membro"]) if r.get("id_pessoa_membro") is not None else None
        route = None
        if mid is not None:
            if mid in serra_pesq_ids:
                route = f"/inicio/pesquisadores/{mid}"
            elif mid in estudante_ids:
                route = f"/inicio/estudantes/{mid}"
        equipe.append({
            "id": str(mid) if mid is not None else None,
            "nome": nome_m,
            "vinculo": _clean_text(r.get("vinculo")),
            "papeis": _clean_text(r.get("papeis")),
            "data_inicio": _clean_text(r.get("data_inicio")),
            "data_fim": _clean_text(r.get("data_fim")),
            "route": route,
        })

    return {
        "tipo": "extensao",
        "id": str(aid),
        "titulo": row["titulo_acao"],
        "titulo_acao_pai": _clean_text(row.get("titulo_acao_pai")),
        "processo": _clean_text(row.get("processo")),
        "data_cadastro": _clean_text(row.get("data_cadastro")),
        "ano_cadastro": int(row["ano_cadastro"]) if row.get("ano_cadastro") is not None else None,
        "tipo_acao": _clean_text(row.get("tipo_acao")),
        "natureza": _clean_text(row.get("natureza")),
        "grande_area": _clean_text(row.get("grande_area")),
        "orgao_fomento": _clean_text(row.get("orgao_fomento")),
        "relatorio_aprovado": bool(row.get("flag_relatorio_aprovado")),
        "url_detalhe": _safe_http_url(row.get("url_detalhe")),
        "coordenador": {
            "id": str(coord_id) if coord_id is not None and coord_id in serra_pesq_ids else None,
            "nome": _clean_text(row.get("coordenador_nome")),
        },
        "kpis": {
            "publico_distinto": int(part.get("publico_distinto") or 0),
            "participacoes": int(part.get("participacoes") or 0),
            "certificados": int(part.get("certificados") or 0),
            "carga_horaria": round(float(part.get("carga_horaria") or 0), 1),
        },
        "equipe": equipe,
    }


@rpc("inicio.detalhe")
def detalhe(params: dict) -> dict[str, Any]:
    """Ficha detalhada de qualquer entidade do Portal Início (Campus Serra, <= 2026)."""
    clean = validate(
        {
            "tipo": Str(required=True, max_length=40),
            "id": Str(required=True, max_length=160),
        },
        params,
    )
    tipo = clean["tipo"].strip().lower()
    raw_id = clean["id"].strip()
    if tipo not in _DETALHE_TIPOS:
        raise ApiError(400, {"detail": f"Tipo de detalhe inválido: {tipo}"})

    with connect_dados() as conn:
        if tipo == "pesquisador":
            return _detalhe_pesquisador(conn, raw_id)
        if tipo == "estudante":
            return _detalhe_estudante(conn, raw_id)
        if tipo == "grupo":
            return _detalhe_grupo(conn, raw_id)
        if tipo == "projeto":
            return _detalhe_projeto(conn, raw_id)
        if tipo == "bolsa":
            return _detalhe_bolsa(conn, raw_id)
        if tipo == "producao":
            return _detalhe_producao(conn, raw_id)
        if tipo == "area":
            return _detalhe_area(conn, raw_id)
        if tipo == "extensionista":
            from .inicio_extensao_portal import detalhe_extensionista
            return detalhe_extensionista(conn, raw_id)
        if tipo == "tema_extensao":
            from .inicio_extensao_portal import detalhe_tema_extensao
            return detalhe_tema_extensao(conn, raw_id)
        return _detalhe_extensao(conn, raw_id)
