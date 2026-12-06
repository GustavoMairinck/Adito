import difflib
import re
import unicodedata

import sqlglot
from sqlglot import exp

from core.contexts import read_policy_for
from core.datastore import _like_to_regex, connect_dados
from core.rich_logging import (
    log_error,
    log_node_end,
    log_node_start,
    log_panel,
    log_success,
    log_warning,
)

from ..sql_security import validate_read_only_sql
from ..state import BiAgentState

_MISSING_FIELD_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "coordenador_nome",
        (
            r"\bsem\s+coordenador\b",
            r"\bnao\s+(possuem|tem|possui|tiveram)\s+coordenador\b",
            r"\bcoordenador\s+(nao\s+informado|ausente|vazio)\b",
        ),
    ),
    (
        "programa_fomento",
        (
            r"\bsem\s+programa(\s+de\s+fomento)?\b",
            r"\bnao\s+(possuem|tem|possui)\s+programa(\s+de\s+fomento)?\b",
            r"\bprograma(\s+de\s+fomento)?\s+(nao\s+informado|nao\s+especificado|ausente)\b",
        ),
    ),
)

_EXCLUSION_PATTERNS: tuple[str, ...] = (
    r"\bexclua\b",
    r"\bexcluindo\b",
    r"\bexceto\b",
    r"\bdesconsidere\b",
    r"\bignore\b",
    r"\bapenas\s+com\b",
    r"\bsomente\s+com\b",
)

_STANDARD_MISSING_MARKERS: frozenset[str] = frozenset({
    "nao informado",
})

_LEGACY_MISSING_MARKERS: frozenset[str] = frozenset({
    "",
    "nao informada",
    "nao especificado",
    "nao especificada",
    "sem informacao",
})

_SINGLE_CAMPUS_VIEWS: frozenset[str] = frozenset({
    "vfact_extensao_participacao_resolved",
    "vfact_projeto_pesquisa_resolved",
    "vfact_orientacao_bolsa_resolved",
    "vfact_producao_cientifica_resolved",
    "vfact_pesquisador_curriculo_resolved",
    "vfact_grupo_pesquisa_membro_resolved",
})

_EXPLICIT_TIPO_PROJETO_RE = re.compile(
    r"\b(?:(?:do\s+)?tipo\s+(?:de\s+acao\s+)?projeto|tipo\s+de\s+acao|"
    r"classificad[oa]s?\s+como\s+(?:os?\s+)?projetos?|"
    r"(?:somente|apenas|so)\s+(?:os\s+)?(?:do\s+tipo\s+)?projetos?)\b"
)
_EXPLICIT_ID_REQUEST_RE = re.compile(
    r"\b(?:ids?|identificador\w*|codigo\w*|processo\w*|doi|issn|isbn|"
    r"id\s+lattes|lattes\s+id|numero\s+(?:do\s+)?lattes|links?|urls?|"
    r"numero\s+do\s+processo)\b"
)
_HIDDEN_ID_EXACT: frozenset[str] = frozenset({"processo", "doi", "issn_isbn"})
_NON_TEXT_COL_RE = re.compile(
    r"^(?:id|data|ano|mes|qtd|total|valor|investimento|duracao|tempo|carga|flag|media|percentual|taxa)(?:_|$)"
    r"|_(?:id|data|ano|mes|dias|meses|pct|rs)$",
    re.IGNORECASE,
)


def _norm_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value or "")
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped.lower()).strip()


def _column_matches(node: exp.Expression, col_name: str) -> bool:
    for col in node.find_all(exp.Column):
        if (col.name or "").lower() == col_name:
            return True
    return False


def _filter_clauses(tree: exp.Expression) -> list[exp.Expression]:
    return [*tree.find_all(exp.Where), *tree.find_all(exp.Having)]


def _has_null_handling(tree: exp.Expression, col_name: str) -> bool:
    for clause in _filter_clauses(tree):
        for is_node in clause.find_all(exp.Is):
            if (
                not isinstance(is_node.parent, exp.Not)
                and isinstance(is_node.expression, exp.Null)
                and _column_matches(is_node.this, col_name)
            ):
                return True
        for coal_node in clause.find_all(exp.Coalesce):
            if _column_matches(coal_node, col_name):
                return True
    return False


