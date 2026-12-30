import pandas as pd
import numpy as np

from analytics_engine import detect_identifiers


def generate_scatter_data(df, x_column, y_column):

    identifiers = detect_identifiers(df)

    numeric_columns = [
        col for col in df.select_dtypes(include="number").columns
        if col not in identifiers
    ]

    if x_column not in numeric_columns:
        raise ValueError("Invalid X-axis column.")

    if y_column not in numeric_columns:
        raise ValueError("Invalid Y-axis column.")

    if x_column == y_column:
        raise ValueError("Select two different columns.")

    data = df[[x_column, y_column]].copy()

    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.dropna()

    valid_records = len(data)

    if valid_records == 0:
        raise ValueError("No valid numerical pairs found.")

    correlation = data[x_column].corr(data[y_column])

    if valid_records > 2000:
        data = data.sample(n=2000, random_state=42)

    points = [
        {"x": float(x), "y": float(y)}
        for x, y in data.itertuples(index=False, name=None)
    ]

    return {
        "x_column": x_column,
        "y_column": y_column,
        "total_records": len(df),
        "valid_records": valid_records,
        "displayed_points": len(points),
        "excluded_records": len(df) - valid_records,
        "sampled": valid_records > 2000,
        "correlation": (
            round(float(correlation), 4)
            if pd.notna(correlation) and np.isfinite(correlation)
            else None
        ),
        "points": points
    }
