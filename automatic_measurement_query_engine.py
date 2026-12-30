import re

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)

from analytics_engine import detect_identifiers


CONCEPTS = {
    "time in hospital": {
        "hospital stay",
        "length of hospital stay",
        "hospital stay duration"
    },
    "length of stay": {
        "stay duration"
    }
}


def measurement_name(name):

    text = re.sub(
        r"([A-Z]+)([A-Z][a-z])",
        r"\1_\2",
        str(name)
    )

    text = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1_\2",
        text
    )

    return normalize_text(text)


def measurement_variations(name):

    base = measurement_name(name)

    variants = {base}

    if base.startswith("num "):
        variants.add("number of " + base[4:])

    if base.startswith("qty "):
        variants.add("quantity of " + base[4:])

    if base.endswith(" qty"):
        variants.add(base[:-4] + " quantity")

    if base.endswith(" amt"):
        variants.add(base[:-4] + " amount")

    if base in CONCEPTS:
        variants.update(CONCEPTS[base])

    return variants


def route_automatic_measurement_question(
    question, schema, df, meanings=None
):

    text = normalize_text(question).rstrip("?.!").strip()

    text = re.sub(
        r"^(?:please )?(?:tell me|give me|show me|"
        r"show|calculate|find|compute) ",
        "", text, count=1
    )

    text = re.sub(
        r"^what(?: is|'s) ",
        "", text, count=1
    )

    text = re.sub(
        r"^the ", "", text, count=1
    )

    match = re.fullmatch(
        r"(average|mean|total|sum|minimum|lowest|"
        r"smallest|maximum|highest|largest|min|max)"
        r"(?: of)? (.+)",
        text
    )

    if not match:
        return None

    requested = match.group(2).strip()

    operations = {
        "average": ("average", "AVG"),
        "mean": ("average", "AVG"),
        "total": ("sum", "SUM"),
        "sum": ("sum", "SUM"),
        "minimum": ("minimum", "MIN"),
        "lowest": ("minimum", "MIN"),
        "smallest": ("minimum", "MIN"),
        "min": ("minimum", "MIN"),
        "maximum": ("maximum", "MAX"),
        "highest": ("maximum", "MAX"),
        "largest": ("maximum", "MAX"),
        "max": ("maximum", "MAX")
    }

    operation, function = operations[match.group(1)]

    if meanings:
        saved = {
            normalize_text(value)
            for value in meanings.values()
        }

        if requested in saved:
            return None

    candidates = [
        column for column in schema
        if requested in measurement_variations(
            column["name"]
        )
    ]

    if not candidates:

        unit_match = re.fullmatch(
            r"(.+?) in "
            r"(days?|hours?|minutes?|seconds?|"
            r"weeks?|months?|years?)",
            requested
        )

        if unit_match:
            base = unit_match.group(1)

            if any(
                base in measurement_variations(c["name"])
                for c in schema
            ):
                raise ValueError(
                    "Please clarify. The requested unit "
                    "could not be verified. Use the column "
                    "name or confirm its measurement unit "
                    "through Column Meanings."
                )

        return None

    if len(candidates) > 1:
        raise ValueError(
            "Please clarify. Multiple columns match "
            "this measurement. Specify the exact "
            "column name."
        )

    column = candidates[0]
    name = column["name"]

    if name in set(detect_identifiers(df)):
        raise ValueError(
            "Please clarify. The matched column appears "
            "to be an identifier. Select a numeric "
            "measurement instead."
        )

    if not is_numeric(column):
        raise ValueError(
            "Please clarify. The matched measurement "
            "is not a numeric column."
        )

    identifier = quote_identifier(name)

    return {
        "method": "deterministic",
        "operation": operation,
        "resolved_column": name,
        "query": (
            f"SELECT {function}({identifier}) "
            "AS Result FROM dataset"
        )
    }
