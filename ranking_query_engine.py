import re
import pandas as pd

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)


def route_ranking_question(question, schema, df):

    text = question.strip().rstrip("?.!")

    match = re.fullmatch(
        r"which (.+?) has the "
        r"(highest|lowest) "
        r"(total|average) (.+?)"
        r"(?:[?.!]\s*return (.+?))?",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    category_name = normalize_text(match.group(1))
    direction = match.group(2).lower()
    aggregation = match.group(3).lower()
    metric_name = normalize_text(match.group(4))

    requested_output = match.group(5)

    if requested_output is not None:

        expected_output = (
            f"{category_name} and "
            f"{aggregation} {metric_name}"
        )

        if normalize_text(requested_output) != expected_output:
            return None


    categories = [
        col for col in schema
        if normalize_text(col["name"]) == category_name
        and not is_numeric(col)
    ]

    metrics = [
        col for col in schema
        if normalize_text(col["name"]) == metric_name
        and is_numeric(col)
    ]

    if len(categories) != 1 or len(metrics) != 1:
        return None

    category_name = categories[0]["name"]
    metric_name = metrics[0]["name"]

    series = df[category_name]

    if not (
        pd.api.types.is_string_dtype(series.dtype)
        or isinstance(series.dtype, pd.CategoricalDtype)
    ):
        return None

    category = quote_identifier(category_name)
    metric = quote_identifier(metric_name)

    function = "SUM" if aggregation == "total" else "AVG"
    order = "DESC" if direction == "highest" else "ASC"

    query = (
        f'SELECT {category}, '
        f'{function}({metric}) AS "Metric_Value" '
        f'FROM dataset '
        f'WHERE {category} IS NOT NULL '
        f'AND {metric} IS NOT NULL '
        f'GROUP BY {category} '
        f'ORDER BY "Metric_Value" {order}, '
        f'{category} ASC LIMIT 1'
    )

    return {
        "method": "deterministic",
        "operation": "ranking",
        "query": query,
        "tie_policy": "first category alphabetically"
    }