def _filters_column_by_markers(
    tree: exp.Expression,
    col_name: str,
    markers: frozenset[str],
) -> bool:
    for clause in _filter_clauses(tree):
        for eq_node in clause.find_all(exp.EQ):
            for side, other in ((eq_node.this, eq_node.expression), (eq_node.expression, eq_node.this)):
                if _column_matches(side, col_name) and isinstance(other, exp.Literal) and other.is_string:
                    if _norm_text(other.this) in markers:
                        return True
        for like_node in clause.find_all((exp.Like, exp.ILike)):
            if _column_matches(like_node.this, col_name) and isinstance(like_node.expression, exp.Literal) and like_node.expression.is_string:
                if _norm_text(like_node.expression.this.strip("%")) in markers:
                    return True
        for in_node in clause.find_all(exp.In):
            if _column_matches(in_node.this, col_name):
                for arg in in_node.expressions or []:
                    if isinstance(arg, exp.Literal) and arg.is_string and _norm_text(arg.this) in markers:
                        return True
    return False


def check_missing_null_guard(question: str, sql: str, dialect: str = "sqlite") -> str | None:
    """Garante checagem de 'Não Informado' quando a pergunta pede registros ausentes em colunas padronizadas.

    Nas views refatoradas (Issue #138), `coordenador_nome` e `programa_fomento` sempre usam
    'Não Informado' em vez de NULL real ou rótulos legados ('Não Especificado', 'Não Informada', '');
    filtrar apenas por IS NULL ou rótulos legados retornaria 0 linhas.
    """
    q_norm = _norm_text(question)
    if not q_norm or any(re.search(pat, q_norm) for pat in _EXCLUSION_PATTERNS):
        return None

    target_cols = [
        col for col, patterns in _MISSING_FIELD_PATTERNS
        if any(re.search(pat, q_norm) for pat in patterns)
    ]
    if not target_cols:
        return None

    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None

    for col in target_cols:
        uses_standard = _filters_column_by_markers(tree, col, _STANDARD_MISSING_MARKERS)
        uses_null_or_legacy = (
            _has_null_handling(tree, col)
            or _filters_column_by_markers(tree, col, _LEGACY_MISSING_MARKERS)
        )
        if uses_null_or_legacy and not uses_standard:
            return (
                f"A consulta filtra registros sem '{col}' apenas por IS NULL ou rótulo legado, mas nas views "
                f"essa coluna usa o texto padronizado 'Não Informado'. Inclua \"{col} = 'Não Informado'\" na condição."
            )
    return None


def _coluna_comparada(node: exp.Expression) -> str | None:
    """Nome da coluna em `col`, `LOWER(col)`, `UPPER(col)` ou `TRIM(col)`."""
    while isinstance(node, (exp.Lower, exp.Upper, exp.Trim)):
        node = node.this
    return (node.name or "").lower() if isinstance(node, exp.Column) else None


def _literais_de_texto(tree: exp.Expression):
    """(coluna, literal, é_like) de cada filtro de texto em WHERE/HAVING."""
    for clause in _filter_clauses(tree):
        for node in clause.find_all(exp.EQ, exp.Like, exp.ILike, exp.In):
            # NOT IN / NOT LIKE excluem: valor inexistente ali não muda a resposta. Conforme a versão,
            # o sqlglot representa a negação como exp.Not em volta do nó ou como negate=True nele.
            if isinstance(node.parent, exp.Not) or node.args.get("negate"):
                continue
            if isinstance(node, exp.In):
                coluna = _coluna_comparada(node.this)
                literais = [a for a in node.expressions or [] if isinstance(a, exp.Literal) and a.is_string]
                if coluna:
                    for lit in literais:
                        yield coluna, lit.this, False
                continue
            for lado, outro in ((node.this, node.expression), (node.expression, node.this)):
                coluna = _coluna_comparada(lado)
                if coluna and isinstance(outro, exp.Literal) and outro.is_string:
                    yield coluna, outro.this, not isinstance(node, exp.EQ)
                    break


