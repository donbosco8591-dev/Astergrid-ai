import re


def normalize_text(text):
    text = str(text).lower().strip()
    text = re.sub(r"[_-]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def quote_identifier(name):
    return '"' + str(name).replace('"', '""') + '"'


def find_columns(question, schema):
    question = normalize_text(question)
    matches = []

    for column in schema:
        name = normalize_text(column["name"])

        if re.search(
            r"(?<!\w)" + re.escape(name) + r"(?!\w)",
            question
        ):
            matches.append(column)

    return matches


def is_numeric(column):
    column_type = column["type"].upper()

    return any(
        item in column_type
        for item in (
            "INTEGER", "REAL", "FLOAT",
            "DOUBLE", "NUMERIC", "DECIMAL"
        )
    )


def route_question(question, schema):

    text = normalize_text(question)
    text = text.rstrip("?.!")

    text = re.sub(
        r"^(?:please )?(?:tell me|give me|show me|calculate|find|compute) ",
        "",
        text,
        count=1
    )

    text = re.sub(
        r"^what(?: is|'s) ",
        "",
        text,
        count=1
    )

    text = re.sub(r"^the ", "", text, count=1)

    if re.fullmatch(
        r"(?:how many|count(?: all)?|total(?: number of)?|number of) "
        r"(?:rows|records|entries)"
        r"(?: (?:are there|are in the dataset|in the dataset))?",
        text
    ):
        return {
            "method": "deterministic",
            "operation": "count",
            "query": (
                "SELECT COUNT(*) AS Total_Records "
                "FROM dataset"
            )
        }

    if text in {
        "how many rows",
        "total rows",
        "count rows",
        "how many records",
        "total records",
        "how many rows are in the dataset",
        "what is the total number of rows",
        "how many records are in the dataset"
    }:
        return {
            "method": "deterministic",
            "operation": "count",
            "query": (
                "SELECT COUNT(*) AS Total_Records "
                "FROM dataset"
            )
        }

    patterns = [
        ("sum", "SUM", r"(?:total|sum)(?: of)?"),
        ("average", "AVG", r"(?:average|mean)(?: of)?"),
        ("minimum", "MIN", r"(?:minimum|lowest|smallest)(?: of)?"),
        ("maximum", "MAX", r"(?:maximum|highest|largest)(?: of)?")
    ]

    for operation, function, pattern in patterns:

        match = re.fullmatch(
            r"(?:what is (?:the )?)?"
            + pattern
            + r" (.+?)(?: per record)?",
            text
        )

        if not match:
            continue

        requested_column = match.group(1).strip()

        columns = [
            column for column in schema
            if normalize_text(column["name"])
            == requested_column
            and is_numeric(column)
        ]

        if len(columns) != 1:
            continue

        column = quote_identifier(
            columns[0]["name"]
        )

        return {
            "method": "deterministic",
            "operation": operation,
            "query": (
                f"SELECT {function}({column}) "
                f'AS "{operation}" FROM dataset'
            )
        }

    return {
        "method": "ai",
        "operation": None,
        "query": None
    }
