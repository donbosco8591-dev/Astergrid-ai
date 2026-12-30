import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)


def resolve_numeric_column(name, schema):

    requested = normalize_text(name)

    matches = [
        col for col in schema
        if normalize_text(col["name"]) == requested
        and is_numeric(col)
    ]

    if len(matches) != 1:
        return None

    return quote_identifier(matches[0]["name"])


def route_math_question(question, schema, df):

    text = normalize_text(question).rstrip("?.!")

    range_match = re.fullmatch(
        r"(?:what is the )?difference between "
        r"(?:the )?(?:maximum|highest) and "
        r"(?:the )?(?:minimum|lowest) (.+)",
        text
    )

    if range_match:

        column = resolve_numeric_column(
            range_match.group(1), schema
        )

        if column is None:
            return None

        return {
            "method": "deterministic",
            "operation": "range",
            "query": (
                f"SELECT MAX({column}) - MIN({column}) "
                "AS Result FROM dataset"
            )
        }

    ratio_match = re.fullmatch(
        r"(?:what is the )?total (.+?) "
        r"divided by (?:the )?total (.+)",
        text
    )

    if ratio_match:

        numerator = resolve_numeric_column(
            ratio_match.group(1), schema
        )

        denominator = resolve_numeric_column(
            ratio_match.group(2), schema
        )

        if numerator is None or denominator is None:
            return None

        return {
            "method": "deterministic",
            "operation": "ratio",
            "query": (
                f"SELECT 1.0 * SUM({numerator}) / "
                f"NULLIF(SUM({denominator}), 0) "
                "AS Result FROM dataset"
            )
        }

    return None
