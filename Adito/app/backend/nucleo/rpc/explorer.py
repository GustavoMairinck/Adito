"""Catálogo e consultas locais das relações expostas pelos contextos (tela Explorar)."""
import logging
import math
import re
import sqlite3

from core.contexts import read_policy_for, visible_columns
from core.datastore import connect_dados
from core.db import to_db_id
from core.records import Contexto

from .errors import ApiError, bad_request, not_found
from .params import Choice, Field, Int, Str, Uuid, validate
from .registry import rpc
from .session import current

logger = logging.getLogger(__name__)

CATALOG = {"contexto_id": Uuid(required=True)}
ROWS = {
    **CATALOG,
    "table": Str(required=True, max_length=255, allow_blank=False),
    "search": Str(default="", max_length=200),
    "filter_column": Str(default=""),
    "filter_value": Str(default="", max_length=200),
    "sort": Str(default=""),
    "direction": Choice(choices=("asc", "desc"), default="asc"),
    "page": Int(min_value=1, default=1),
    "page_size": Choice(choices=(25, 50, 100), default=25),
}
FIELD = {
    "view": Str(required=True, max_length=255, allow_blank=False),
    "column": Str(default="", max_length=255),
    "label": Str(default="", max_length=120),
}
AGGREGATES = {
    "count": "COUNT({})", "count_distinct": "COUNT(DISTINCT {})", "sum": "SUM({})", "avg": "AVG({})",
    "min": "MIN({})", "max": "MAX({})", "median": "MEDIAN({})", "stddev": "STDDEV({})",
}
VALUE = {**FIELD, "agg": Choice(choices=tuple(AGGREGATES), required=True)}
FILTER = {
    **FIELD,
    "op": Choice(choices=("eq", "not_in", "contains", "not_contains", "between", "gt", "lt", "empty", "not_empty",
                          "includes", "period"), required=True),
    "value": Str(default="", max_length=200),
    "value2": Str(default="", max_length=200),
    # "é igual a" com vários valores marcados vira IN.
    "values": Field(default=[]),
    # Filtro padrão de uma tabela: vale só para a medida dessa tabela, não para as outras.
    "own": Field(default=False),
    # Período (op "period"): `values` são os anos de "years"; `value`/`value2`, o começo e o fim de "range".
    "period": Choice(choices=("this_year", "last_year", "last", "years", "range"), default="this_year"),
    "n": Int(min_value=1, default=1),
    "unit": Choice(choices=("day", "month", "year"), default="month"),
    # Com a coluna de fim, conta quem estava ativo no período, e não só quem começou nele.
    "end_column": Str(default="", max_length=255),
}
_YEAR = re.compile(r"^\d{4}$")
_DATE = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")
CHART = {
    **CATALOG,
    "x": Field(allow_null=True, default=None),
    "legend": Field(allow_null=True, default=None),
    "values": Field(required=True),
    "filters": Field(default=[]),
    "sort": Choice(choices=("value", "label"), default="value"),
}
LEGEND_MAX = 12
# Ligações fixas entre views (issue #153). Sem ligação, o cruzamento usa a coluna de mesmo nome
# nas duas views (dimensão compartilhada, ex.: campus).
_PESSOA = {
    "vfact_projeto_pesquisa_resolved": "id_pessoa_coordenador",
    "vfact_orientacao_bolsa_resolved": "id_pessoa_orientador",
    "vfact_producao_cientifica_resolved": "id_pessoa_autor",
    "vfact_grupo_pesquisa_membro_resolved": "id_pessoa_membro",
    "vfact_extensao_acao_resolved": "id_pessoa_coordenador",
    "vfact_extensao_participacao_resolved": "id_pessoa_participante",
    "vfact_extensao_equipe_execucao_resolved": "id_pessoa_membro",
}
_ACAO = ("vfact_extensao_acao_resolved", "vfact_extensao_participacao_resolved", "vfact_extensao_equipe_execucao_resolved")
LINKS = {
    ("vfact_projeto_pesquisa_resolved", "vfact_orientacao_bolsa_resolved"): ("id_projeto", "id_projeto"),
    **{(a, b): ("id_acao", "id_acao") for a in _ACAO for b in _ACAO if a != b},
    **{("vfact_pesquisador_curriculo_resolved", view): ("id_pessoa_pesquisador", key) for view, key in _PESSOA.items()},
}
SQL = {**CATALOG, "sql": Str(required=True, max_length=20000, allow_blank=False)}
SQL_MAX_ROWS = 1000
# A política tira o EXPLAIN do começo antes de validar; na aba SQL ele mostraria o plano e as tabelas internas.
_EXPLAIN = re.compile(r"^\s*(?:(?:--[^\n]*(?:\n|$)|/\*.*?\*/)\s*)*EXPLAIN\b", re.IGNORECASE | re.DOTALL)


