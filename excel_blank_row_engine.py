
import pandas as pd
from io import BytesIO
from openpyxl import load_workbook
from excel_security_engine import validate_excel_archive


def is_blank_cell(value):
    if isinstance(value, str):
        return not value.strip()

    return bool(pd.isna(value))


def remove_excel_blank_rows(df, content, sheet_name, header_row=1):

    validate_excel_archive(content)

    workbook = load_workbook(
        BytesIO(content),
        data_only=False,
        read_only=True,
        keep_links=False
    )

    try:
        sheet = workbook[sheet_name]
        sheet.reset_dimensions()

        protected_rows = set()
        meaningful_rows = set()

        for row_number, row in enumerate(
            sheet.iter_rows(min_row=header_row + 1),
            start=header_row + 1
        ):
            index = row_number - header_row - 1

            if any(
                cell.data_type == "f"
                for cell in row
            ):
                protected_rows.add(index)

            if any(
                cell.data_type in ("f", "e")
                or not is_blank_cell(cell.value)
                for cell in row
            ):
                meaningful_rows.add(index)

        if meaningful_rows and max(meaningful_rows) >= len(df):
            raise ValueError(
                "Some worksheet records have no readable values. "
                "Recalculate and save the workbook before uploading."
            )

        keep = []

        for index, row in enumerate(
            df.itertuples(index=False, name=None)
        ):
            blank = all(is_blank_cell(value) for value in row)

            keep.append(
                not blank
                or index in protected_rows
                or index in meaningful_rows
            )

        result = df.loc[keep].reset_index(drop=True)

        report = {
            "original_records": len(df),
            "retained_records": len(result),
            "removed_blank_rows": len(df) - len(result),
            "formula_rows_protected": len(protected_rows)
        }

        return result, report

    finally:
        workbook.close()
