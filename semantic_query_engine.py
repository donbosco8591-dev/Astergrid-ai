import re

from query_router import (
    normalize_text,
    is_numeric,
    quote_identifier
)

from advanced_query_engine import (
    make_route,
    sql_literal
)


SEMANTIC_PROFILES = {
    "bank_marketing": {
        "required_columns": {
            "age", "job", "marital",
            "housing", "loan", "campaign",
            "pdays", "poutcome", "contact", "y"
        },
        "concepts": {
            "term_deposit_subscription": {
                "column": "y",
                "value": "yes",
                "phrases": (
                    r"subscribed to (?:a |the )?term deposit",
                    r"have subscribed to (?:a |the )?term deposit",
                    r"accepted (?:a |the )?term deposit",
                    r"signed up for (?:a |the )?term deposit",
                    r"opted for (?:a |the )?term deposit"
                )
            }
        }
    }
}


def route_semantic_question(question, schema, df):

    text = " ".join(
        question.casefold().strip().rstrip("?.!").split()
    )

    match = re.fullmatch(
        r"(how many|what percentage of|what percent of) "
        r"(customers|clients|records|rows) (.+)",
        text
    )

    if not match:
        return None

    intent, subject, predicate = match.groups()

    columns = {}

    for col in schema:
        key = normalize_text(col["name"])
        columns.setdefault(key, []).append(col)

    for profile in SEMANTIC_PROFILES.values():

        if not profile["required_columns"].issubset(columns):
            continue

        for concept in profile["concepts"].values():

            if not any(
                re.fullmatch(pattern, predicate)
                for pattern in concept["phrases"]
            ):
                continue

            if subject in {"customers", "clients"}:
                identifiers = {
                    "id", "customerid", "clientid",
                    "customerkey", "clientkey",
                    "customernumber", "clientnumber",
                    "customerno", "clientno"
                }

                if any(
                    key.replace(" ", "") in identifiers
                    for key in columns
                ):
                    raise ValueError(
                        "Please clarify whether to count "
                        "records or distinct customers."
                    )

            alternatives = {
                "termdeposit", "deposit",
                "subscription", "subscribed",
                "termdepositsubscription",
                "depositstatus"
            }

            if any(
                key.replace(" ", "") in alternatives
                for key in columns
            ):
                raise ValueError(
                    "Multiple possible subscription columns. "
                    "Please specify the exact column."
                )

            candidates = columns.get(concept["column"], [])

            if len(candidates) != 1:
                raise ValueError(
                    "Please specify an unambiguous column."
                )

            col = candidates[0]

            if is_numeric(col):
                raise ValueError(
                    "Please clarify the subscription coding."
                )

            name = col["name"]
            values = df[name].dropna().unique()

            if not len(values) or any(
                not isinstance(v, str)
                or v.strip().casefold() not in {"yes", "no"}
                for v in values
            ):
                raise ValueError(
                    "Please verify the subscription categories."
                )

            matches = [
                v for v in values
                if v.strip().casefold() == concept["value"]
            ]

            if len(matches) > 1:
                raise ValueError(
                    "Inconsistent subscription categories."
                )

            condition = (
                f"{quote_identifier(name)} = "
                f"{sql_literal(matches[0])}"
                if matches else "1 = 0"
            )

            if intent == "how many":
                return make_route(
                    "conditional_count",
                    "COUNT(*)",
                    condition
                )

            expression = (
                f"100.0 * SUM(CASE WHEN {condition} "
                "THEN 1 ELSE 0 END) "
                "/ NULLIF(COUNT(*), 0)"
            )

            return make_route(
                "conditional_percentage",
                expression
            )

    return None
