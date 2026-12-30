import re

from query_router import normalize_text
from column_meaning_engine import validate_meanings


RESERVED_MEANINGS = {
    "row", "rows", "record", "records",
    "entry", "entries", "dataset",
    "all rows", "all records",
    "all entries", "total records",
    "total rows", "count", "average",
    "mean", "sum", "total",
    "minimum", "maximum",
    "highest", "lowest", "percentage",
    "distinct", "unique"
}


def prepare_active_meanings(meanings, schema):

    if not meanings:
        return {}

    validated = validate_meanings(
        meanings,
        [column["name"] for column in schema]
    )

    active = {}

    for column, meaning in validated.items():

        key = normalize_text(meaning)

        # Identity meanings do not require alias routing.
        if key == normalize_text(column):
            continue

        active[column] = meaning

    return active


def is_reserved_meaning(meaning):

    key = normalize_text(meaning)

    if key in RESERVED_MEANINGS:
        return True

    if re.search(
        r"\b(?:where|and|or|having|group by|"
        r"order by|per record|greater than|"
        r"less than|equal to|at least|at most)\b",
        key
    ):
        return True

    if re.search(r"\b(?:values|categories)$", key):
        return True

    return False


def referenced_meanings(question, meanings):

    # Ignore explicitly quoted values.
    text = re.sub(
        r"""(?<!\w)(?:"[^"]*"|'[^']*')(?!\w)""",
        " ",
        question
    )

    text = normalize_text(text)

    matches = []

    for column, meaning in meanings.items():

        key = normalize_text(meaning)

        if re.search(
            r"(?<!\w)" + re.escape(key) + r"(?!\w)",
            text
        ):
            matches.append((column, meaning))

    return matches


def guard_reserved_meanings(question, meanings):

    for column, meaning in referenced_meanings(
        question, meanings
    ):
        if is_reserved_meaning(meaning):
            raise ValueError(
                "Please clarify. A saved column meaning "
                "overlaps with query terminology. "
                "Use the original column name or "
                "choose a more descriptive meaning."
            )


def guard_alias_fallback(question, meanings):

    if referenced_meanings(question, meanings):
        raise ValueError(
            "Please clarify. This question uses a saved "
            "column meaning in an unsupported format. "
            "Try a simpler question or use the "
            "original column name."
        )
