import re

from query_router import (
    quote_identifier,
    normalize_text,
    is_numeric
)

from automatic_identifier_query_engine import (
    ENTITIES,
    SUFFIXES,
    compact_name
)

from automatic_measurement_query_engine import (
    measurement_name
)

from advanced_query_engine import (
    make_route,
    sql_literal
)


def route_generic_entity_count(
    question, schema, df, meanings=None
):

    text = " ".join(
        question.strip().rstrip("?.!").split()
    )

    simple = re.fullmatch(
        r"how many ([a-z]+) "
        r"(?:do we have|we have|are there)",
        text,
        re.IGNORECASE
    )

    status = re.fullmatch(
        r"how many ([a-z]+) are "
        r"(?:still )?([a-z][a-z -]{0,49})",
        text,
        re.IGNORECASE
    )

    priority = re.fullmatch(
        r"how many ([a-z]+) priority ([a-z]+)"
        r"(?: do we have| are there)?",
        text,
        re.IGNORECASE
    )

    field_type = None
    requested = None

    if simple:
        subject = simple.group(1).casefold()

    elif priority:
        subject = priority.group(2).casefold()
        field_type = "priority"
        requested = priority.group(1)

    elif status:
        subject = status.group(1).casefold()
        field_type = "status"
        requested = status.group(2)

        if re.search(
            r"\b(?:not|and|or|where|from|in|"
            r"above|below|worth|older|younger|"
            r"greater|less|than|excluding)\b",
            requested,
            re.IGNORECASE
        ):
            return None

    else:
        return None

    if subject not in ENTITIES:
        return None

    # Preserve existing dedicated order handling.
    if subject == "orders":
        return None

    # Preserve clarification for ambiguous people counts.
    if simple and subject in {
        "patients", "customers", "employees",
        "clients", "students"
    }:
        return None

    entity = ENTITIES[subject]

    if meanings:
        aliases = {
            normalize_text(value)
            for value in meanings.values()
        }

        if subject in aliases or entity in aliases:
            return None

    expected = {
        entity + suffix for suffix in SUFFIXES
    }

    identifiers = [
        col["name"] for col in schema
        if compact_name(col["name"]) in expected
    ]

    if len(identifiers) != 1:
        raise ValueError(
            "Please clarify. Specify one reliable "
            "identifier column for " + subject + "."
        )

    identifier = identifiers[0]
    ids = df[identifier]

    if (
        ids.isna().any()
        or ids.astype(str).str.strip().eq("").any()
    ):
        raise ValueError(
            "Please clarify. Some identifiers are missing."
        )

    expression = (
        f"COUNT(DISTINCT {quote_identifier(identifier)})"
    )

    if field_type is None:
        return make_route("entity_count", expression)

    expected_fields = {
        field_type,
        entity + " " + field_type,
        "current " + field_type
    }

    fields = [
        col["name"] for col in schema
        if measurement_name(col["name"])
        in expected_fields
        and not is_numeric(col)
    ]

    if len(fields) != 1:
        raise ValueError(
            "Please clarify. Specify one exact "
            + field_type + " column."
        )

    name = fields[0]

    if (
        df.groupby(identifier)[name]
        .nunique(dropna=False).gt(1).any()
    ):
        raise ValueError(
            "Please clarify. Some identifiers have "
            "conflicting " + field_type + " values."
        )

    matches = [
        value for value in df[name].dropna().unique()
        if isinstance(value, str)
        and value.strip().casefold()
        == requested.strip().casefold()
    ]

    if len(matches) != 1:
        raise ValueError(
            "Please clarify. The requested "
            + field_type + " is unavailable or ambiguous."
        )

    condition = (
        f"{quote_identifier(name)} = "
        f"{sql_literal(matches[0])}"
    )

    return make_route(
        "conditional_entity_count",
        expression,
        condition
    )
