
from io import BytesIO
from openpyxl import load_workbook
from excel_security_engine import validate_excel_archive


def inspect_excel_formulas(content, sheet_name, header_row=1):

    validate_excel_archive(content)

    formulas = None
    values = None

    formula_count = 0
    cached_count = 0
    missing_count = 0
    error_count = 0

    missing_examples = []
    error_examples = []

    try:
        formulas = load_workbook(
            BytesIO(content),
            data_only=False,
            read_only=True,
            keep_links=False
        )

        values = load_workbook(
            BytesIO(content),
            data_only=True,
            read_only=True,
            keep_links=False
        )

        if sheet_name not in formulas.sheetnames:
            raise ValueError("Worksheet not found.")

        formula_sheet = formulas[sheet_name]
        value_sheet = values[sheet_name]

        formula_rows = formula_sheet.iter_rows(
            min_row=header_row + 1
        )

        value_rows = value_sheet.iter_rows(
            min_row=header_row + 1
        )

        for formula_row, value_row in zip(
            formula_rows, value_rows
        ):
            for formula_cell, value_cell in zip(
                formula_row, value_row
            ):
                if formula_cell.data_type != "f":
                    continue

                formula_count += 1

                if value_cell.data_type == "e":
                    error_count += 1

                    if len(error_examples) < 10:
                        error_examples.append(
                            formula_cell.coordinate
                        )

                elif value_cell.value is None:
                    missing_count += 1

                    if len(missing_examples) < 10:
                        missing_examples.append(
                            formula_cell.coordinate
                        )

                else:
                    cached_count += 1

        warnings = []

        if missing_count:
            warnings.append(
                f"{missing_count} formula cells have no "
                "saved calculated result. Analysis may be "
                "incomplete. Recalculate and save the "
                "workbook before uploading again."
            )

        if error_count:
            warnings.append(
                f"{error_count} formula cells contain "
                "Excel calculation errors."
            )

        if cached_count:
            warnings.append(
                "Saved formula results are used. "
                "Their freshness cannot be verified."
            )

        return {
            "formula_count": formula_count,
            "cached_count": cached_count,
            "missing_count": missing_count,
            "error_count": error_count,
            "missing_examples": missing_examples,
            "error_examples": error_examples,
            "warnings": warnings
        }

    finally:
        if formulas is not None:
            formulas.close()

        if values is not None:
            values.close()
