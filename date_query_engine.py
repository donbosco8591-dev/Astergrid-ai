import re
import calendar
import pandas as pd

from query_router import (
    normalize_text,
    quote_identifier,
    is_numeric
)


MONTHS = {
    name.lower(): number
    for number, name in enumerate(calendar.month_name)
    if name
}


def detect_date_format(series):
    series = series.dropna()

    if series.empty:
        return None

    if pd.api.types.is_datetime64_any_dtype(series):
        return "iso"

    if pd.api.types.is_numeric_dtype(series):
        return None

    values = series.astype(str).str.strip()

    iso_pattern = (
        r"\d{4}-\d{2}-\d{2}"
        r"(?:[ T]\d{1,2}:\d{2}"
        r"(?::\d{2}(?:\.\d+)?)?)?"
    )

    if values.str.fullmatch(iso_pattern).all():
        parsed = pd.to_datetime(
            values, format="ISO8601", errors="coerce"
        )

        if parsed.notna().all():
            return "iso"

        return None

    slash_pattern = (
        r"\d{1,2}/\d{1,2}/\d{4}"
        r"(?: \d{1,2}:\d{2}(?::\d{2})?)?"
    )

    if not values.str.fullmatch(slash_pattern).all():
        return None

    date_parts = (
        values.str.split(" ").str[0]
        .str.split("/", expand=True)
        .astype(int)
    )

    first = date_parts[0]
    second = date_parts[1]

    month_first = (
        first.between(1, 12).all()
        and second.between(1, 31).all()
        and (second > 12).any()
    )

    day_first = (
        second.between(1, 12).all()
        and first.between(1, 31).all()
        and (first > 12).any()
    )

    if month_first == day_first:
        return None

    date_only = values.str.split(" ").str[0]

    parsed = pd.to_datetime(
        date_only,
        format="%m/%d/%Y" if month_first else "%d/%m/%Y",
        errors="coerce"
    )

    if not parsed.notna().all():
        return None

    has_time = values.str.contains(" ")

    if has_time.any():
        time_parts = (
            values[has_time].str.split(" ").str[1]
        )

        valid_time = time_parts.str.fullmatch(
            r"(?:[01]?\d|2[0-3]):[0-5]\d"
            r"(?::[0-5]\d)?"
        )

        if not valid_time.all():
            return None

    return "mdy" if month_first else "dmy"


def find_date_columns(df):
    return [
        column for column in df.columns
        if detect_date_format(df[column]) is not None
    ]




def looks_like_date_column(series):

    values = series.dropna()

    if values.empty:
        return False

    if pd.api.types.is_datetime64_any_dtype(values):
        return True

    if pd.api.types.is_numeric_dtype(values):
        return False

    values = values.astype(str).str.strip()

    pattern = (
        r"(?:[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}"
        r"|[0-9]{1,2}/[0-9]{1,2}/[0-9]{4})"
        r"(?:[ T].*)?"
    )

    return bool(
        values.str.fullmatch(pattern).mean() >= 0.8
    )


def build_date_expression(column, date_format):
    if date_format == "iso":
        return f"DATE(SUBSTR(TRIM({column}), 1, 10))"

    if date_format not in ("mdy", "dmy"):
        return None

    value = f"TRIM({column})"

    # Find slash positions.
    first_slash = f"INSTR({value}, '/')"
    remainder = f"SUBSTR({value}, {first_slash} + 1)"
    second_slash = f"INSTR({remainder}, '/')"

    first = f"SUBSTR({value}, 1, {first_slash} - 1)"
    second = f"SUBSTR({remainder}, 1, {second_slash} - 1)"
    year = f"SUBSTR({remainder}, {second_slash} + 1, 4)"

    if date_format == "mdy":
        month, day = first, second
    else:
        day, month = first, second

    month = f"SUBSTR('0' || {month}, -2)"
    day = f"SUBSTR('0' || {day}, -2)"

    return (
        f"DATE({year} || '-' || "
        f"{month} || '-' || {day})"
    )


def get_date_range(period):

    period = period.lower().strip()

    year_match = re.fullmatch(r"\d{4}", period)

    month_match = re.fullmatch(
        r"([a-z]+)\s+(\d{4})", period
    )

    if year_match:

        year = int(period)

        if not 1 <= year <= 9998:
            return None

        return (
            f"{year:04d}-01-01",
            f"{year + 1:04d}-01-01"
        )

    if month_match:

        month = MONTHS.get(month_match.group(1))
        year = int(month_match.group(2))

        if month is None or not 1 <= year <= 9998:
            return None

        next_month = month + 1
        next_year = year

        if next_month == 13:
            next_month = 1
            next_year += 1

        return (
            f"{year:04d}-{month:02d}-01",
            f"{next_year:04d}-{next_month:02d}-01"
        )

    return None