def check_valores_inexistentes(sql: str, catalogo: dict, views: set[str], dialect: str = "sqlite") -> str | None:
    """Aponta filtros de texto cujo valor não existe no dados.db, com os valores reais mais próximos.

    Só olha colunas com vetores no índice (embed_columns). Comparação sem acento e sem caixa, como
    o LIKE do Adito; colunas agregadas com "; " passam se cada parte existir.
    """
    if not catalogo:
        return None
    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None
    # Só as views que a consulta lê: a mesma coluna tem valores diferentes em cada view
    # (campus 'Serra' na extensão, 'Campus Serra' nos projetos).
    lidas = {t.name.lower() for t in tree.find_all(exp.Table)}
    usadas = {v for v in views if v.lower() in lidas} or views
    problemas = []
    for coluna, literal, e_like in _literais_de_texto(tree):
        conhecidos: dict[str, str] = {}
        for (view, col), valores in catalogo.items():
            if col.lower() == coluna and view in usadas:
                conhecidos.update(valores)
        if not conhecidos or not literal.strip("% "):
            continue
        alvo = _norm_text(literal)
        if e_like:
            rx = _like_to_regex(alvo)
            existe = any(rx.match(v) for v in conhecidos)
        else:
            partes = [_norm_text(p) for p in literal.split("; ")]
            existe = alvo in conhecidos or all(p in conhecidos for p in partes)
        if existe:
            continue
        proximos = difflib.get_close_matches(alvo.strip("%"), list(conhecidos), n=3, cutoff=0.6)
        sugestao = ", ".join(f"'{conhecidos[p]}'" for p in proximos) or "nenhum parecido"
        problemas.append(f"'{literal}' não existe em {coluna} (valores próximos: {sugestao})")
    if not problemas:
        return None
    return (
        "Filtro com valor que não existe no banco: " + "; ".join(problemas)
        + ". Use o valor real mais próximo se ele corresponder à pergunta; se nenhum corresponder, mantenha o filtro."
    )


def _direct_tables(select_node: exp.Select, cte_names: set[str]) -> set[str]:
    """Tabelas reais referenciadas diretamente no FROM/JOIN de um SELECT (sem descer em subqueries)."""
    found: set[str] = set()
    from_clause = select_node.args.get("from_") or select_node.args.get("from")
    if from_clause is not None and isinstance(from_clause.this, exp.Table):
        name = (from_clause.this.name or "").lower()
        if name and name not in cte_names:
            found.add(name)
    for join in select_node.args.get("joins") or []:
        if isinstance(join.this, exp.Table):
            name = (join.this.name or "").lower()
            if name and name not in cte_names:
                found.add(name)
    return found


def _direct_where_predicates(select_node: exp.Select):
    """Itera nós EQ/Like/ILike/In do WHERE direto de um SELECT sem descer em subqueries."""
    where = select_node.args.get("where")
    if where is None:
        return
    stack = [where]
    while stack:
        node = stack.pop()
        if isinstance(node, (exp.Select, exp.Subquery)):
            continue
        if isinstance(node, (exp.EQ, exp.Like, exp.ILike, exp.In)):
            yield node
        for child in node.iter_expressions():
            stack.append(child)


def check_tipo_acao_projeto_guard(question: str, sql: str, dialect: str = "sqlite") -> str | None:
    """Impede filtro indevido `tipo_acao = 'Projeto'` em vfact_extensao_acao_resolved.

    Pelos conceitos do domínio, 'projetos' (solto) inclui todas as ações do SRC e 'projetos de extensão'
    filtra apenas natureza = 'Extensão'. O filtro tipo_acao = 'Projeto' só é válido quando:
    (a) o usuário pede explicitamente 'do tipo projeto' / 'tipo de ação', ou
    (b) trata-se da perna de 'projetos de pesquisa' (natureza = 'Pesquisa' AND tipo_acao = 'Projeto').
    """
    q_norm = _norm_text(question)
    if not q_norm or not re.search(r"\bprojetos?\b", q_norm):
        return None
    if _EXPLICIT_TIPO_PROJETO_RE.search(q_norm):
        return None

    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None

    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    for sel in tree.find_all(exp.Select):
        tables = _direct_tables(sel, cte_names)
        if "vfact_extensao_acao_resolved" not in tables:
            continue
        filters_tipo_projeto = False
        filters_natureza_pesquisa = False
        for pred in _direct_where_predicates(sel):
            if isinstance(pred.parent, exp.Not) or pred.args.get("negate"):
                continue
            if isinstance(pred, exp.In):
                col = _coluna_comparada(pred.this)
                vals = [_norm_text(a.this.strip("%")) for a in pred.expressions or [] if isinstance(a, exp.Literal) and a.is_string]
            else:
                col, vals = None, []
                for lado, outro in ((pred.this, pred.expression), (pred.expression, pred.this)):
                    c = _coluna_comparada(lado)
                    if c and isinstance(outro, exp.Literal) and outro.is_string:
                        col, vals = c, [_norm_text(outro.this.strip("%"))]
                        break
            if col == "tipo_acao" and "projeto" in vals and set(vals) == {"projeto"}:
                filters_tipo_projeto = True
            elif col == "natureza" and any("pesquisa" in v for v in vals):
                filters_natureza_pesquisa = True
        if filters_tipo_projeto and not filters_natureza_pesquisa:
            return (
                "Você filtrou tipo_acao = 'Projeto' em vfact_extensao_acao_resolved, mas o usuário não pediu "
                "'do tipo projeto'. Para 'projetos de extensão', filtre apenas natureza LIKE 'Extensão' "
                "(sem filtrar tipo_acao); para 'projetos' (solto), inclua todas as linhas de "
                "vfact_extensao_acao_resolved sem filtrar tipo_acao."
            )
    return None


