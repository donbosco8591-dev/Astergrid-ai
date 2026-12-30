import re
import pandas as pd

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)


def quote_value(value):
    return "'" + str(value).replace("'", "''") + "'"


def find_category_matches(df, value):

    matches = []
    target = value.strip().casefold()

    for column in df.columns:

        series = df[column]

        if not (
            pd.api.types.is_string_dtype(series.dtype)
            or isinstance(series.dtype, pd.CategoricalDtype)
        ):
            continue

        values = series.dropna().unique()

        matched = [
            item for item in values
            if isinstance(item, str)
            and item.strip().casefold() == target
        ]

        if matched:
            matches.append({
                "column": column,
                "values": matched
            })

    return matches


def build_category_condition(df, values):

    conditions = []
    selected_column = None

    for value in values:

        matches = find_category_matches(df, value)

        if len(matches) != 1:
            return None

        match = matches[0]

        if selected_column is None:
            selected_column = match["column"]

        elif selected_column != match["column"]:
            return None

        conditions.extend(match["values"])

    if selected_column is None:
        return None

    column = quote_identifier(selected_column)

    literals = ", ".join(
        quote_value(value)
        for value in dict.fromkeys(conditions)
    )

    return f"{column} IN ({literals})"


def route_category_question(question, schema, df):

    text = question.strip().rstrip("?.!")

    count_match = re.fullmatch(
        r"how many (?:orders|records|rows) are from (.+)",
        text,
        re.IGNORECASE
    )

    if count_match:

        condition = build_category_condition(
            df, [count_match.group(1)]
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

    average_match = re.fullmatch(
        r"(?:(?:what is|what's|show me|show|tell me|give me|find) )?(?:the )?(?:average|mean) (.+?) (?:of|in|from) (.+)",
        text,
        re.IGNORECASE
    )

    if average_match:

        requested = normalize_text(average_match.group(1))

        columns = [
            col for col in schema
            if normalize_text(col["name"]) == requested
            and is_numeric(col)
        ]

        condition = build_category_condition(
            df, [average_match.group(2)]
        )

        if len(columns) == 1 and condition:
            column = quote_identifier(columns[0]["name"])

            return {
                "method": "deterministic",
                "operation": "average",
                "query": (
                    f"SELECT AVG({column}) AS Average "
                    f"FROM dataset WHERE {condition}"
                )
            }

    sum_match = re.fullmatch(
        r"(?:what is the )?(?:combined|total) "
        r"(.+?) (?:of|in|from) (.+)",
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

        category_text = sum_match.group(2)

        condition = build_category_condition(
            df, [category_text]
        )

        if condition is None:
            values = re.split(
                r"\s+(?:and|or)\s+",
                category_text,
                flags=re.IGNORECASE
            )

            condition = build_category_condition(
                df, values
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
