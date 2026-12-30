import json
import os
import re
import tempfile

from storage_engine import STORAGE_DIR, get_dataset_metadata


MAX_MEANINGS = 100
MAX_FILE_BYTES = 65536


def normalize_meaning(value):
    return " ".join(
        re.sub(r"[_-]+", " ", value.casefold()).split()
    )


def meaning_path(dataset_id):
    metadata = get_dataset_metadata(dataset_id)
    folder = STORAGE_DIR.resolve() / metadata["dataset_id"]
    path = folder / "column_meanings.json"

    if folder.is_symlink() or path.is_symlink():
        raise ValueError("Unsafe column meaning storage path.")

    return path


def validate_meanings(meanings, columns):
    if not isinstance(meanings, dict):
        raise ValueError("Column meanings must be an object.")

    if len(meanings) > MAX_MEANINGS:
        raise ValueError("Maximum 100 column meanings allowed.")

    columns = [str(column) for column in columns]
    normalized_columns = {}

    for column in columns:
        key = normalize_meaning(column)
        normalized_columns.setdefault(key, []).append(column)

    validated = {}
    used = set()

    for column, meaning in meanings.items():

        if columns.count(column) != 1:
            raise ValueError("Unknown or ambiguous dataset column.")

        if not isinstance(meaning, str):
            raise ValueError("Column meaning must be text.")

        meaning = meaning.strip()

        if not meaning:
            continue

        if not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9 _-]{1,79}",
            meaning
        ):
            raise ValueError(
                "Use 2 to 80 letters, numbers, spaces, underscores or hyphens."
            )

        key = normalize_meaning(meaning)

        if key in used:
            raise ValueError("Duplicate column meaning.")

        matches = normalized_columns.get(key, [])

        if matches and matches != [column]:
            raise ValueError(
                "Meaning conflicts with an existing column name."
            )

        used.add(key)
        validated[column] = meaning

    return validated


def load_column_meanings(dataset_id, columns):
    path = meaning_path(dataset_id)

    if not path.exists():
        return {}

    if not path.is_file():
        raise ValueError("Invalid column meaning storage.")

    with path.open("rb") as file:
        content = file.read(MAX_FILE_BYTES + 1)

    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Column meaning file exceeds size limit.")

    return validate_meanings(json.loads(content), columns)


def save_column_meanings(dataset_id, meanings, columns):
    validated = validate_meanings(meanings, columns)
    path = meaning_path(dataset_id)

    content = json.dumps(
        validated, indent=2, ensure_ascii=False
    ).encode("utf-8")

    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Column meaning file exceeds size limit.")

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=".meanings-",
            delete=False
        ) as file:
            temporary = file.name
            file.write(content)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary, path)

    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)

    return validated