def get_advanced_date_range(period):

    from datetime import date, timedelta

    period = period.lower().strip()

    quarter = re.fullmatch(
        r"q([1-4])\s+(\d{4})", period
    )

    if quarter:
        q, year = map(int, quarter.groups())
        month = (q - 1) * 3 + 1
        start = date(year, month, 1)
        end = (
            date(year + 1, 1, 1)
            if q == 4 else date(year, month + 3, 1)
        )
        return start.isoformat(), end.isoformat()

    def parse_day(value):
        value = value.strip()

        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value)

        match = re.fullmatch(
            r"(\d{1,2})\s+([a-z]+)\s+(\d{4})",
            value
        )

        if match:
            day, month, year = match.groups()
            if month in MONTHS:
                return date(
                    int(year), MONTHS[month], int(day)
                )

        return None

    range_match = re.fullmatch(
        r"(?:between\s+)?(.+?)\s+(?:and|to)\s+(.+)",
        period
    )

    if range_match:

        left, right = range_match.groups()

        start_day = parse_day(left)
        end_day = parse_day(right)

        if start_day and end_day:

            if start_day > end_day:
                raise ValueError(
                    "Please clarify. Start date must "
                    "not be after end date."
                )

            return (
                start_day.isoformat(),
                (end_day + timedelta(days=1)).isoformat()
            )

        month_range = re.fullmatch(
            r"([a-z]+)(?:\s+(\d{4}))?",
            left
        )

        end_month = re.fullmatch(
            r"([a-z]+)\s+(\d{4})",
            right
        )

        if month_range and end_month:

            first, first_year = month_range.groups()
            last, last_year = end_month.groups()

            if first in MONTHS and last in MONTHS:

                start = get_date_range(
                    f"{first} {first_year or last_year}"
                )
                end = get_date_range(
                    f"{last} {last_year}"
                )

                if start and end:

                    if start[0] >= end[1]:
                        raise ValueError(
                            "Please clarify. Invalid month range."
                        )

                    return start[0], end[1]

    day = parse_day(period)

    if day:
        return (
            day.isoformat(),
            (day + timedelta(days=1)).isoformat()
        )

    return get_date_range(period)


def route_date_question(question, schema, df):

    text = question.strip().rstrip("?.!")

    count_match = re.fullmatch(
        r"how many (?:records|rows|orders) "
        r"are from (.+)",
        text,
        re.IGNORECASE
    )

    aggregate_match = re.fullmatch(
        r"(?:what is the )?"
        r"(total|average|lowest|highest) "
        r"(.+?) (?:for|in|on|from|between) (.+)",
        text,
        re.IGNORECASE
    )

    if count_match:

        period = count_match.group(1)
        operation = "count"
        expression = "COUNT(*)"

    elif aggregate_match:

        operation = aggregate_match.group(1).lower()
        requested = normalize_text(
            aggregate_match.group(2)
        )
        period = aggregate_match.group(3)

        columns = [
            col for col in schema
            if normalize_text(col["name"]) == requested
            and is_numeric(col)
        ]

        if len(columns) != 1:
            return None

        functions = {
            "total": "SUM",
            "average": "AVG",
            "lowest": "MIN",
            "highest": "MAX"
        }

        column = quote_identifier(columns[0]["name"])

        expression = f"{functions[operation]}({column})"

    else:
        return None

    selected_column = None

    selection = re.fullmatch(
        r"(.+?)\s+using\s+(.+)",
        period,
        re.IGNORECASE
    )

    if selection:
        period, selected_column = selection.groups()

    try:
        date_range = get_advanced_date_range(period)
    except (ValueError, OverflowError) as exc:
        raise ValueError(
            "Please clarify. Invalid date or date range."
        ) from exc

    if date_range is None:
        return None

    candidate_columns = list(df.columns)

    if selected_column is not None:

        candidate_columns = [
            name for name in df.columns
            if normalize_text(str(name))
            == normalize_text(selected_column)
        ]

        if len(candidate_columns) != 1:
            raise ValueError(
                "Please clarify. Select one existing date column."
            )

    detected_columns = []

    for name in candidate_columns:
        detected_format = detect_date_format(df[name])

        if detected_format is not None:
            detected_columns.append((name, detected_format))

    valid_names = {
        name for name, _ in detected_columns
    }

    uncertain_columns = [
        name for name in candidate_columns
        if name not in valid_names
        and looks_like_date_column(df[name])
    ]

    candidates = [
        name for name, _ in detected_columns
    ] + uncertain_columns

    if len(candidates) > 1:
        names = ", ".join(str(name) for name in candidates)
        raise ValueError(
            "Please clarify. Multiple possible date columns "
            f"were detected: {names}. "
            "Specify the date column using: using ColumnName."
        )

    if uncertain_columns:
        names = ", ".join(
            str(name) for name in uncertain_columns
        )
        raise ValueError(
            "Please clarify. Ambiguous, mixed or invalid "
            f"dates detected in: {names}. "
            "Convert dates to YYYY-MM-DD before calculating."
        )

    if len(detected_columns) != 1:
        raise ValueError(
            "Please clarify. No supported date column found."
        )

    name, date_format = detected_columns[0]
    date_column = quote_identifier(name)

    date_expression = build_date_expression(
        date_column, date_format
    )

    if date_expression is None:
        return None

    start, end = date_range

    return {
        "method": "deterministic",
        "operation": operation,
        "query": (
            f"SELECT {expression} AS Result "
            "FROM dataset "
            f"WHERE {date_expression} >= '{start}' "
            f"AND {date_expression} < '{end}'"
        )
    }
