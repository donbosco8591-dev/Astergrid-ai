import re
import pandas as pd

from query_router import quote_identifier, is_numeric


def normalize(value):
    return " ".join(str(value).casefold().split())


def sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def find_column(name, schema, numeric=False):
    matches = [
        col for col in schema
        if normalize(col["name"]) == normalize(name)
        and (not numeric or is_numeric(col))
    ]

    if len(matches) != 1:
        return None

    return quote_identifier(matches[0]["name"])


def category_filter(values, schema, df):
    matches = []

    for col in schema:
        if col["type"].upper() != "TEXT":
            continue

        series = df[col["name"]].dropna()

        if series.empty:
            continue

        unique = series.unique()
        lookup = {}

        for value in unique:
            lookup.setdefault(
                normalize(value), []
            ).append(str(value))

        resolved = []

        for value in values:
            candidates = lookup.get(normalize(value), [])

            if len(candidates) != 1:
                break

            resolved.append(candidates[0])

        if len(resolved) == len(values):
            column = quote_identifier(col["name"])
            literals = ", ".join(
                sql_literal(value) for value in resolved
            )
            matches.append(f"{column} IN ({literals})")

    if len(matches) == 1:
        return matches[0]

    return None


def numeric_filter(text, schema):
    operators = {
        "greater than": ">",
        "less than": "<",
        "greater than or equal to": ">=",
        "less than or equal to": "<=",
        "at least": ">=",
        "at most": "<=",
        "equal to": "=",
        "not equal to": "!="
    }

    pattern = "|".join(
        sorted(operators, key=len, reverse=True)
    )

    match = re.fullmatch(
        rf"(.+?) ({pattern}) "
        r"(-?\d+(?:\.\d+)?|zero)",
        text,
        re.IGNORECASE
    )

    if match:
        column = find_column(
            match.group(1), schema, numeric=True
        )

        if column is None:
            return None

        operator = operators[match.group(2).lower()]
        value = match.group(3).lower()

        if value == "zero":
            value = "0"

        return f"{column} {operator} {value}"

    match = re.fullmatch(
        r"(negative|positive|zero) (.+)",
        text,
        re.IGNORECASE
    )

    if match:
        column = find_column(
            match.group(2), schema, numeric=True
        )

        if column is None:
            return None

        operator = {
            "negative": "<",
            "positive": ">",
            "zero": "="
        }[match.group(1).lower()]

        return f"{column} {operator} 0"

    return None


def make_route(operation, expression, condition=None):
    query = f"SELECT {expression} AS Result FROM dataset"

    if condition:
        query += f" WHERE {condition}"

    return {
        "method": "deterministic",
        "operation": operation,
        "query": query
    }


def route_advanced_question(question, schema, df):
    text = " ".join(
        question.strip().rstrip("?.!").split()
    )

    # Category and numeric condition
    match = re.fullmatch(
        r"how many (?:records|rows) are from "
        r"(.+?) with (.+)",
        text,
        re.IGNORECASE
    )

    if match:
        category = category_filter(
            [match.group(1)], schema, df
        )

        numeric = numeric_filter(
            match.group(2), schema
        )

        if category and numeric:
            return make_route(
                "mixed_condition_count",
                "COUNT(*)",
                f"{category} AND {numeric}"
            )

        return None

    # Combined category aggregation
    match = re.fullmatch(
        r"(?:what is the )?"
        r"(total|average|minimum|maximum) "
        r"(.+?) in (.+) combined",
        text,
        re.IGNORECASE
    )

    if match:
        column = find_column(
            match.group(2), schema, numeric=True
        )

        values = re.split(
            r"\s+and\s+|\s*,\s*",
            match.group(3),
            flags=re.IGNORECASE
        )

        if len(values) < 2:
            return None

        condition = category_filter(
            values, schema, df
        )

        functions = {
            "total": "SUM",
            "average": "AVG",
            "minimum": "MIN",
            "maximum": "MAX"
        }

        if column and condition:
            function = functions[match.group(1).lower()]

            return make_route(
                "combined_category_aggregation",
                f"{function}({column})",
                condition
            )

        return None

    # Missing and non-missing values
    match = re.fullmatch(
        r"how many (?:records|rows) have "
        r"(missing|non-missing|non-null|null) (.+)",
        text,
        re.IGNORECASE
    )

    if match:
        column = find_column(match.group(2), schema)

        if column:
            condition = (
                "IS NULL"
                if match.group(1).lower() in ("missing", "null")
                else "IS NOT NULL"
            )

            return make_route(
                "missing_value_count",
                "COUNT(*)",
                f"{column} {condition}"
            )

        return None

    # Unique values, excluding NULL
    match = re.fullmatch(
        r"how many (?:unique|distinct) "
        r"(?:non-null )?(.+?)(?: values)? "
        r"are there",
        text,
        re.IGNORECASE
    )

    if match:
        column = find_column(match.group(1), schema)

        if column:
            return make_route(
                "distinct_count",
                f"COUNT(DISTINCT {column})"
            )

        return None

    # Numeric conditions, including negative and zero
    match = re.fullmatch(
        r"how many (?:records|rows) have (.+)",
        text,
        re.IGNORECASE
    )

    if match:
        condition = numeric_filter(
            match.group(1), schema
        )

        if condition:
            return make_route(
                "numeric_condition_count",
                "COUNT(*)",
                condition
            )

        return None

    # Percentage of all records matching a category
    match = re.fullmatch(
        r"(?:what is the |what )?"
        r"percentage of (?:all )?(?:records|rows) "
        r"are from (.+)",
        text,
        re.IGNORECASE
    )

    if match:
        condition = category_filter(
            [match.group(1)], schema, df
        )

        if condition:
            expression = (
                f"100.0 * SUM(CASE WHEN {condition} "
                "THEN 1 ELSE 0 END) "
                "/ NULLIF(COUNT(*), 0)"
            )

            return make_route(
                "category_percentage",
                expression
            )

    return None