def check_campus_wildcard_guard(sql: str, dialect: str = "sqlite") -> str | None:
    """Impede `campus LIKE '%Serra%'` nas 6 views de campus único (evita capturar 'Centro-Serrano')."""
    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None

    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    for sel in tree.find_all(exp.Select):
        tables = _direct_tables(sel, cte_names)
        if not (tables & _SINGLE_CAMPUS_VIEWS):
            continue
        if tables - _SINGLE_CAMPUS_VIEWS:
            continue
        for pred in _direct_where_predicates(sel):
            if not isinstance(pred, (exp.Like, exp.ILike)):
                continue
            if isinstance(pred.parent, exp.Not) or pred.args.get("negate"):
                continue
            col = _coluna_comparada(pred.this)
            lit = pred.expression
            if col == "campus" and isinstance(lit, exp.Literal) and lit.is_string:
                if "%" in lit.this and _norm_text(lit.this.strip("%")) == "serra":
                    return (
                        "Nas views de campus único (como projetos, bolsas, grupos CNPq, produções, currículos e "
                        "participações), use `campus LIKE 'Serra'` (sem '%') para não capturar 'Centro-Serrano'."
                    )
    return None


def _collect_union_branches(union_node: exp.Union) -> list[exp.Select]:
    branches: list[exp.Select] = []
    for side in (union_node.this, union_node.expression):
        while isinstance(side, exp.Subquery):
            side = side.this
        if isinstance(side, exp.Union):
            branches.extend(_collect_union_branches(side))
        elif isinstance(side, exp.Select):
            branches.append(side)
    return branches


def check_union_null_text_guard(sql: str, dialect: str = "sqlite") -> str | None:
    """Impede preencher colunas textuais com NULL literal em UNION/UNION ALL."""
    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None

    for union_node in tree.find_all(exp.Union):
        if isinstance(union_node.parent, exp.Union):
            continue
        branches = _collect_union_branches(union_node)
        if len(branches) < 2:
            continue
        width = min(len(b.expressions) for b in branches)
        for idx in range(width):
            has_null = False
            text_col_name: str | None = None
            for b in branches:
                proj = b.expressions[idx]
                inner = proj.this if isinstance(proj, exp.Alias) else proj
                alias_name = proj.alias if isinstance(proj, exp.Alias) else ""
                if isinstance(inner, exp.Null):
                    has_null = True
                elif isinstance(inner, exp.Literal) and inner.is_string:
                    text_col_name = text_col_name or alias_name or f"coluna {idx + 1}"
                elif isinstance(inner, exp.Column):
                    cname = (inner.name or "").lower()
                    if cname and not _NON_TEXT_COL_RE.search(cname):
                        text_col_name = text_col_name or alias_name or cname
            if has_null and text_col_name:
                return (
                    f"Em UNION/UNION ALL, não preencha a coluna textual '{text_col_name}' com NULL. "
                    "Use 'Não se aplica' quando a coluna não existir naquela view ou COALESCE(col, 'Não Informado')."
                )
    return None


def check_exposed_ids_guard(question: str, sql: str, dialect: str = "sqlite") -> str | None:
    """Impede expor colunas de ID/código no SELECT final quando o usuário não as solicitou."""
    q_norm = _norm_text(question)
    if q_norm and _EXPLICIT_ID_REQUEST_RE.search(q_norm):
        return None

    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None

    if isinstance(tree, exp.Union):
        top_selects = _collect_union_branches(tree)
    elif isinstance(tree, exp.Select):
        top_selects = [tree]
    else:
        return None

    exposed: list[str] = []
    for sel in top_selects:
        for proj in sel.expressions:
            inner = proj.this if isinstance(proj, exp.Alias) else proj
            if isinstance(inner, exp.Column):
                cname = (inner.name or "").lower()
                if cname.startswith(("id_", "codigo_")) or cname in _HIDDEN_ID_EXACT:
                    if cname not in exposed:
                        exposed.append(cname)
    if not exposed:
        return None
    cols_str = ", ".join(exposed)
    return (
        f"Não selecione colunas de identificador interno/da fonte no SELECT final ({cols_str}), pois o usuário "
        "não pediu IDs ou códigos. Use colunas id_* apenas em COUNT(DISTINCT ...), JOIN e GROUP BY."
    )


