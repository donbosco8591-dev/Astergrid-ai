import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from advanced_query_engine import (
    make_route,
    sql_literal
)

from automatic_measurement_query_engine import (
    measurement_name
)

from analytics_engine import detect_identifiers


def route_natural_percentage(
    question, schema, df, meanings=None
):

    text = question.strip().rstrip("?.!").strip()

    match = re.fullmatch(
        r"(?:what |what is the |show me the |"
        r"calculate the )?"
        r"(?:percentage|percent) of "
        r"(?:all )?(?:records|rows) "
        r"(?:have|with|where) (.+)",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    condition = match.group(1).strip()

    # Preserve existing explicit condition routing.
    if re.search(
        r"\b(?:is|equal to|marked|greater than|"
        r"less than|above|below|and|or|except|"
        r"excluding|not)\b|[=<>]",
        condition,
        re.IGNORECASE
    ):
        return None

    identifiers = set(detect_identifiers(df))

    aliases = {
        normalize_text(value)
        for value in (meanings or {}).values()
    }

    candidates = []

    for column in schema:

        name = column["name"]

        if name in identifiers or is_numeric(column):
            continue

        if column["type"].upper() != "TEXT":
            continue

        variants = {
            normalize_text(name),
            measurement_name(name)
        }

        for variant in variants:

            if not variant:
                continue

            prefix = re.fullmatch(
                re.escape(variant) + r"\s+(.+)",
                condition,
                re.IGNORECASE
            )

            if not prefix:
                continue

            if variant in aliases:
                return None

            requested = prefix.group(1).strip()

            if (
                len(requested) >= 2
                and requested[0] == requested[-1]
                and requested[0] in ("'", '"')
            ):
                requested = requested[1:-1]

            if not requested:
                return None

            values = df[name].dropna().unique()

            matches = [
                value for value in values
                if isinstance(value, str)
                and value.strip().casefold()
                == requested.casefold()
            ]

            if len(matches) > 1:
                raise ValueError(
                    "Please clarify. Multiple category "
                    "spellings match your question."
                )

            if len(matches) == 1:
                candidates.append((name, matches[0]))

    candidates = list(dict.fromkeys(candidates))

    if not candidates:
        return None

    if len(candidates) != 1:
        raise ValueError(
            "Please clarify. Multiple category columns "
            "match your question."
        )

    name, value = candidates[0]

    identifier = quote_identifier(name)

    condition_sql = (
        f"{identifier} = {sql_literal(value)}"
    )

    expression = (
        f"100.0 * SUM(CASE WHEN {condition_sql} "
        "THEN 1 ELSE 0 END) "
        "/ NULLIF(COUNT(*), 0)"
    )

    return make_route(
        "conditional_percentage",
        expression
    )
