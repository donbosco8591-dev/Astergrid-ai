import pandas as pd
import numpy as np

from trend_engine import detect_date_columns
from analytics_engine import detect_identifiers


def get_filter_options(df):

    options = []

    date_columns = detect_date_columns(df)
    identifiers = detect_identifiers(df)

    for column in df.columns:

        if column in identifiers:
            continue

        values = df[column].dropna()

        if values.empty:
            continue

        # Date filters
        if column in date_columns:

            dates = pd.to_datetime(
                values,
                errors="coerce",
                format="mixed",
                utc=True
            ).dropna()

            if not dates.empty:
                options.append({
                    "column": column,
                    "type": "date",
                    "minimum": dates.min().strftime("%Y-%m-%d"),
                    "maximum": dates.max().strftime("%Y-%m-%d")
                })

        # Numerical filters
        elif pd.api.types.is_numeric_dtype(values):

            values = values.replace(
                [np.inf, -np.inf], np.nan
            ).dropna()

            if not values.empty:
                options.append({
                    "column": column,
                    "type": "numeric",
                    "minimum": float(values.min()),
                    "maximum": float(values.max())
                })

        # Categorical filters
        else:

            categories = values.astype(str).unique()

            if len(categories) <= 100:

                options.append({
                    "column": column,
                    "type": "categorical",
                    "values": sorted(categories.tolist())
                })

    return options


def apply_filters(df, filters):

    filtered = df.copy()

    available = {
        item["column"]: item["type"]
        for item in get_filter_options(df)
    }

    for item in filters:

        column = item.get("column")
        filter_type = item.get("type")

        if column not in available:
            raise ValueError(
                f"Invalid filter column: {column}"
            )

        if available[column] != filter_type:
            raise ValueError(
                f"Invalid filter type for {column}"
            )

        # Categorical filtering
        if filter_type == "categorical":

            selected = item.get("values", [])

            if not isinstance(selected, list):
                raise ValueError("Expected a list of values.")

            if selected:
                mask = (
                    filtered[column].notna()
                    & filtered[column].astype(str).isin(selected)
                )

                filtered = filtered.loc[mask]

        # Numerical range filtering
        elif filter_type == "numeric":

            minimum = item.get("minimum")
            maximum = item.get("maximum")

            if minimum is not None:
                minimum = float(minimum)

                if not np.isfinite(minimum):
                    raise ValueError("Invalid minimum value.")

            if maximum is not None:
                maximum = float(maximum)

                if not np.isfinite(maximum):
                    raise ValueError("Invalid maximum value.")

            if (
                minimum is not None
                and maximum is not None
                and minimum > maximum
            ):
                raise ValueError(
                    "Minimum cannot exceed maximum."
                )

            if minimum is not None or maximum is not None:

                values = filtered[column].replace(
                    [np.inf, -np.inf], np.nan
                )

                mask = values.notna()

                if minimum is not None:
                    mask &= values >= minimum

                if maximum is not None:
                    mask &= values <= maximum

                filtered = filtered.loc[mask]

        # Date range filtering
        elif filter_type == "date":

            start = item.get("start")
            end = item.get("end")

            dates = pd.to_datetime(
                filtered[column],
                errors="coerce",
                format="mixed",
                utc=True
            ).dt.normalize()

            start_date = (
                pd.to_datetime(start, utc=True).normalize()
                if start else None
            )

            end_date = (
                pd.to_datetime(end, utc=True).normalize()
                if end else None
            )

            if (
                start_date is not None
                and end_date is not None
                and start_date > end_date
            ):
                raise ValueError(
                    "Start date cannot exceed end date."
                )

            if start_date is not None or end_date is not None:

                mask = dates.notna()

                if start_date is not None:
                    mask &= dates >= start_date

                if end_date is not None:
                    mask &= dates <= end_date

                filtered = filtered.loc[mask]

    return filtered.reset_index(drop=True)