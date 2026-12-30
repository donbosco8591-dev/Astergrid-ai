import re


def verify_counting_safety(question, query):

    text = " ".join(
        question.strip().rstrip("?.!").casefold().split()
    )

    text = re.sub(
        r"^(?:please )?(?:can you |could you )?"
        r"(?:tell me|show me|give me|calculate|find) ",
        "",
        text,
        count=1
    )

    # Distinct entity counting has separate semantics.
    if re.match(
        r"^(?:how many|count|number of|total number of) "
        r"(?:distinct|unique|different)\b",
        text
    ):
        return None

    row_request = re.fullmatch(
        r"(?:how many|count|count all|"
        r"number of|total number of|total) "
        r"(?:records|rows|entries)"
        r"(?: .+)?",
        text
    )

    order_request = re.fullmatch(
        r"how many orders "
        r"(?:came from|are from|were from|"
        r"are in|were in|are worth|were worth) .+",
        text
    )

    if not row_request and not order_request:
        return None

    # Require a direct row-count expression.
    # Filter correctness is verified separately.
    pattern = (
        r'\s*SELECT\s+COUNT\s*\(\s*(?:\*|1)\s*\)'
        r'(?:\s+AS\s+(?:[A-Za-z_][A-Za-z0-9_]*'
        r'|"(?:[^"]|"")*"))?'
        r'\s+FROM\s+(?:dataset|"dataset")'
        r'(?:\s+WHERE\s+[^;]+)?'
        r'\s*;?\s*'
    )

    if not re.fullmatch(
        pattern,
        query,
        re.IGNORECASE | re.ASCII
    ):
        raise ValueError(
            "Please clarify. I could not verify "
            "that this calculation counts records "
            "without excluding missing identifiers."
        )

    return "row_count_expression_checked"
