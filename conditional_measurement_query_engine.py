import re

from query_router import (
    quote_identifier,
    is_numeric,
    normalize_text
)

from advanced_query_engine import (
    make_route,
    sql_literal
)

from analytics_engine import detect_identifiers

from automatic_measurement_query_engine import (
    measurement_variations
)


def route_conditional_measurement(
    question, schema, df, meanings=None
):

    text = question.strip().rstrip("?.!").strip()

    match = re.fullmatch(
        r"(?:what is (?:the )?)?"
        r"(average|mean|total|sum|maximum|minimum|"
        r"highest|lowest|largest|smallest) "
        r"(?:of )?(.+?) (?:in|for) (.+)",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    operation = match.group(1).casefold()
    requested = normalize_text(match.group(2))
    category = match.group(3).strip()

    if not category or len(category) > 150:
        return None

    if re.search(
        r"\b(?:where|and|or|except|excluding|"
        r"greater than|less than|above|below)\b",
        category,
        re.IGNORECASE
    ):
        return None

    # Leave calendar periods to the date engine.
    if re.fullmatch(
        r"(?:[a-z]+\s+)?\d{4}",
        category,
        re.IGNORECASE
    ):
        return None

    if category.casefold() in {
        "days", "hours", "minutes", "seconds",
        "weeks", "months", "years"
    }:
        return None

    if meanings:
        aliases = {
            normalize_text(value)
            for value in meanings.values()
        }

        if requested in aliases:
            return None

    metrics = [
        col for col in schema
        if requested in measurement_variations(
            col["name"]
        )
    ]

    if not metrics:
        return None

    if len(metrics) != 1:
        raise ValueError(
            "Please clarify. Multiple measurement "
            "columns match your question."
        )

    metric = metrics[0]

    identifiers = set(detect_identifiers(df))

    if metric["name"] in identifiers:
        raise ValueError(
            "Please clarify. Select a measurement "
            "instead of an identifier."
        )

    if not is_numeric(metric):
        raise ValueError(
            "Please clarify. The requested measurement "
            "is not numeric."
        )

    matches = []

    for column in schema:

        name = column["name"]

        if name in identifiers:
            continue

        if column["type"].upper() != "TEXT":
            continue

        values = df[name].dropna().unique()

        for value in values:

            if not isinstance(value, str):
                continue

            if value.strip().casefold() == category.casefold():
                matches.append((name, value))

    if not matches:
        return None

    if len(matches) > 1:
        raise ValueError(
            "Please clarify. The requested category "
            "matches multiple columns or different "
            "spellings. Specify the exact column "
            "and category."
        )

    category_column, actual_value = matches[0]

    functions = {
        "average": "AVG",
        "mean": "AVG",
        "total": "SUM",
        "sum": "SUM",
        "maximum": "MAX",
        "highest": "MAX",
        "largest": "MAX",
        "minimum": "MIN",
        "lowest": "MIN",
        "smallest": "MIN"
    }

    function = functions[operation]

    metric_name = quote_identifier(metric["name"])
    filter_name = quote_identifier(category_column)

    condition = (
        f"{filter_name} = {sql_literal(actual_value)}"
    )

    return make_route(
        "conditional_aggregation",
        f"{function}({metric_name})",
        condition
    )
