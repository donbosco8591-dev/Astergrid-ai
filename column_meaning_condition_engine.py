import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from column_meaning_engine import validate_meanings
from advanced_query_engine import make_route, sql_literal


def route_meaning_condition(question, schema, df, meanings):

    if not meanings:
        return None

    meanings = validate_meanings(
        meanings,
        [column["name"] for column in schema]
    )

    aliases = {
        normalize_text(meaning): name
        for name, meaning in meanings.items()
    }

    text = question.strip().rstrip("?.!")

    used_alias = False

    def clarify():
        raise ValueError(
            "Please clarify. Use one valid column, "
            "comparison operator and filter value."
        )

    def resolve(term):
        nonlocal used_alias

        key = normalize_text(term)

        if key in aliases:
            used_alias = True
            matches = [
                col for col in schema
                if col["name"] == aliases[key]
            ]
        else:
            matches = [
                col for col in schema
                if normalize_text(col["name"]) == key
            ]

        return matches[0] if len(matches) == 1 else None

    count = re.fullmatch(
        r"how many (?:records|rows) "
        r"(?:have|where|with) (.+)",
        text, re.I
    )

    percentage = re.fullmatch(
        r"(?:what is the |what )?"
        r"percentage of (?:all )?(?:records|rows) "
        r"(?:have|where|with) (.+)",
        text, re.I
    )

    aggregate = re.fullmatch(
        r"(?:what is the )?"
        r"(average|mean|total|sum|minimum|maximum) "
        r"(.+?) where (.+)",
        text, re.I
    )

    metric = None

    if count:
        condition_text = count.group(1)

    elif percentage:
        condition_text = percentage.group(1)

    elif aggregate:
        metric = resolve(aggregate.group(2))
        condition_text = aggregate.group(3)

    else:
        return None

    operators = {
        "greater than or equal to": ">=",
        "less than or equal to": "<=",
        "greater than": ">",
        "less than": "<",
        "at least": ">=",
        "at most": "<=",
        "not equal to": "!=",
        "is equal to": "=",
        "equal to": "=",
        "marked": "=",
        "is": "=",
        "=": "="
    }

    pattern = "|".join(
        re.escape(op)
        for op in sorted(operators, key=len, reverse=True)
    )

    candidates = []

    for match in re.finditer(
        rf"\s+({pattern})\s+",
        condition_text, re.I
    ):
        term = condition_text[:match.start()].strip()
        value = condition_text[match.end():].strip()

        if not term or not value:
            continue

        key = normalize_text(term)

        if key in aliases or any(
            normalize_text(col["name"]) == key
            for col in schema
        ):
            candidates.append(
                (term, match.group(1).lower(), value)
            )

    if len(candidates) != 1:
        if used_alias or any(
            normalize_text(term) in aliases
            for term, _, _ in candidates
        ):
            clarify()
        return None

    term, operator, value = candidates[0]
    column = resolve(term)

    if not used_alias:
        return None

    if column is None:
        clarify()

    name = column["name"]
    identifier = quote_identifier(name)
    sql_operator = operators[operator]

    if is_numeric(column):

        if value.casefold() == "zero":
            value = "0"

        if not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,30})?",
            value
        ):
            clarify()

        condition = (
            f"{identifier} {sql_operator} {value}"
        )

    else:

        if sql_operator != "=":
            clarify()

        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in ("'", '"')
        ):
            value = value[1:-1]

        matches = [
            item for item in df[name].dropna().unique()
            if isinstance(item, str)
            and item.strip().casefold() == value.casefold()
        ]

        if len(matches) != 1:
            clarify()

        condition = (
            f"{identifier} = {sql_literal(matches[0])}"
        )

    if count:
        return make_route(
            "conditional_count", "COUNT(*)", condition
        )

    if percentage:
        expression = (
            f"100.0 * SUM(CASE WHEN {condition} "
            "THEN 1 ELSE 0 END) "
            "/ NULLIF(COUNT(*), 0)"
        )

        return make_route(
            "conditional_percentage", expression
        )

    if metric is None or not is_numeric(metric):
        clarify()

    functions = {
        "average": "AVG",
        "mean": "AVG",
        "total": "SUM",
        "sum": "SUM",
        "minimum": "MIN",
        "maximum": "MAX"
    }

    function = functions[aggregate.group(1).lower()]
    target = quote_identifier(metric["name"])

    return make_route(
        "conditional_aggregation",
        f"{function}({target})",
        condition
    )
