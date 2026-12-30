import re

from query_router import (
    quote_identifier,
    is_numeric
)

from advanced_query_engine import (
    make_route,
    sql_literal
)

from automatic_measurement_query_engine import (
    measurement_name
)


ORDER_IDENTIFIERS = {
    "orderid",
    "ordernumber",
    "orderno",
    "ordernbr",
    "orderidentifier"
}

ORDER_METRICS = {
    "order value",
    "order amount",
    "order total",
    "total order value",
    "total order amount"
}

LOCATION_FIELDS = {
    "city", "country", "state", "region",
    "location", "district", "town"
}


def compact(name):
    return re.sub(
        r"[^a-z0-9]+", "", str(name).casefold()
    )


def route_order_count_question(
    question, schema, df, *,
    one_row_per_order=False
):

    text = question.strip().rstrip("?!").strip()

    location = re.fullmatch(
        r"how many orders "
        r"(?:came from|are from|were from|"
        r"are in|were in) (.+)",
        text,
        re.IGNORECASE
    )

    amount = re.fullmatch(
        r"how many orders "
        r"(?:are|were) worth "
        r"(more than|greater than|less than|"
        r"above|below|at least|at most) "
        r"([0-9]{1,16}(?:\.[0-9]{1,10})?)",
        text,
        re.IGNORECASE
    )

    if not location and not amount:
        return None

    ids = [
        col["name"] for col in schema
        if compact(col["name"]) in ORDER_IDENTIFIERS
    ]

    if len(ids) > 1:
        raise ValueError(
            "Please clarify. Multiple order identifiers "
            "were detected. Specify the correct Order ID."
        )

    if ids:

        name = ids[0]
        values = df[name]

        if (
            values.isna().any()
            or values.astype(str).str.strip().eq("").any()
        ):
            raise ValueError(
                "Please clarify. Some orders have "
                "missing identifiers."
            )

        if amount and values.duplicated().any():
            raise ValueError(
                "Please clarify. Multiple rows belong "
                "to the same order. Specify how order "
                "amounts should be calculated."
            )

        expression = (
            f"COUNT(DISTINCT {quote_identifier(name)})"
        )

    elif one_row_per_order is True:

        expression = "COUNT(*)"

    else:
        raise ValueError(
            "Please clarify. Does each row represent "
            "one complete order? No order identifier "
            "was detected."
        )

    if location:

        requested = location.group(1).strip()

        matches = []

        for col in schema:

            name = col["name"]

            if measurement_name(name) not in LOCATION_FIELDS:
                continue

            if is_numeric(col):
                continue

            for value in df[name].dropna().unique():

                if (
                    isinstance(value, str)
                    and value.strip().casefold()
                    == requested.casefold()
                ):
                    matches.append((name, value))

        if not matches:
            raise ValueError(
                f"Please clarify. '{requested.rstrip('?.')}' was not found in the location "
                "columns of this dataset."
            )

        if len(matches) != 1:
            raise ValueError(
                "Please clarify. Specify one exact "
                "location column and category."
            )

        name, value = matches[0]

        if ids and (
            df.groupby(ids[0])[name]
            .nunique(dropna=False).gt(1).any()
        ):
            raise ValueError(
                "Please clarify. Some orders have "
                "multiple locations."
            )

        condition = (
            f"{quote_identifier(name)} = "
            f"{sql_literal(value)}"
        )

    else:

        operators = {
            "more than": ">",
            "greater than": ">",
            "less than": "<",
            "above": ">",
            "below": "<",
            "at least": ">=",
            "at most": "<="
        }

        metrics = [
            col for col in schema
            if measurement_name(col["name"])
            in ORDER_METRICS
        ]

        if len(metrics) != 1 or not is_numeric(metrics[0]):
            raise ValueError(
                "Please clarify. Specify one numeric "
                "order value column."
            )

        name = quote_identifier(metrics[0]["name"])
        operator = operators[amount.group(1).lower()]
        threshold = amount.group(2)

        condition = (
            f"{name} {operator} {threshold}"
        )

    return make_route(
        "conditional_order_count",
        expression,
        condition
    )
