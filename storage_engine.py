import logging
import os
import tempfile
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

from dataset_engine import load_dataset, MAX_FILE_SIZE


# Storage location
STORAGE_DIR = (
    Path(__file__).resolve().parent
    / "storage"
    / "datasets"
)

STORAGE_DIR.mkdir(parents=True, exist_ok=True)


# Save original dataset
def validate_identifier_metadata(
    extension, sheet, header, policy, report
):
    if (
        extension != ".xlsx"
        or sheet is None
        or header is None
        or policy not in ("zero_pad_v1", "zero_pad_v2")
        or not isinstance(report, dict)
    ):
        raise ValueError("Invalid identifier metadata.")

    count = report.get("restored_cells")
    columns = report.get("restored_columns")

    if type(count) is not int or count < 0:
        raise ValueError("Invalid identifier restoration count.")

    if (
        not isinstance(columns, list)
        or len(columns) > 16384
        or any(
            not isinstance(column, str)
            or len(column) > 32767
            for column in columns
        )
    ):
        raise ValueError("Invalid identifier column metadata.")

    if len(set(columns)) != len(columns):
        raise ValueError("Duplicate identifier column metadata.")

    if count < len(columns) or bool(count) != bool(columns):
        raise ValueError("Inconsistent identifier metadata.")


def validate_blank_row_metadata(
    extension, sheet, header, policy, report
):
    if (
        extension != ".xlsx"
        or sheet is None
        or header is None
        or policy != "safe_v1"
        or not isinstance(report, dict)
    ):
        raise ValueError("Invalid blank row metadata.")

    keys = (
        "original_records",
        "retained_records",
        "removed_blank_rows",
        "formula_rows_protected"
    )

    for key in keys:
        value = report.get(key)
        if type(value) is not int or value < 0:
            raise ValueError("Invalid blank row statistics.")

    if (
        report["original_records"]
        != report["retained_records"] + report["removed_blank_rows"]
        or report["formula_rows_protected"] > report["retained_records"]
    ):
        raise ValueError("Inconsistent blank row statistics.")


def validate_formula_report(report):
    if not isinstance(report, dict):
        raise ValueError("Invalid formula metadata.")

    keys = (
        "formula_count",
        "cached_count",
        "missing_count",
        "error_count"
    )

    for key in keys:
        value = report.get(key)
        if type(value) is not int or value < 0:
            raise ValueError("Invalid formula count.")

    if report["formula_count"] != (
        report["cached_count"]
        + report["missing_count"]
        + report["error_count"]
    ):
        raise ValueError("Inconsistent formula metadata.")

    for key in ("missing_examples", "error_examples", "warnings"):
        items = report.get(key)

        if not isinstance(items, list) or len(items) > 10:
            raise ValueError("Invalid formula report details.")

        if any(
            not isinstance(item, str) or len(item) > 500
            for item in items
        ):
            raise ValueError("Invalid formula report text.")

    return report


