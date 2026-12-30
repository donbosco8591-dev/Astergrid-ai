import re

from analytics_engine import detect_identifiers
from query_router import normalize_text, quote_identifier


ENTITIES = {
    "patients": "patient",
    "customers": "customer",
    "employees": "employee",
    "students": "student",
    "users": "user",
    "members": "member",
    "accounts": "account",
    "invoices": "invoice",
    "orders": "order",
    "transactions": "transaction",
    "encounters": "encounter",
    "visits": "visit",
    "sessions": "session",
    "products": "product",
    "suppliers": "supplier",
    "vendors": "vendor",
    "clients": "client",
    "devices": "device",
    "assets": "asset",
    "tickets": "ticket",
    "bookings": "booking",
    "shipments": "shipment",
    "policies": "policy",
    "claims": "claim",
    "contracts": "contract"
}

SUFFIXES = {
    "id", "uuid", "guid", "identifier",
    "no", "num", "nbr", "number",
    "ref", "reference"
}


def compact_name(name):
    return re.sub(
        r"[^a-z0-9]+", "", str(name).casefold()
    )


def route_automatic_identifier_question(
    question, schema, df, meanings=None
):
    text = " ".join(
        question.strip().casefold()
        .rstrip("?.!").split()
    )

    text = re.sub(
        r"^(?:please )?(?:tell me|give me|show me|"
        r"show|calculate|find|compute) ",
        "", text, count=1
    )

    text = re.sub(
        r"^what(?: is|'s) ",
        "", text, count=1
    )

    text = re.sub(r"^the ", "", text, count=1)

    match = re.fullmatch(
        r"(?:how many|count|count of|"
        r"(?:total )?number of) "
        r"(?:unique|distinct) ([a-z]+)"
        r"(?: are there| are| do we have)?"
        r"(?: in (?:this|the) "
        r"(?:dataset|data set|data|file))?",
        text
    )

    if not match:
        return None

    subject = match.group(1)

    if subject not in ENTITIES:
        return None

    entity = ENTITIES[subject]

    if meanings:
        aliases = {
            normalize_text(value)
            for value in meanings.values()
        }

        if subject in aliases or entity in aliases:
            return None

    expected_names = {
        entity + suffix for suffix in SUFFIXES
    }

    identifiers = set(detect_identifiers(df))

    candidates = [
        column["name"]
        for column in schema
        if column["name"] in identifiers
        and compact_name(column["name"])
        in expected_names
    ]

    alternatives = [
        column["name"]
        for column in schema
        if compact_name(column["name"])
        in {entity, subject, entity + "key", entity + "code"}
    ]

    if alternatives:
        raise ValueError(
            "Please clarify. Multiple interpretations "
            "are possible. Specify the exact identifier "
            "column for " + subject + "."
        )

    if len(candidates) > 1:
        names = ", ".join(
            str(name) for name in candidates[:5]
        )

        raise ValueError(
            "Please clarify. Multiple possible "
            "identifier columns were found for "
            + subject + ": " + names + "."
        )

    if not candidates:
        raise ValueError(
            "Please clarify. I could not identify "
            "a reliable identifier column for "
            + subject + ". Specify the column name "
            "or save a column meaning."
        )

    name = candidates[0]

    identifier = quote_identifier(name)

    return {
        "method": "deterministic",
        "operation": "distinct_count",
        "query": (
            f"SELECT COUNT(DISTINCT {identifier}) "
            "AS Result FROM dataset"
        ),
        "resolved_column": name
    }