def check_set_operation_guard(sql: str, dialect: str = "sqlite") -> str | None:
    """Impede INTERSECT e EXCEPT gerados pelo bi_agent (mantendo-os liberados no Explorar dados)."""
    try:
        tree = sqlglot.parse_one(sql, read=dialect)
    except Exception:
        return None
    set_op = next(tree.find_all((exp.Intersect, exp.Except)), None)
    if set_op is not None:
        return (
            f"Operação '{set_op.key.upper()}' não é permitida. "
            "Reescreva usando CTE com INNER JOIN, IN ou NOT IN."
        )
    return None


def sql_validator(
    state: BiAgentState,
    dados_path: str | None,
    dialect: str,
    validate_sql: bool,
    max_attempts: int = 2,
) -> dict[str, object]:
    sql = state["generated_sql"]
    log_node_start("validator", f"contexto={state.get('contexto_id')!r}")
    log_panel("bi", "SQL em validação", sql)

    if not validate_sql:
        log_warning("bi", "Validação SQL desativada por configuração.")
        log_node_end("validator", "valid=True")
        return {"validation_result": {"valid": True, "error": None}}

    policy = read_policy_for(state.get("contexto_id"))
    if not policy.exposed_views:
        log_error("bi", "Sem contexto: nenhuma view exposta.")
        log_node_end("validator", "valid=False")
        return {"validation_result": {"valid": False, "error": "Nenhum contexto de dados selecionado."}}
    is_safe, error = validate_read_only_sql(
        sql,
        policy.exposed_views,
        dialect=dialect,
        sensitive_columns=policy.sensitive_columns,
    )
    if not is_safe:
        log_error("bi", f"Validação de segurança falhou: {error}")
        log_node_end("validator", "valid=False")
        return {"validation_result": {"valid": False, "error": error}}

    try:
        with connect_dados(policy, dados_path) as conn:
            conn.execute(f"EXPLAIN {sql}")
        log_success("bi", "SQL validado com EXPLAIN.")
    except Exception as exc:
        log_error("bi", f"Validação falhou no banco: {exc}")
        log_node_end("validator", "valid=False")
        return {"validation_result": {"valid": False, "error": f"Erro de Banco: {exc}"}}

    question = state.get("user_input", "")
    for check_name, err in (
        ("set operation guard", check_set_operation_guard(sql, dialect=dialect)),
        ("NULL guard", check_missing_null_guard(question, sql, dialect=dialect)),
        ("tipo_acao guard", check_tipo_acao_projeto_guard(question, sql, dialect=dialect)),
        ("campus wildcard guard", check_campus_wildcard_guard(sql, dialect=dialect)),
        ("UNION NULL text guard", check_union_null_text_guard(sql, dialect=dialect)),
    ):
        if err:
            log_warning("bi", f"Validação semântica ({check_name}) falhou: {err}")
            log_node_end("validator", "valid=False")
            return {"validation_result": {"valid": False, "error": err}}

    # Uma chance só para checagens heurísticas (IDs expostos e valores inexistentes), apenas
    # enquanto ainda houver tentativa de correção: evita descartar uma query válida na última tentativa.
    if not state.get("heuristics_checked") and state.get("correction_attempts", 0) < max_attempts:
        heuristic_errors: list[str] = []

        id_error = check_exposed_ids_guard(question, sql, dialect=dialect)
        if id_error:
            log_warning("bi", f"Validação semântica (IDs expostos) falhou: {id_error}")
            heuristic_errors.append(id_error)

        from analytics_index.valores import indice_valores

        indice = indice_valores()
        valor_error = check_valores_inexistentes(
            sql, indice.catalogo() if indice.disponivel else {}, set(policy.exposed_views), dialect=dialect
        )
        if valor_error:
            log_warning("bi", f"Validação de valores falhou: {valor_error}")
            heuristic_errors.append(valor_error)

        if heuristic_errors:
            log_node_end("validator", "valid=False")
            return {
                "validation_result": {"valid": False, "error": "\n".join(heuristic_errors)},
                "heuristics_checked": True,
            }

    log_node_end("validator", "valid=True")
    return {"validation_result": {"valid": True, "error": None}, "heuristics_checked": True}
