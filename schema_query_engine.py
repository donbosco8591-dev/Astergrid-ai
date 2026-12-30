import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from advanced_query_engine import (
    numeric_filter,
    sql_literal,
    make_route
)


def resolve_column(name, schema, numeric=False):
    requested = normalize_text(name)

    matches = [
        col for col in schema
        if normalize_text(col["name"]) == requested
        and (not numeric or is_numeric(col))
    ]

    return matches[0] if len(matches) == 1 else None


def resolve_condition(text, schema, df):
    text = text.strip()

    numeric = numeric_filter(text, schema)

    if numeric:
        return numeric

    match = re.fullmatch(
        r"(.+?)\s+(?:is equal to|equal to|marked|is|=)\s+(.+)",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    column = resolve_column(match.group(1), schema)

    if column is None or is_numeric(column):
        return None

    value = match.group(2).strip()

    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        value = value[1:-1]

    name = column["name"]

    matches = [
        item for item in df[name].dropna().unique()
        if isinstance(item, str)
        and item.strip().casefold() == value.casefold()
    ]

    if len(matches) != 1:
        return None

    return (
        f"{quote_identifier(name)} = "
        f"{sql_literal(matches[0])}"
    )


def resolve_conditions(text, schema, df):
    single = resolve_condition(text, schema, df)

    if single:
        return single

    parts = re.split(
        r"\s+and\s+", text,
        flags=re.IGNORECASE
    )

    if not 2 <= len(parts) <= 5:
        return None

    conditions = [
        resolve_condition(part, schema, df)
        for part in parts
    ]

    if any(condition is None for condition in conditions):
        return None

    return " AND ".join(
        f"({condition})" for condition in conditions
    )


# Astergrid: schema-scoped count rules v1
# UCI Bank Marketing terms. Customers here means recorded observations.
# The two flags describe different products. Never match a loan by suffix.
_BANK_FIELDS = frozenset({
    "age", "job", "marital", "housing", "loan", "campaign",
    "pdays", "poutcome", "contact", "y",
})
_BANK_FLAGS = {
    "housing loan": "housing",
    "home loan": "housing",
    "personal loan": "loan",
}


def _ag_count_by_description(question, schema, df):
    from advanced_query_engine import make_route, sql_literal
    from query_router import is_numeric, normalize_text, quote_identifier

    text = " ".join(question.strip().rstrip("?.!").casefold().split())
    prefix = re.fullmatch(
        r"how many (?:(married|single|divorced|widowed|separated) )?"
        r"(customers|clients|rows|records) (.+)", text
    )
    if not prefix:
        return None
    status, subject, predicate = prefix.groups()
    age = re.fullmatch(
        r"(?:are )?(older than|younger than|over|under|at least|at most) "
        r"([0-9]{1,3})(?: years old)?", predicate
    )
    flag = re.fullmatch(
        r"(?:have|with|without) (?:a )?([a-z]+ loan|loan)"
        r"(?: (?:marked(?: as)?|is|equal to|=) (yes|no))?", predicate
    )
    if not age and not flag:
        return None

    columns = {}
    for col in schema:
        key = normalize_text(col["name"])
        columns.setdefault(key, []).append(col)
    bank = _BANK_FIELDS.issubset(columns)
    if not bank and (status or flag or "age" not in columns
                     or subject in {"customers", "clients"}):
        return None
    # Preserve explicit references to the physical column "loan".
    if (flag and not status and subject in {"records", "rows"}
            and predicate.startswith(("have loan ", "with loan ")) and flag.group(2)):
        return None

    def field(key):
        choices = columns.get(key, [])
        if len(choices) != 1:
            raise ValueError("Please specify one unambiguous column for " + key + ".")
        return choices[0]

    def category(key, value, *, binary=False):
        col = field(key)
        name = col["name"]
        if is_numeric(col):
            raise ValueError("Please specify the coding used for " + key + ".")
        values = df[name].dropna().unique()
        if any(not isinstance(v, str) for v in values):
            raise ValueError("Please check the categories in " + key + ".")
        if binary and any(v.strip().casefold() not in {"yes", "no", "unknown"}
                          for v in values):
            raise ValueError("Please specify a yes/no loan indicator.")
        matches = [v for v in values if v.strip().casefold() == value]
        if len(matches) != 1:
            raise ValueError("Check the exact category and column for " + key + ".")
        return f"{quote_identifier(name)} = {sql_literal(matches[0])}"

    if subject in {"customers", "clients"} and any(
        key.replace(" ", "") in {
            "id", "customerid", "clientid", "customerkey", "clientkey",
            "clientnumber", "customernumber", "customerno", "clientno"
        } for key in columns
    ):
        raise ValueError("Please specify whether to count records or distinct IDs.")

    conditions = []
    if status:
        conditions.append(category("marital", status))
    if age:
        relation, raw = age.groups()
        col = field("age")
        if not is_numeric(col):
            raise ValueError("Please specify a numeric age column.")
        op = {"older than": ">", "over": ">", "younger than": "<",
              "under": "<", "at least": ">=", "at most": "<="}[relation]
        conditions.append(f'{quote_identifier(col["name"])} {op} {int(raw)}')
    else:
        phrase, value = flag.groups()
        key = _BANK_FLAGS.get(phrase)
        if key is None:
            raise ValueError("Please specify housing loan or personal loan.")
        aliases = {label.replace(" ", "") for label, mapped in _BANK_FLAGS.items()
                   if mapped == key}
        compact = {name.replace(" ", "") for name in columns}
        if compact.intersection(aliases | {"has" + alias for alias in aliases}):
            raise ValueError("Several columns may describe this loan. Use an exact column name.")
        if predicate.startswith("without "):
            if value:
                raise ValueError("Please state the loan type and one yes/no value.")
            value = "no"
        conditions.append(category(key, value or "yes", binary=True))

    return make_route("count", "COUNT(*)", " AND ".join(conditions))


def route_schema_question(question, schema, df):
    described_count = _ag_count_by_description(question, schema, df)
    if described_count is not None:
        return described_count

    text = " ".join(
        question.strip().rstrip("?").split()
    )

    # Count all records
    if re.fullmatch(
        r"how many (?:rows|records) are in (?:this|the) dataset",
        text, re.IGNORECASE
    ):
        return make_route("count", "COUNT(*)")

    # Distinct categories
    match = re.fullmatch(
        r"how many (?:unique|distinct) (.+?)"
        r"(?: categories| values)? are there",
        text, re.IGNORECASE
    )

    if match:
        col = resolve_column(match.group(1), schema)

        if col:
            name = quote_identifier(col["name"])
            return make_route(
                "distinct_count",
                f"COUNT(DISTINCT {name})"
            )

    # Frequency ranking
    match = re.fullmatch(
        r"which (.+?)(?: category| value)? "
        r"occurs most frequently",
        text, re.IGNORECASE
    )

    if match:
        col = resolve_column(match.group(1), schema)

        if col:
            name = quote_identifier(col["name"])

            return {
                "method": "deterministic",
                "operation": "frequency_ranking",
                "query": (
                    f'SELECT {name}, COUNT(*) AS "Frequency" '
                    f'FROM dataset WHERE {name} IS NOT NULL '
                    f'GROUP BY {name} '
                    f'ORDER BY "Frequency" DESC, {name} ASC '
                    'LIMIT 1'
                ),
                "tie_policy": "first category in ascending order"
            }

    # Conditional count
    match = re.fullmatch(
        r"how many (?:records|rows) (?:have|where|with) (.+)",
        text, re.IGNORECASE
    )

    if match:
        condition = resolve_conditions(
            match.group(1), schema, df
        )

        if condition:
            return make_route(
                "conditional_count", "COUNT(*)", condition
            )

    # Conditional aggregation
    match = re.fullmatch(
        r"(?:what is the )?"
        r"(average|mean|total|sum|minimum|maximum) "
        r"(.+?) where (.+)",
        text, re.IGNORECASE
    )

    if match:
        functions = {
            "average": "AVG",
            "mean": "AVG",
            "total": "SUM",
            "sum": "SUM",
            "minimum": "MIN",
            "maximum": "MAX"
        }

        col = resolve_column(
            match.group(2), schema, numeric=True
        )

        condition = resolve_conditions(
            match.group(3), schema, df
        )

        if col and condition:
            function = functions[match.group(1).lower()]
            name = quote_identifier(col["name"])

            return make_route(
                "conditional_aggregation",
                f"{function}({name})",
                condition
            )

    # Conditional percentage
    match = re.fullmatch(
        r"(?:what is the |what )?"
        r"percentage of (?:all )?(?:records|rows) "
        r"(?:have|where|with) (.+)",
        text, re.IGNORECASE
    )

    if match:
        condition = resolve_conditions(
            match.group(1), schema, df
        )

        if condition:
            expression = (
                f"100.0 * SUM(CASE WHEN {condition} "
                "THEN 1 ELSE 0 END) "
                "/ NULLIF(COUNT(*), 0)"
            )

            return make_route(
                "conditional_percentage", expression
            )

    return None
