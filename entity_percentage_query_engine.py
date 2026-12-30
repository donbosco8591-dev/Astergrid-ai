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

from automatic_identifier_query_engine import (
    ENTITIES,
    SUFFIXES,
    compact_name
)

from automatic_measurement_query_engine import (
    measurement_name
)


def route_entity_percentage(
    question, schema, df, meanings=None
):

    text = " ".join(
        question.strip().rstrip("?.!").split()
    )

    match = re.fullmatch(
        r"(?:what |what is the |show me the |"
        r"calculate the )?"
        r"(?:percentage|percent) of "
        r"(?:all )?([a-z]+) "
        r"are (.+)",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    subject = match.group(1).casefold()
    requested = match.group(2).strip()

    if subject not in ENTITIES:
        return None

    if re.search(
        r"\b(?:and|or|not|except|excluding|"
        r"where|above|below|greater|less)\b",
        requested,
        re.IGNORECASE
    ):
        return None

    if meanings:
        aliases = {
            normalize_text(value)
            for value in meanings.values()
        }

        if subject in aliases:
            return None

    entity = ENTITIES[subject]

    expected_names = {
        entity + suffix
        for suffix in SUFFIXES
    }

    identifiers = [
        col["name"] for col in schema
        if compact_name(col["name"])
        in expected_names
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
            "Please clarify. Some identifiers are "
            "missing, so the entity percentage "
            "cannot be reliably calculated."
        )

    if ids.duplicated().any():
        raise ValueError(
            "Please clarify. Multiple records belong "
            "to the same entity. Specify whether "
            "to calculate by records or unique entities."
        )

    status_names = {
        "status",
        entity + " status",
        "current status",
        "state of " + entity
    }

    status_columns = [
        col["name"] for col in schema
        if measurement_name(col["name"]) in status_names
        and not is_numeric(col)
    ]

    if len(status_columns) != 1:
        raise ValueError(
            "Please clarify. Specify one exact "
            "status column."
        )

    name = status_columns[0]

    values = df[name].dropna().unique()

    matches = [
        value for value in values
        if isinstance(value, str)
        and value.strip().casefold()
        == requested.casefold()
    ]

    if len(matches) != 1:
        raise ValueError(
            "Please clarify. The requested status "
            "is unavailable or ambiguous."
        )

    column = quote_identifier(name)
    value = sql_literal(matches[0])

    expression = (
        f"100.0 * SUM(CASE WHEN {column} = {value} "
        "THEN 1 ELSE 0 END) "
        "/ NULLIF(COUNT(*), 0)"
    )

    return make_route(
        "entity_percentage",
        expression
    )
