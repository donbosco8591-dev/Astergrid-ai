import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from column_meaning_engine import validate_meanings


def route_column_meaning_question(
    question, schema, meanings
):
    if not meanings:
        return None

    meanings = validate_meanings(
        meanings,
        [column["name"] for column in schema]
    )

    aliases = {
        normalize_text(meaning): column
        for column, meaning in meanings.items()
    }

    text = normalize_text(question).rstrip("?.!")

    text = re.sub(
        r"^(?:please )?(?:tell me|give me|show me|show|calculate|find|compute) ",
        "", text, count=1
    )

    text = re.sub(
        r"^what(?: is|'s) ",
        "", text, count=1
    )

    text = re.sub(
        r"^the ", "", text, count=1
    )

    patterns = [
        ("average", "AVG", r"(?:average|mean)(?: of)?"),
        ("sum", "SUM", r"(?:total|sum)(?: of)?"),
        ("minimum", "MIN", r"(?:minimum|lowest|smallest|min)(?: of)?"),
        ("maximum", "MAX", r"(?:maximum|highest|largest|max)(?: of)?")
    ]

    for operation, function, pattern in patterns:

        match = re.fullmatch(
            pattern + r" (.+)", text
        )

        if not match:
            continue

        requested = match.group(1).strip()

        if requested not in aliases:
            continue

        column_name = aliases[requested]

        matches = [
            column for column in schema
            if column["name"] == column_name
        ]

        if len(matches) != 1:
            raise ValueError(
                "Please clarify. The saved meaning does not "
                "identify a unique dataset column."
            )

        if not is_numeric(matches[0]):
            raise ValueError(
                "Please clarify. The saved meaning refers to "
                "a non-numeric column."
            )

        identifier = quote_identifier(column_name)

        return {
            "method": "deterministic",
            "operation": operation,
            "query": (
                f"SELECT {function}({identifier}) "
                "AS Result FROM dataset"
            )
        }

    distinct = re.fullmatch(
        r"(?:how many|count|count of|"
        r"(?:total )?number of) "
        r"(?:distinct|unique) (.+?)"
        r"(?: values| categories)?"
        r"(?: are there| are| do we have)?"
        r"(?: in (?:this|the) (?:dataset|data set|data|file))?",
        text
    )

    if distinct:
        requested = distinct.group(1).strip()

        if requested in aliases:
            identifier = quote_identifier(
                aliases[requested]
            )

            return {
                "method": "deterministic",
                "operation": "distinct_count",
                "query": (
                    f"SELECT COUNT(DISTINCT {identifier}) "
                    "AS Result FROM dataset"
                )
            }

    return None
