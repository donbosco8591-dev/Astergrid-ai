import re
from decimal import Decimal

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)


OPERATORS = {
    "greater than": ">",
    "more than": ">",
    "above": ">",
    "less than": "<",
    "below": "<",
    "under": "<",
    "equal to": "=",
    "at least": ">=",
    "at most": "<=",
    "greater than or equal to": ">=",
    "less than or equal to": "<=",
    "not equal to": "!="
}


def route_numeric_question(question, schema, df):

    text = question.strip().rstrip("?.!")

    operator_pattern = "|".join(
        re.escape(item)
        for item in sorted(
            OPERATORS, key=len, reverse=True
        )
    )

    match = re.fullmatch(
        r"how many (?:records|rows|orders) "
        r"have (.+?) (?:is )?"
        r"(" + operator_pattern + r") "
        r"(-?\d+(?:\.\d+)?)",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    requested = normalize_text(match.group(1))
    operator = OPERATORS[match.group(2).lower()]
    raw_value = match.group(3)

    if len(raw_value) > 30:
        return None

    value = format(Decimal(raw_value), "f")

    columns = [
        col for col in schema
        if normalize_text(col["name"]) == requested
        and is_numeric(col)
    ]

    if len(columns) != 1:
        return None

    column = quote_identifier(columns[0]["name"])

    return {
        "method": "deterministic",
        "operation": "count",
        "query": (
            "SELECT COUNT(*) AS Total_Records "
            "FROM dataset "
            f"WHERE {column} {operator} {value}"
        )
    }
