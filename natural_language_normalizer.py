import re


def normalize_customer_question(question):

    original = question.strip()
    text = original

    # Remove conversational introductions.
    text = re.sub(
        r"^(?:please\s+)?"
        r"(?:can you|could you|would you)\s+"
        r"(?:please\s+)?"
        r"(?:tell me|show me|give me|calculate|find)\s+",
        "",
        text,
        count=1,
        flags=re.IGNORECASE
    )

    # Normalize common aggregate introductions.
    text = re.sub(
        r"^what (?:is|was) (?:our|the) "
        r"(?=average|mean|total|sum|maximum|minimum|"
        r"biggest|smallest|highest|lowest|largest)",
        "What is the ",
        text,
        count=1,
        flags=re.IGNORECASE
    )

    # Normalize duration measurement questions.
    duration = re.fullmatch(
        r"(?:(?:what|which) (?:is|was) (?:the )?"
        r"|(?:show me|find|calculate) (?:the )?)?"
        r"(longest|shortest) "
        r"([a-z][a-z0-9_ -]*?"
        r"(?:time|duration|delay|stay|period))"
        r"(?: recorded)?[?.!]?",
        text,
        re.IGNORECASE
    )

    if duration:
        operation = (
            "maximum"
            if duration.group(1).casefold() == "longest"
            else "minimum"
        )

        text = (
            "What is the "
            + operation
            + " "
            + duration.group(2).strip()
            + "?"
        )

    # Normalize measurement terminology.
    replacements = {
        "biggest": "maximum",
        "smallest": "minimum",
        "largest": "maximum",
        "highest": "maximum",
        "lowest": "minimum"
    }

    match = re.fullmatch(
        r"(?:what is the |show me the |"
        r"find the |calculate the )?"
        r"(biggest|smallest|largest|highest|lowest) "
        r"(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        operation = replacements[
            match.group(1).casefold()
        ]

        text = (
            "What is the "
            + operation
            + " "
            + match.group(2)
        )

    # Distinct entity terminology.
    text = re.sub(
        r"^how many different ",
        "How many distinct ",
        text,
        count=1,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"^count different ",
        "Count distinct ",
        text,
        count=1,
        flags=re.IGNORECASE
    )

    # Record-count paraphrases.
    match = re.fullmatch(
        r"how many (records|rows|entries) "
        r"(?:we have|do we have|are available|"
        r"exist|are present)"
        r"(?: in (?:this|the) dataset)?[?.!]?",
        text,
        re.IGNORECASE
    )

    if match:
        text = (
            "How many "
            + match.group(1).lower()
            + " are there?"
        )

    return text
