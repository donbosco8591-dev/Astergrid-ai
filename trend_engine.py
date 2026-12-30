import pandas as pd
import numpy as np

from analytics_engine import detect_identifiers


def detect_date_columns(df):

    date_columns = []

    for column in df.columns:

        values = df[column].dropna()

        if values.empty:
            continue

        if pd.api.types.is_datetime64_any_dtype(values):
            date_columns.append(column)
            continue

        if pd.api.types.is_numeric_dtype(values):
            continue

        sample = values.sample(
            n=min(len(values), 1000),
            random_state=42
        )

        text = sample.astype(str)

        date_like = text.str.contains(
            r"\d{4}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}",
            regex=True
        )

        if date_like.mean() < 0.8:
            continue

        parsed = pd.to_datetime(
            sample,
            errors="coerce",
            format="mixed",
            utc=True
        )

        if parsed.notna().mean() >= 0.8:
            date_columns.append(column)

    return date_columns


def generate_trend_data(
    df,
    date_column,
    value_column,
    frequency="monthly",
    aggregation="sum"
):

    frequencies = {
        "daily": "D",
        "weekly": "W",
        "monthly": "M",
        "quarterly": "Q",
        "yearly": "Y"
    }

    if frequency not in frequencies:
        raise ValueError("Invalid time frequency.")

    if aggregation not in ["sum", "mean", "count"]:
        raise ValueError("Invalid aggregation method.")

    if date_column not in df.columns:
        raise ValueError("Invalid date column.")

    if pd.api.types.is_numeric_dtype(df[date_column]):
        raise ValueError("Select a valid date column.")

    numeric_columns = [
        col for col in df.select_dtypes(include="number").columns
        if col not in detect_identifiers(df)
    ]

    if value_column not in numeric_columns:
        raise ValueError("Invalid numerical column.")

    data = pd.DataFrame({
        "date": pd.to_datetime(
            df[date_column],
            errors="coerce",
            format="mixed",
            utc=True
        ).dt.tz_convert(None),

        "value": df[value_column].replace(
            [np.inf, -np.inf], np.nan
        )
    })

    data = data.dropna()

    if data.empty:
        raise ValueError("No valid records for trend analysis.")

    data["period"] = data["date"].dt.to_period(
        frequencies[frequency]
    )

    grouped = (
        data.groupby("period")["value"]
        .agg(aggregation)
        .sort_index()
    )

    if not np.isfinite(grouped.to_numpy()).all():
        raise ValueError("Trend values exceed numerical limits.")

    if len(grouped) > 5000:
        raise ValueError("Select a broader time frequency.")

    points = [
        {
            "period": str(period),
            "value": round(float(value), 4)
        }
        for period, value in grouped.items()
    ]

    first_value = float(grouped.iloc[0])
    last_value = float(grouped.iloc[-1])

    growth = None

    if len(grouped) > 1 and first_value > 0:
        growth = round(
            ((last_value - first_value) / first_value) * 100,
            2
        )

    return {
        "date_column": date_column,
        "value_column": value_column,
        "frequency": frequency,
        "aggregation": aggregation,

        "total_records": len(df),
        "valid_records": len(data),
        "excluded_records": len(df) - len(data),

        "total_periods": len(points),
        "first_value": first_value,
        "last_value": last_value,
        "growth_percentage": growth,

        "highest_period": str(grouped.idxmax()),
        "highest_value": float(grouped.max()),

        "lowest_period": str(grouped.idxmin()),
        "lowest_value": float(grouped.min()),

        "points": points
    }