def _contexto(params) -> Contexto:
    _, tenant = current()
    contexto = Contexto.first(
        "id = ? AND tenant_id = ? AND is_active = 1",
        [to_db_id(params["contexto_id"]), to_db_id(tenant.id) if tenant else None],
    )
    if contexto is None:
        raise not_found("Contexto")
    return contexto


def _quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def _kind(view):
    if view.get("kind") in {"fact", "dimension", "entity"}:
        return view["kind"]
    name = re.sub(r"^(?:vw_|v_|v(?=fact|fato))", "", view["name"].lower())
    if name.startswith(("fact", "fato")):
        return "fact"
    if name.startswith(("dim_", "dimensao_")):
        return "dimension"
    return "entity"


def _unavailable():
    return ApiError(503, {
        "detail": "Não foi possível ler os dados. Verifique o dados.db e recarregue os contextos em Configurações → Contextos de dados.",
    })


@rpc("explorer.tables")
def tables(params):
    contexto = _contexto(validate(CATALOG, params))
    catalog = []
    try:
        for view in contexto.views:
            columns = visible_columns(contexto, view["name"])
            catalog.append({
                "name": view["name"],
                "label": view.get("label") or view["name"],
                "description": view.get("description", ""),
                "kind": _kind(view),
                "columns": [{"name": name, "type": kind} for name, kind in columns],
                "available": bool(columns),
            })
    except (FileNotFoundError, sqlite3.Error):
        logger.exception("Falha ao ler o catálogo do contexto %s", contexto.id)
        raise _unavailable() from None
    names = {table["name"] for table in catalog}
    # Pares de views ligados por chave, para o construtor de gráficos mostrar o que cruza com o quê.
    links = sorted({tuple(sorted(pair)) for pair in LINKS if set(pair) <= names})
    return {"tables": catalog, "links": [list(pair) for pair in links]}


VALUES = {**CATALOG, "view": FIELD["view"], "column": Str(required=True, max_length=255, allow_blank=False)}


@rpc("explorer.values")
def column_values(params):
    """Valores mais frequentes de uma coluna (até 100), para o filtro e os exemplos do construtor."""
    params = validate(VALUES, params)
    contexto = _contexto(params)
    if contexto.view_config(params["view"]) is None:
        raise ApiError(404, {"detail": "Tabela indisponível neste contexto."})
    try:
        if params["column"] not in [name for name, _ in visible_columns(contexto, params["view"])]:
            raise bad_request({"column": "Selecione uma coluna disponível."})
        column, source = _quote(params["column"]), _quote(params["view"])
        multi = params["column"] in contexto.view_config(params["view"]).get("multi_valor_columns", [])
        with connect_dados(read_policy_for(contexto)) as conn:
            rows = conn.execute(
                f"SELECT {column} AS value, COUNT(*) AS count FROM {source} "
                f"WHERE {column} IS NOT NULL AND CAST({column} AS TEXT) <> '' "
                f"GROUP BY {column} ORDER BY COUNT(*) DESC, {column}{'' if multi else ' LIMIT 100'}"
            ).fetchall()
    except (FileNotFoundError, PermissionError, sqlite3.Error):
        logger.exception("Falha ao ler os valores de %s.%s", params["view"], params["column"])
        raise _unavailable() from None
    if not multi:
        return {"values": [_record(row) for row in rows], "multi": False}
    # Coluna multivalor: cada valor separado, para o filtro "inclui" marcar Serra e achar "Serra; Vitória".
    counts = {}
    for row in rows:
        for part in str(row[0]).split(";"):
            if part.strip():
                counts[part.strip()] = counts.get(part.strip(), 0) + row[1]
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:100]
    return {"values": [{"value": value, "count": count} for value, count in ranked], "multi": True}


