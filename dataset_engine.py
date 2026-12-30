import pandas as pd
from missing_value_engine import detect_missing_markers
import json
from pathlib import Path
from io import BytesIO
from excel_security_engine import validate_excel_archive


MAX_FILE_SIZE = 50 * 1024 * 1024


class WorksheetChoice(ValueError):
    def __init__(self, sheets):
        super().__init__("Choose a worksheet to analyze.")
        self.sheets = sheets


from excel_header_engine import inspect_excel_headers
from excel_formula_engine import inspect_excel_formulas
from excel_blank_row_engine import remove_excel_blank_rows
from excel_identifier_engine import (
    preserve_excel_identifiers,
    preserve_excel_identifiers_v2
)


class HeaderChoice(ValueError):
    def __init__(self, sheet, recommendation, preview):
        super().__init__("Please confirm the header row.")
        self.sheet = sheet
        self.recommendation = recommendation
        self.preview = preview


def _read_workbook(
    content, sheet_name, new_upload,
    header_row=None, blank_row_policy=None,
    identifier_policy=None
):
    validate_excel_archive(content)
    try:
        with pd.ExcelFile(BytesIO(content), engine="openpyxl") as book:
            visible = [s.title for s in book.book.worksheets
                       if s.sheet_state == "visible"]
            if sheet_name is None and not new_upload:
                # Previously saved workbooks used the first worksheet.
                selected = book.sheet_names[0]
            else:
                if not visible:
                    raise ValueError("No visible worksheets found.")
                if sheet_name is None and len(visible) > 1:
                    raise WorksheetChoice(visible)
                selected = visible[0] if sheet_name is None else sheet_name
                if not isinstance(selected, str) or selected not in visible:
                    raise ValueError("Choose an existing visible worksheet.")
            if header_row is not None:
                if type(header_row) is not int or not 1 <= header_row <= 30:
                    raise ValueError("Header row must be between 1 and 30.")

            if new_upload or header_row is not None:
                preview = pd.read_excel(
                    book, sheet_name=selected,
                    header=None, nrows=30, dtype=object,
                    keep_default_na=False, na_values=[""]
                )

                if header_row is None:
                    recommendation = inspect_excel_headers(preview)

                    if recommendation["requires_confirmation"]:
                        rows = [
                            [
                                None if pd.isna(v) else str(v)[:200]
                                for v in row
                            ]
                            for row in preview.iloc[:, :20].values.tolist()
                        ]

                        raise HeaderChoice(
                            selected, recommendation, rows
                        )

                    header_row = recommendation["recommended_header_row"]

                if header_row > len(preview):
                    raise ValueError("Selected header row does not exist.")

                if not any(
                    pd.notna(v) and str(v).strip()
                    for v in preview.iloc[header_row - 1]
                ):
                    raise ValueError("Selected header row is empty.")

            effective_header = header_row or 1

            result = pd.read_excel(
                book, sheet_name=selected,
                header=effective_header - 1, dtype=object,
                keep_default_na=False, na_values=[""]
            ).infer_objects()

            if new_upload or identifier_policy in ("zero_pad_v1", "zero_pad_v2"):
                effective_policy = (
                    "zero_pad_v2" if new_upload else identifier_policy
                )

                identifier_engine = (
                    preserve_excel_identifiers_v2
                    if effective_policy == "zero_pad_v2"
                    else preserve_excel_identifiers
                )

                result, identifier_report = identifier_engine(
                    result, content, selected, effective_header
                )
                result.attrs["astergrid_identifier_policy"] = effective_policy
                result.attrs["astergrid_identifier_report"] = identifier_report

            if new_upload or blank_row_policy == "safe_v1":
                result, blank_report = remove_excel_blank_rows(
                    result, content, selected, effective_header
                )
                result = result.infer_objects()
                result.attrs["astergrid_blank_row_policy"] = "safe_v1"
                result.attrs["astergrid_blank_row_report"] = blank_report

            result.attrs["astergrid_header_row"] = effective_header
            result.attrs["astergrid_sheet"] = selected

            if new_upload:
                formula_report = inspect_excel_formulas(
                    content,
                    selected,
                    effective_header
                )

                result.attrs["astergrid_formula_report"] = formula_report

            return result
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Cannot read workbook. Check the XLSX file and try again.") from exc


def load_dataset(
    file_content, filename, sheet_name=None, *,
    new_upload=False, header_row=None,
    blank_row_policy=None, identifier_policy=None
):
    if identifier_policy not in (None, "zero_pad_v1", "zero_pad_v2"):
        raise ValueError("Unsupported identifier policy.")

    if blank_row_policy not in (None, "safe_v1"):
        raise ValueError("Unsupported blank row policy.")

    if not file_content:
        raise ValueError("The uploaded file is empty.")

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError("File size exceeds the 50 MB limit.")

    extension = Path(filename).suffix.lower()

    if extension == ".csv":
        if sheet_name is not None or header_row is not None or blank_row_policy is not None or identifier_policy is not None:
            raise ValueError("Excel selection options are not supported for CSV files.")
        try:
            df = pd.read_csv(
                BytesIO(file_content),
                keep_default_na=False,
                na_values=[""]
            )
        except UnicodeDecodeError:
            df = pd.read_csv(
                BytesIO(file_content),
                encoding="latin1",
                keep_default_na=False,
                na_values=[""]
            )

    elif extension == ".xlsx":
        df = _read_workbook(
            file_content, sheet_name, new_upload,
            header_row, blank_row_policy, identifier_policy
        )

    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    if df.empty:
        raise ValueError("The dataset contains no records.")

    return df


def analyze_dataset(df):

    rows, columns = df.shape

    missing_marker_report = detect_missing_markers(df)

    missing_values = int(df.isnull().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    total_cells = rows * columns

    missing_percentage = (
        missing_values / total_cells
    ) * 100

    duplicate_percentage = (
        duplicate_rows / rows
    ) * 100

    completeness = 100 - missing_percentage
    uniqueness = 100 - duplicate_percentage

    quality_score = round(
        (completeness * 0.7) +
        (uniqueness * 0.3),
        2
    )

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string"]
    ).columns.tolist()

    column_details = []

    for column in df.columns:

        column_details.append({
            "name": str(column),
            "data_type": str(df[column].dtype),
            "missing_values": int(
                df[column].isnull().sum()
            ),
            "unique_values": int(
                df[column].nunique()
            ),
            "missing_percentage": round(
                df[column].isnull().mean() * 100,
                2
            )
        })

    preview = json.loads(
        df.head(20).to_json(
            orient="records",
            date_format="iso"
        )
    )

    memory_usage = round(
        df.memory_usage(deep=True).sum()
        / (1024 * 1024),
        2
    )

    return {
        "total_rows": int(rows),
        "total_columns": int(columns),
        "missing_values": missing_values,
        "potential_missing_values": missing_marker_report["potential_missing"],
        "missing_marker_report": missing_marker_report,
        "duplicate_rows": duplicate_rows,
        "missing_percentage": round(
            missing_percentage, 2
        ),
        "duplicate_percentage": round(
            duplicate_percentage, 2
        ),
        "quality_score": quality_score,
        "completeness": round(completeness, 2),
        "uniqueness": round(uniqueness, 2),
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "column_details": column_details,
        "memory_usage_mb": memory_usage,
        "preview": preview
    }