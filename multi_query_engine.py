import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from category_query_engine import (
    find_category_matches,
    quote_value
)


def build_and_condition(df, values):

    conditions = []
    used_columns = set()

    for value in values:

        matches = find_category_matches(df, value)

        if len(matches) != 1:
            return None

        match = matches[0]
        column = match["column"]

        if column in used_columns:
            return None

        used_columns.add(column)

        literals = ", ".join(
            quote_value(item)
            for item in match["values"]
        )

        conditions.append(
            f"{quote_identifier(column)} IN ({literals})"
        )

    if len(conditions) < 2:
        return None

    return " AND ".join(conditions)


def route_multi_question(question, schema, df):

    text = question.strip().rstrip("?.!")

    count_match = re.fullmatch(
        r"how many (.+?) (?:orders|records|rows) "
        r"are from (.+)",
        text,
        re.IGNORECASE
    )

    if count_match:

        condition = build_and_condition(
            df,
            [count_match.group(1), count_match.group(2)]
        )

        if condition:
            return {
                "method": "deterministic",
                "operation": "count",
                "query": (
                    "SELECT COUNT(*) AS Total_Records "
                    f"FROM dataset WHERE {condition}"
                )
            }

    sum_match = re.fullmatch(
        r"(?:what is the )?total (.+?) "
        r"for (.+?) in (.+)",
        text,
        re.IGNORECASE
    )

    if sum_match:

        requested = normalize_text(sum_match.group(1))

        columns = [
            col for col in schema
            if normalize_text(col["name"]) == requested
            and is_numeric(col)
        ]

        if len(columns) != 1:
            return None

        condition = build_and_condition(
            df,
            [sum_match.group(2), sum_match.group(3)]
        )

        if condition:

            column = quote_identifier(columns[0]["name"])

            return {
                "method": "deterministic",
                "operation": "sum",
                "query": (
                    f"SELECT SUM({column}) AS Total "
                    f"FROM dataset WHERE {condition}"
                )
            }

    return None
