
import re
import math
from io import BytesIO
from openpyxl import load_workbook
from excel_security_engine import validate_excel_archive


def is_identifier_column(name):

    name = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1_\2",
        str(name)
    ).lower()

    tokens = re.findall(r"[a-z0-9]+", name)

    if any(
        token in ("id", "identifier", "code", "sku",
                  "barcode", "isbn", "zip", "pincode")
        for token in tokens
    ):
        return True

    compact = "".join(tokens)

    return compact in {
        "employeeid", "customerid", "productid",
        "productcode", "stockcode", "accountnumber",
        "accountno", "invoicenumber", "invoiceno",
        "ordernumber", "orderno", "postalcode",
        "zipcode", "phonenumber", "mobilenumber",
        "patientid", "studentid", "transactionid"
    }


def normalize_identifier_value(value):

    if (
        type(value) in (int, float)
        and math.isfinite(value)
        and 0 <= value < 10**15
        and int(value) == value
    ):
        return str(int(value))

    return value


def preserve_excel_identifiers_v2(
    df, content, sheet_name, header_row=1
):

    result, report = preserve_excel_identifiers(
        df, content, sheet_name, header_row
    )

    restored = set(report["restored_columns"])

    for column in result.columns:
        if str(column) in restored:
            result[column] = result[column].map(
                normalize_identifier_value
            )

    return result, report


def preserve_excel_identifiers(
    df, content, sheet_name, header_row=1
):

    validate_excel_archive(content)

    result = df.copy()
    restored_cells = 0
    restored_columns = set()

    positions = {
        index for index, column in enumerate(df.columns)
        if is_identifier_column(column)
    }

    if not positions:
        return result, {
            "restored_cells": 0,
            "restored_columns": []
        }

    workbook = load_workbook(
        BytesIO(content),
        read_only=True,
        data_only=True,
        keep_links=False
    )

    try:
        sheet = workbook[sheet_name]
        sheet.reset_dimensions()

        for row_index, row in enumerate(
            sheet.iter_rows(
                min_row=header_row + 1,
                max_row=header_row + len(df),
                max_col=len(df.columns)
            )
        ):
            for col_index in positions:

                if col_index >= len(row):
                    continue

                cell = row[col_index]
                value = cell.value

                if type(value) not in (int, float):
                    continue

                if (
                    not math.isfinite(value)
                    or value < 0
                    or int(value) != value
                    or value >= 10**15
                ):
                    continue

                fmt = cell.number_format or ""

                if not re.fullmatch(r"0{2,30}", fmt):
                    continue

                original = str(int(value))
                formatted = original.zfill(len(fmt))

                if formatted == original:
                    continue

                column = result.columns[col_index]

                if column not in restored_columns:
                    result[column] = result[column].astype(object)
                    restored_columns.add(column)

                result.iat[row_index, col_index] = formatted
                restored_cells += 1

        return result, {
            "restored_cells": restored_cells,
            "restored_columns": sorted(
                str(column) for column in restored_columns
            )
        }

    finally:
        workbook.close()
