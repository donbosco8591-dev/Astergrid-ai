import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from advanced_query_engine import sql_literal


OPERATORS = {
    "greater than": ">",
    "more than": ">",
    "above": ">",
    "over": ">",
    "less than": "<",
    "below": "<",
    "under": "<",
    "at least": ">=",
    "at most": "<=",
    "greater than or equal to": ">=",
    "less than or equal to": "<=",
    "equal to": "=",
    "not equal to": "!="
}


def resolve_field(term, schema):

    matches = [
        column for column in schema
        if normalize_text(column["name"])
        == normalize_text(term)
    ]

    if len(matches) != 1:
        raise ValueError(
            "Please clarify. Specify one exact filter column."
        )

    return matches[0]


def expected_count_filter(question, schema, df):

    text = question.strip().rstrip("?!").strip()

    prefix = (
        r"how many (?:records|rows|entries) "
    )

    numeric = re.fullmatch(
        prefix
        + r"(?:have|with|where) (.+?) "
        + r"(" + "|".join(
            sorted(OPERATORS, key=len, reverse=True)
        ) + r") "
        + r"(-?[0-9]{1,16}(?:\.[0-9]{1,12})?)",
        text,
        re.IGNORECASE
    )

    if numeric:

        field, operator, value = numeric.groups()

        column = resolve_field(field, schema)

        if not is_numeric(column):
            raise ValueError(
                "Please clarify. Select a numeric filter column."
            )

        name = column["name"]

        return {
            "column": name,
            "operator": OPERATORS[operator.casefold()],
            "literal": value
        }

    location = re.fullmatch(
        prefix + r"(?:are from|are in|came from) (.+)",
        text,
        re.IGNORECASE
    )

    if location:

        value = location.group(1).strip()

        if re.search(
            r"\b(?:and|or|except|excluding|where)\b",
            value,
            re.IGNORECASE
        ):
            raise ValueError(
                "Please clarify. Specify one location filter."
            )

        location_names = {
            "city", "country", "state", "region",
            "location", "branch", "district", "town"
        }

        candidates = []

        for column in schema:

            name = column["name"]

            if normalize_text(name) not in location_names:
                continue

            if column["type"].upper() != "TEXT":
                continue

            for item in df[name].dropna().unique():

                if (
                    isinstance(item, str)
                    and item.strip().casefold()
                    == value.casefold()
                ):
                    candidates.append((name, item))

        if not candidates:
            raise ValueError(
                f"Please clarify. '{value.rstrip('?.')}' was not found in the location "
                "columns of this dataset."
            )

        if len(candidates) != 1:
            raise ValueError(
                "Please clarify. Specify the exact "
                "location column and category."
            )

        name, actual = candidates[0]

        return {
            "column": name,
            "operator": "=",
            "literal": sql_literal(actual)
        }

    return None


def verify_semantic_filter(question, schema, df, query):

    expected = expected_count_filter(
        question, schema, df
    )

    if expected is None:
        return None

    name = expected["column"]

    quoted = re.escape(quote_identifier(name))

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        field = (
            "(?:" + quoted + "|" + re.escape(name) + ")"
        )
    else:
        field = quoted

    operator = re.escape(expected["operator"])
    literal = re.escape(expected["literal"])

    pattern = (
        r"(?i:\s*SELECT\s+COUNT\s*\(\s*"
        r"(?:\*|1)\s*\)"
        r'(?:\s+AS\s+(?:[A-Za-z_][A-Za-z0-9_]*'
        r'|"(?:[^"]|"")*"))?'
        r'\s+FROM\s+(?:dataset|"dataset")'
        r"\s+WHERE\s+"
        + field
        + r"\s*" + operator + r"\s*)"
        + literal
        + r"\s*;?\s*"
    )

    if (
        len(query) > 10000
        or not re.fullmatch(pattern, query, re.ASCII)
    ):
        raise ValueError(
            "Please clarify. The generated calculation "
            "does not match the requested filter, "
            "comparison or value."
        )

    return "checked_filtered_count"