@rpc("explorer.rows")
def rows(params):
    params = validate(ROWS, params)
    contexto = _contexto(params)
    view = contexto.view_config(params["table"])
    if view is None:
        raise ApiError(404, {"detail": "Tabela indisponível neste contexto."})

    try:
        columns = [name for name, _ in visible_columns(contexto, view["name"])]
        if not columns:
            raise bad_request({"detail": "Esta tabela não possui colunas disponíveis para consulta."})
        for key in ("sort", "filter_column"):
            if params[key] and params[key] not in columns:
                raise bad_request({key: "Selecione uma coluna disponível."})
        if params["filter_value"] and not params["filter_column"]:
            raise bad_request({"filter_column": "Selecione a coluna do filtro."})

        clauses, values = [], []
        if params["search"]:
            # A busca trata %, _ e ! como texto literal (LIKE com custom_like é case e acento-insensível).
            search = params["search"].replace("!", "!!").replace("%", "!%").replace("_", "!_")
            clauses.append("(" + " OR ".join(
                f"CAST({_quote(column)} AS TEXT) LIKE ? ESCAPE '!'" for column in columns
            ) + ")")
            values.extend([f"%{search}%"] * len(columns))
        if params["filter_column"] and params["filter_value"]:
            clauses.append(f'CAST({_quote(params["filter_column"])} AS TEXT) = ?')
            values.append(params["filter_value"])

        source = _quote(view["name"])
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        sort = params["sort"] or columns[0]
        null_order = "NULLS FIRST" if params["direction"] == "asc" else "NULLS LAST"
        order = ", ".join([
            f'{_quote(sort)} {params["direction"].upper()} {null_order}',
            *[f"{_quote(column)} ASC {null_order}" for column in columns if column != sort],
        ])
        page_size = int(params["page_size"])
        # O SQL usa apenas a relação e as colunas já validadas no contexto.
        # Os valores fornecidos pelo usuário são parâmetros da consulta.
        with connect_dados(read_policy_for(contexto)) as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM {source}{where}", values).fetchone()[0]
            page = min(params["page"], max(1, (total + page_size - 1) // page_size))
            records = conn.execute(
                f'SELECT {", ".join(map(_quote, columns))} FROM {source}{where} '
                f"ORDER BY {order} LIMIT ? OFFSET ?",
                [*values, page_size, (page - 1) * page_size],
            ).fetchall()
        return {
            "rows": [_record(record) for record in records],
            "total": total, "page": page, "page_size": page_size,
        }
    except (FileNotFoundError, PermissionError, sqlite3.Error):
        logger.exception("Falha ao consultar a relação %s do contexto %s", view["name"], contexto.id)
        raise _unavailable() from None


def _link(base, other):
    if (base, other) in LINKS:
        return LINKS[(base, other)]
    if (other, base) in LINKS:
        return LINKS[(other, base)][::-1]
    return None


def _literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return repr(value)
    return "'" + str(value).replace("'", "''") + "'"


def _number(value):
    """O valor como número finito, ou None ("inf" e "nan" passam no float, mas não são números de SQL)."""
    try:
        return int(value)
    except ValueError:
        try:
            number = float(value)
        except ValueError:
            return None
        return number if math.isfinite(number) else None


def _number_or_text(value):
    number = _number(value)
    return _literal(value if number is None else number)


def _like(term):
    return term.replace("!", "!!").replace("%", "!%").replace("_", "!_")


def _period_bounds(item):
    """Os intervalos [começo, fim] do período, como expressões de data do SQLite."""
    if item["period"] == "this_year":
        return [("date('now', 'start of year')", "date('now', 'start of year', '+1 year', '-1 day')")]
    if item["period"] == "last_year":
        return [("date('now', 'start of year', '-1 year')", "date('now', 'start of year', '-1 day')")]
    if item["period"] == "last":
        # "Últimos 5 anos" é o ano atual e os 4 anteriores; dias e meses contam para trás a partir de hoje.
        start = f"date('now', 'start of year', '-{item['n'] - 1} years')" if item["unit"] == "year" \
            else f"date('now', '-{item['n']} {item['unit']}s')"
        return [(start, "date('now')")]
    if item["period"] == "years":
        return [(f"'{year}-01-01'", f"'{year}-12-31'") for year in item["values"]]
    start = item["value"] if len(item["value"]) == 10 else item["value"] + "-01"
    end = _literal(item["value2"]) if len(item["value2"]) == 10 else f"date('{item['value2']}-01', '+1 month', '-1 day')"
    return [(_literal(start), end)]


def _period(item, expr, end_expr):
    # Coluna ano_* guarda o número do ano; as outras, a data em texto ISO (com ou sem hora).
    if item["column"].startswith("ano"):
        as_date = lambda e: f"CAST({e} AS INTEGER)"  # noqa: E731
        bound = lambda b: f"CAST(strftime('%Y', {b}) AS INTEGER)"  # noqa: E731
    else:
        as_date = lambda e: f"date({e})"  # noqa: E731
        bound = lambda b: b  # noqa: E731
    parts = []
    for start, end in _period_bounds(item):
        if end_expr:
            parts.append(f"({as_date(expr)} <= {bound(end)} AND ({end_expr} IS NULL OR CAST({end_expr} AS TEXT) = ''"
                         f" OR {as_date(end_expr)} >= {bound(start)}))")
        else:
            parts.append(f"{as_date(expr)} BETWEEN {bound(start)} AND {bound(end)}")
    return "(" + " OR ".join(parts) + ")"


def _condition(item, expr, end_expr=None):
    """O teste do filtro sobre a expressão da coluna."""
    if item["op"] in ("eq", "not_in"):
        texts = item["values"] or [item["value"]]
        # REAL inteiro vira '400.0' no CAST; comparar também como número acha o 400 marcado.
        numbers = [number for number in map(_number, texts) if number is not None]
        condition = f"CAST({expr} AS TEXT) IN ({', '.join(map(_literal, texts))})"
        if numbers:
            condition = f"({condition} OR {expr} IN ({', '.join(map(_literal, numbers))}))"
        return condition if item["op"] == "eq" else f"({expr} IS NULL OR NOT {condition})"
    if item["op"] in ("contains", "not_contains"):
        condition = f"{expr} LIKE {_literal('%' + _like(item['value']) + '%')} ESCAPE '!'"
        return condition if item["op"] == "contains" else f"({expr} IS NULL OR NOT {condition})"
    if item["op"] == "includes":
        # Coluna multivalor ("Serra; Vitória"): procura o valor inteiro entre os separadores.
        # Tira os espaços em volta do ";" como o `strip()` de `column_values`.
        # shortcut: junta no máximo 4 espaços seguidos; se aparecerem mais, normalizar no ETL.
        text = f"REPLACE(REPLACE(CAST({expr} AS TEXT), '  ', ' '), '  ', ' ')"
        cell = f"(';' || TRIM(REPLACE(REPLACE({text}, ' ;', ';'), '; ', ';')) || ';')"
        return "(" + " OR ".join(f"{cell} LIKE {_literal('%;' + _like(value) + ';%')} ESCAPE '!'"
                                 for value in item["values"] or [item["value"]]) + ")"
    if item["op"] == "between":
        return f"{expr} BETWEEN {_number_or_text(item['value'])} AND {_number_or_text(item['value2'])}"
    if item["op"] in ("gt", "lt"):
        return f"{expr} {'>' if item['op'] == 'gt' else '<'} {_number_or_text(item['value'])}"
    if item["op"] == "period":
        return _period(item, expr, end_expr)
    empty = f"({expr} IS NULL OR CAST({expr} AS TEXT) = '')"
    return empty if item["op"] == "empty" else f"NOT {empty}"


def _chart_spec(params):
    """Valida os campos do gráfico; cada um aponta para uma view e uma coluna."""
    def fields(field_spec, items):
        return [validate(field_spec, item if isinstance(item, dict) else {}) for item in items]

    if not isinstance(params["values"], list) or not params["values"] or len(params["values"]) > 8:
        raise bad_request({"values": "Escolha de 1 a 8 valores."})
    if not isinstance(params["filters"], list) or len(params["filters"]) > 20:
        raise bad_request({"filters": "Use no máximo 20 filtros."})
    for item in params["filters"]:
        values = item.get("values", []) if isinstance(item, dict) else []
        if not isinstance(values, list) or len(values) > 100 or any(
            not isinstance(value, (str, int, float)) or len(str(value)) > 200 for value in values
        ):
            raise bad_request({"filters": "Marque no máximo 100 valores."})
        if isinstance(item, dict):
            item["values"] = [str(value) for value in values]
            item["own"] = item.get("own") is True
    spec = {
        "x": fields(FIELD, [params["x"]])[0] if params["x"] else None,
        "legend": fields(FIELD, [params["legend"]])[0] if params["legend"] else None,
        "values": fields(VALUE, params["values"]),
        "filters": fields(FILTER, params["filters"]),
    }
    for item in spec["filters"]:
        if item["op"] != "period":
            continue
        if item["n"] > 120:
            raise bad_request({"filters": "Use no máximo 120 dias, meses ou anos."})
        if item["period"] == "years" and not (item["values"] and all(_YEAR.match(year) for year in item["values"])):
            raise bad_request({"filters": "Escolha os anos com quatro dígitos."})
        if item["period"] == "range" and not (_DATE.match(item["value"]) and _DATE.match(item["value2"])):
            raise bad_request({"filters": "Use datas no formato AAAA-MM-DD ou AAAA-MM."})
    if spec["legend"] and len(spec["values"]) > 1:
        raise bad_request({"legend": "Para separar por cor, use um valor só."})
    if spec["legend"] and not spec["x"]:
        raise bad_request({"legend": "Escolha antes o agrupamento."})
    return spec


def _chart_sql(contexto, spec, sort, legend_values=None):
    """Monta o SELECT do gráfico: uma subconsulta por valor, juntadas por UNION ALL e giradas em colunas."""
    columns = {}

    def check(field, need_column=True):
        view = contexto.view_config(field["view"])
        if view is None:
            raise bad_request({"detail": "Tabela indisponível neste contexto."})
        if field["view"] not in columns:
            columns[field["view"]] = {name for name, _ in visible_columns(contexto, field["view"])}
        if (need_column or field["column"]) and field["column"] not in columns[field["view"]]:
            raise bad_request({"detail": f'Coluna "{field["column"]}" indisponível.'})
        if field.get("end_column") and field["end_column"] not in columns[field["view"]]:
            raise bad_request({"detail": f'Coluna "{field["end_column"]}" indisponível.'})

    for field in [spec["x"], spec["legend"], *spec["filters"]]:
        if field:
            check(field)
    for value in spec["values"]:
        check(value, need_column=value["agg"] != "count")

    subqueries = []
    for index, value in enumerate(spec["values"]):
        base, joins = value["view"], {}

        def ref(field):
            if field["view"] == base:
                return f'b.{_quote(field["column"])}'
            link = _link(base, field["view"])
            if link:
                alias = joins.setdefault(field["view"], f"j{len(joins)}")
                return f"{alias}.{_quote(field['column'])}"
            if field["column"] in columns[base]:
                return f'b.{_quote(field["column"])}'
            raise bad_request({"detail": f'Não dá para cruzar "{field["column"]}" de {field["view"]} com {base}: '
                                         "as tabelas não se ligam e a coluna não existe nas duas."})

        x = ref(spec["x"]) if spec["x"] else "NULL"
        legend = ref(spec["legend"]) if spec["legend"] else "NULL"
        where = []
        for item in spec["filters"]:
            if item["own"] and item["view"] != base:
                continue
            link = item["view"] != base and item["view"] not in joins and _link(base, item["view"])
            if link:
                # Filtro em tabela ligada vira EXISTS: o JOIN repetiria a linha base uma vez por linha ligada.
                # Se a tabela já está no JOIN (eixo X ou legenda), o filtro vai na própria coluna dela, senão o eixo mostraria os outros valores.
                where.append(f"EXISTS (SELECT 1 FROM {_quote(item['view'])} AS f WHERE f.{_quote(link[1])} = b.{_quote(link[0])}"
                             f" AND {_condition(item, 'f.' + _quote(item['column']), item['end_column'] and 'f.' + _quote(item['end_column']))})")
            else:
                expr = ref(item)
                # shortcut: a coluna de fim usa o mesmo alias da de início; numa dimensão compartilhada ela precisa existir na base.
                end = item["end_column"] and expr[: -len(_quote(item["column"]))] + _quote(item["end_column"])
                if end and item["view"] != base and item["view"] not in joins and item["end_column"] not in columns[base]:
                    raise bad_request({"detail": f'Coluna "{item["end_column"]}" indisponível em {base}.'})
                where.append(_condition(item, expr, end))
        join_sql = "".join(
            f' LEFT JOIN {_quote(view)} AS {alias} ON b.{_quote(_link(base, view)[0])} = {alias}.{_quote(_link(base, view)[1])}'
            for view, alias in joins.items()
        )
        where_sql = " WHERE " + " AND ".join(where) if where else ""
        column = f'b.{_quote(value["column"])}' if value["column"] else None
        if joins:
            # Agrupar por coluna de tabela ligada (1:N) repete a linha base; o DISTINCT deixa cada linha base uma vez por grupo.
            # shortcut: duas linhas base iguais em todas as colunas visíveis contam uma vez; trocar por uma chave da view se surgir.
            grain = ", ".join(f"b.{_quote(name)}" for name in sorted(columns[base]))
            inner = f"SELECT DISTINCT {grain}, {x} AS __x, {legend} AS __l{', ' + column + ' AS __c' if column else ''}" \
                    f" FROM {_quote(base)} AS b{join_sql}{where_sql}"
            measure = AGGREGATES[value["agg"]].format("__c" if column else "*")
            subqueries.append(f"SELECT {index} AS m, __x AS x, __l AS l, {measure} AS v FROM ({inner}) GROUP BY __x, __l")
        else:
            measure = AGGREGATES[value["agg"]].format(column or "*")
            subqueries.append(f"SELECT {index} AS m, {x} AS x, {legend} AS l, {measure} AS v FROM {_quote(base)} AS b{where_sql} GROUP BY x, l")

    source = " UNION ALL ".join(subqueries)
    if legend_values is None and spec["legend"]:
        return f"SELECT l FROM ({source}) GROUP BY l ORDER BY SUM(v) DESC LIMIT {LEGEND_MAX + 1}"  # um a mais, para avisar do corte
    if spec["legend"]:
        series = [("l IS NULL" if item is None else f"l = {_literal(item)}", "Sem valor" if item is None else str(item))
                  for item in legend_values]
    else:
        series = [(f"m = {index}", value["label"] or value["column"] or "Registros")
                  for index, value in enumerate(spec["values"])]
    # Nome repetido some no resultado (vira chave de dicionário); o segundo ganha um número.
    labels = [spec["x"]["label"] or spec["x"]["column"]] if spec["x"] else []
    selects, cells = [], []
    for index, (condition, label) in enumerate(series):
        name, number = label, 1
        while name in labels:
            number += 1
            name = f"{label} ({number})"
        labels.append(name)
        cell = f"MAX(CASE WHEN {condition} THEN v END)"
        # Sem agrupamento e sem linhas, a contagem é 0 (e não vazio), como no cartão de número.
        if not spec["x"] and spec["values"][index]["agg"].startswith("count"):
            cell = f"COALESCE({cell}, 0)"
        selects.append(f"{cell} AS {_quote(name)}")
        cells.append(f"COALESCE({cell}, 0)")
    if not spec["x"]:
        return f"SELECT {', '.join(selects)} FROM ({source})"
    # "Maior valor" soma as séries: um grupo forte só na segunda série não cai para o fim.
    order = "1" if sort == "label" else f"{' + '.join(cells)} DESC, 1"
    return f"SELECT COALESCE(x, 'Sem valor') AS {_quote(labels[0])}, {', '.join(selects)} FROM ({source}) GROUP BY x ORDER BY {order}"


@rpc("explorer.chart")
def chart(params):
    """Gráfico montado no Explorar: agrupar por, valores com agregação, separar por cor e filtros."""
    params = validate(CHART, params)
    contexto = _contexto(params)
    spec = _chart_spec(params)
    try:
        with connect_dados(read_policy_for(contexto)) as conn:
            legend_values, legend_truncated = None, False
            if spec["legend"]:
                legend_values = [row[0] for row in conn.execute(_chart_sql(contexto, spec, params["sort"])).fetchall()]
                if not legend_values:
                    return {"columns": [], "rows": [], "truncated": False, "legend_truncated": False, "sql": ""}
                legend_truncated = len(legend_values) > LEGEND_MAX
                legend_values = legend_values[:LEGEND_MAX]
            sql = _chart_sql(contexto, spec, params["sort"], legend_values)
            cursor = conn.execute(sql)
            columns = [d[0] for d in cursor.description or []]
            fetched = cursor.fetchmany(SQL_MAX_ROWS + 1)
    except (FileNotFoundError, PermissionError, sqlite3.Error):
        logger.exception("Falha ao montar o gráfico do contexto %s", contexto.id)
        raise _unavailable() from None
    return {
        "columns": columns,
        "rows": [_record(row) for row in fetched[:SQL_MAX_ROWS]],
        "truncated": len(fetched) > SQL_MAX_ROWS,
        "legend_truncated": legend_truncated,
        "sql": sql,
    }


def _record(row):
    return {
        key: "0x" + bytes(value).hex() if isinstance(value, (bytes, bytearray, memoryview)) else value
        for key, value in dict(row).items()
    }


@rpc("explorer.sql")
def run_sql(params):
    """Roda um SELECT escrito pelo usuário. A política do contexto barra escrita, outras tabelas e colunas sensíveis."""
    params = validate(SQL, params)
    contexto = _contexto(params)
    sql = params["sql"].strip().rstrip(";")
    if _EXPLAIN.match(sql):
        raise bad_request({"detail": "A aba SQL aceita somente SELECT; EXPLAIN não é permitido."})
    try:
        with connect_dados(read_policy_for(contexto)) as conn:
            cursor = conn.execute(sql)
            columns = [d[0] for d in cursor.description or []]
            fetched = cursor.fetchmany(SQL_MAX_ROWS + 1)
    except FileNotFoundError:
        raise _unavailable() from None
    except PermissionError as exc:
        # O sqlglot sublinha o trecho com códigos de cor do terminal; a tela mostra texto puro.
        raise bad_request({"detail": re.sub(r"\x1b\[[0-9;]*m", "", str(exc))}) from None
    except sqlite3.Error as exc:
        raise bad_request({"detail": f"Erro na consulta: {exc}"}) from None
    return {
        "columns": columns,
        "rows": [_record(row) for row in fetched[:SQL_MAX_ROWS]],
        "truncated": len(fetched) > SQL_MAX_ROWS,
        "sql": sql,
    }