def save_dataset(
    file_content, filename,
    sheet_name=None, header_row=None,
    formula_report=None,
    blank_row_policy=None,
    blank_row_report=None,
    identifier_policy=None,
    identifier_report=None
):

    if not file_content:
        raise ValueError("Dataset is empty.")

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError("Dataset exceeds the size limit.")

    extension = Path(filename).suffix.lower()

    if extension not in [".csv", ".xlsx"]:
        raise ValueError("Unsupported file format.")

    dataset_id = uuid.uuid4().hex
    dataset_folder = STORAGE_DIR / dataset_id

    stored_filename = f"original{extension}"

    metadata = {
        "dataset_id": dataset_id,
        "filename": Path(filename).name,
        "stored_filename": stored_filename,
        "file_size_bytes": len(file_content),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    if sheet_name is not None:
        if extension != ".xlsx" or not isinstance(sheet_name, str) or not sheet_name:
            raise ValueError("Invalid worksheet metadata.")
        metadata["sheet_name"] = sheet_name

    if header_row is not None:
        if (
            extension != ".xlsx"
            or type(header_row) is not int
            or not 1 <= header_row <= 30
            or sheet_name is None
        ):
            raise ValueError("Invalid header row metadata.")

        metadata["header_row"] = header_row

    if blank_row_policy is not None or blank_row_report is not None:
        validate_blank_row_metadata(
            extension, sheet_name, header_row,
            blank_row_policy, blank_row_report
        )
        metadata["blank_row_policy"] = blank_row_policy
        metadata["blank_row_report"] = blank_row_report

    if identifier_policy is not None or identifier_report is not None:
        validate_identifier_metadata(
            extension, sheet_name, header_row,
            identifier_policy, identifier_report
        )
        metadata["identifier_policy"] = identifier_policy
        metadata["identifier_report"] = identifier_report

    if formula_report is not None:
        if (
            extension != ".xlsx"
            or sheet_name is None
            or header_row is None
        ):
            raise ValueError("Invalid Excel formula metadata.")

        metadata["formula_report"] = validate_formula_report(
            formula_report
        )

    with tempfile.TemporaryDirectory(
        prefix=".upload-", dir=STORAGE_DIR
    ) as temporary:

        staging = Path(temporary) / "dataset"
        staging.mkdir()

        with (staging / stored_filename).open("wb") as file:
            file.write(file_content)
            file.flush()
            os.fsync(file.fileno())

        with (staging / "metadata.json").open(
            "w", encoding="utf-8"
        ) as file:
            json.dump(metadata, file, indent=4)
            file.flush()
            os.fsync(file.fileno())

        if dataset_folder.exists():
            raise FileExistsError("Dataset ID collision.")

        staging.rename(dataset_folder)

    return metadata


# Retrieve dataset metadata
def get_dataset_metadata(dataset_id):

    try:
        dataset_id = uuid.UUID(dataset_id).hex
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid dataset ID.")

    root = STORAGE_DIR.resolve()
    folder = root / dataset_id
    metadata_path = folder / "metadata.json"

    if folder.is_symlink() or metadata_path.is_symlink():
        raise ValueError("Unsafe dataset storage path.")

    if not metadata_path.is_file():
        raise FileNotFoundError("Dataset not found.")

    try:
        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )
    except (ValueError, UnicodeError) as error:
        raise ValueError("Invalid dataset metadata.") from error

    if not isinstance(metadata, dict):
        raise ValueError("Invalid dataset metadata.")

    if metadata.get("dataset_id") != dataset_id:
        raise ValueError("Dataset ID mismatch.")

    stored = metadata.get("stored_filename")
    filename = metadata.get("filename")

    if stored not in ("original.csv", "original.xlsx"):
        raise ValueError("Invalid stored filename.")

    if not isinstance(filename, str):
        raise ValueError("Invalid original filename.")

    if Path(filename).suffix.lower() != Path(stored).suffix:
        raise ValueError("Dataset format mismatch.")

    sheet = metadata.get("sheet_name")
    header = metadata.get("header_row")

    if sheet is not None:
        if (
            stored != "original.xlsx"
            or not isinstance(sheet, str)
            or not sheet
        ):
            raise ValueError("Invalid worksheet metadata.")

    if header is not None:
        if (
            stored != "original.xlsx"
            or sheet is None
            or type(header) is not int
            or not 1 <= header <= 30
        ):
            raise ValueError("Invalid header row metadata.")

    if "formula_report" in metadata:
        if (
            stored != "original.xlsx"
            or sheet is None
            or header is None
        ):
            raise ValueError("Invalid Excel formula metadata.")

        validate_formula_report(metadata["formula_report"])

    if "blank_row_policy" in metadata or "blank_row_report" in metadata:
        validate_blank_row_metadata(
            Path(stored).suffix, sheet, header,
            metadata.get("blank_row_policy"),
            metadata.get("blank_row_report")
        )

    if "identifier_policy" in metadata or "identifier_report" in metadata:
        validate_identifier_metadata(
            Path(stored).suffix, sheet, header,
            metadata.get("identifier_policy"),
            metadata.get("identifier_report")
        )

    size = metadata.get("file_size_bytes")

    if type(size) is not int or not 0 < size <= MAX_FILE_SIZE:
        raise ValueError("Invalid dataset size metadata.")

    file_path = folder / stored

    if file_path.is_symlink():
        raise ValueError("Unsafe dataset file path.")

    if not file_path.is_file():
        raise FileNotFoundError("Dataset file not found.")

    if file_path.stat().st_size != size:
        raise ValueError("Stored dataset size mismatch.")

    return metadata


# Load saved dataset
def get_dataset(dataset_id):

    metadata = get_dataset_metadata(dataset_id)

    file_path = (
        STORAGE_DIR.resolve()
        / metadata["dataset_id"]
        / metadata["stored_filename"]
    )

    with file_path.open("rb") as file:
        content = file.read(MAX_FILE_SIZE + 1)

    if len(content) != metadata["file_size_bytes"]:
        raise ValueError("Stored dataset size mismatch.")

    return load_dataset(
        content,
        metadata["filename"],
        sheet_name=metadata.get("sheet_name"),
        header_row=metadata.get("header_row"),
        blank_row_policy=metadata.get("blank_row_policy"),
        identifier_policy=metadata.get("identifier_policy")
    )


# List all saved datasets
def list_datasets():

    datasets = []

    for folder in STORAGE_DIR.iterdir():

        if folder.name.startswith(".") or folder.is_symlink():
            continue

        if not folder.is_dir():
            continue

        try:
            if uuid.UUID(folder.name).hex != folder.name:
                continue

            metadata = get_dataset_metadata(folder.name)

            created = metadata.get("created_at")

            if not isinstance(created, str):
                raise ValueError("Invalid creation timestamp.")

            parsed = datetime.fromisoformat(created)

            if parsed.tzinfo is None:
                raise ValueError("Missing timestamp timezone.")

            datasets.append((parsed, metadata))

        except (ValueError, OSError) as error:
            logging.getLogger(__name__).warning("Skipped an invalid dataset entry.")

    datasets.sort(key=lambda item: item[0], reverse=True)

    return [metadata for _, metadata in datasets]
