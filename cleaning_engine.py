import pandas as pd
import numpy as np

from dataset_engine import analyze_dataset
from analytics_engine import detect_identifiers
import re


def protected_columns(df):
    protected = set(detect_identifiers(df))

    text_names = {
        "description", "name", "fullname",
        "firstname", "lastname", "customername",
        "productname", "address", "email",
        "comment", "comments", "notes",
        "review", "remarks", "message",
        "feedback", "title", "text"
    }

    for column in df.columns:
        raw = str(column).strip()
        name = re.sub(
            r"([a-z0-9])([A-Z])", r"\1_\2", raw
        ).lower()
        name = re.sub(r"[^a-z0-9]+", "_", name).strip("_")
        compact = name.replace("_", "")
        tokens = set(name.split("_"))

        if (
            compact in text_names
            or tokens.intersection(text_names)
            or tokens.intersection({"date", "datetime", "timestamp"})
            or compact in {"invoicedate", "orderdate", "birthdate"}
            or pd.api.types.is_datetime64_any_dtype(df[column])
        ):
            protected.add(column)

    return protected



# Smart cleaning recommendations
def get_cleaning_recommendations(df):

    recommendations = []
    protected = protected_columns(df)
    total_rows = len(df)

    for column in df.columns:

        series = df[column]
        missing = int(series.isna().sum())

        if missing == 0:
            continue

        observed = series.dropna()

        missing_pct = (
            missing / total_rows * 100
            if total_rows else 0
        )

        method = "skip"
        risk = "high"
        reason = ""
        dominant_pct = None

        if observed.empty:
            reason = (
                "No observed values available. "
                "Reliable imputation is not possible."
            )

        elif column in protected:
            reason = (
                "Protected column. Automatic filling "
                "may change important information."
            )

        elif missing_pct >= 40:
            reason = (
                "High missing percentage. Filling may "
                "introduce substantial bias."
            )

        elif missing_pct >= 20:
            risk = "medium"
            reason = (
                "Moderate missing percentage. "
                "Review the column before treatment."
            )

        elif (
            pd.api.types.is_numeric_dtype(series)
            and not pd.api.types.is_bool_dtype(series)
        ):
            finite = observed.replace(
                [np.inf, -np.inf], np.nan
            ).dropna()

            if finite.empty:
                reason = "No finite numeric values available."

            elif len(finite) < 10:
                reason = "Insufficient observed numeric values."

            else:
                method = "median"
                risk = "medium" if missing_pct >= 5 else "low"
                reason = (
                    "Median is a candidate because it "
                    "is less sensitive to extreme values. "
                    "Review before applying."
                )

        else:
            counts = observed.value_counts()

            if not counts.empty:
                dominant_pct = float(
                    counts.iloc[0] / len(observed) * 100
                )

            if (
                len(observed) >= 10
                and dominant_pct is not None
                and dominant_pct >= 70
                and observed.nunique() <= 20
            ):
                method = "mode"
                risk = "medium"
                reason = (
                    "A dominant category exists. Mode "
                    "may be considered after manual review."
                )

            else:
                risk = "medium"
                reason = (
                    "No sufficiently reliable dominant "
                    "category. Manual review recommended."
                )

        recommendations.append({
            "column": column,
            "issue": "Missing values",
            "affected_rows": missing,
            "recommended_method": method,
            "missing_percentage": round(missing_pct, 2),
            "observed_values": int(len(observed)),
            "risk_level": risk,
            "reason": reason,
            "dominant_category_percentage": (
                round(dominant_pct, 2)
                if dominant_pct is not None
                else None
            )
        })

    duplicates = int(df.duplicated().sum())

    if duplicates > 0:
        recommendations.append({
            "column": "All columns",
            "issue": "Duplicate rows",
            "affected_rows": duplicates,
            "recommended_method": "remove_duplicates",
            "risk_level": "medium",
            "reason": (
                "Review whether identical records "
                "represent legitimate repeated events."
            )
        })

    return recommendations


# Detect outliers using IQR
def detect_outliers(df):

    results = []

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    protected = protected_columns(df)

    for column in numeric_columns:

        if column in protected:
            continue

        values = df[column].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)

        iqr = q3 - q1

        if iqr == 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        mask = (
            (values < lower) |
            (values > upper)
        )

        count = int(mask.sum())

        if count > 0:

            results.append({
                "column": column,
                "outlier_count": count,
                "lower_bound": float(lower),
                "upper_bound": float(upper)
            })

    return results


# Clean dataset without modifying original
def clean_dataset(
    df,
    missing_methods=None,
    remove_duplicates=False,
    outlier_columns=None
):

    cleaned = df.copy(deep=True)
    protected = protected_columns(df)

    before = analyze_dataset(df)

    operations = []

    missing_methods = missing_methods or {}
    outlier_columns = outlier_columns or []

    # Missing value treatment
    for column, method in missing_methods.items():

        if column not in cleaned.columns:
            raise ValueError(
                f"Invalid column: {column}"
            )

        missing_before = int(
            cleaned[column].isnull().sum()
        )

        if column in protected and method in ["mean", "median", "mode"]:
            raise ValueError(
                f"Automatic filling is unsafe for protected column: {column}. "
                "Use skip or explicitly remove missing records."
            )

        if method in ["mean", "median"]:

            if not pd.api.types.is_numeric_dtype(
                cleaned[column]
            ):
                raise ValueError(
                    f"{method} requires a numeric column."
                )

            if method == "mean":
                value = cleaned[column].mean()
            else:
                value = cleaned[column].median()

            if pd.isna(value) or not np.isfinite(value):
                raise ValueError(
                    f"No valid fill value for {column}."
                )

            cleaned[column] = cleaned[column].fillna(value)

        elif method == "mode":

            modes = cleaned[column].mode()

            if modes.empty:
                raise ValueError(
                    f"No mode available for {column}."
                )

            cleaned[column] = cleaned[column].fillna(
                modes.iloc[0]
            )

        elif method == "drop":

            cleaned = cleaned.dropna(
                subset=[column]
            )

        elif method == "skip":

            continue

        else:

            raise ValueError(
                f"Unsupported method: {method}"
            )

        missing_after = int(
            cleaned[column].isnull().sum()
        )

        operations.append({
            "column": column,
            "operation": method,
            "affected_values": missing_before - missing_after
        })

    # Duplicate removal
    if remove_duplicates:

        rows_before = len(cleaned)

        cleaned = cleaned.drop_duplicates()

        operations.append({
            "operation": "remove_duplicates",
            "removed_rows": rows_before - len(cleaned)
        })

    # Outlier treatment using clipping
    for column in outlier_columns:

        if column in protected:
            raise ValueError(
                f"Outlier clipping is unsafe for protected column: {column}."
            )

        if column not in cleaned.columns:
            raise ValueError(
                f"Invalid column: {column}"
            )

        if not pd.api.types.is_numeric_dtype(
            cleaned[column]
        ):
            raise ValueError(
                f"{column} must be numeric."
            )

        values = cleaned[column].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)

        iqr = q3 - q1

        if iqr == 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        affected = int(
            (
                (cleaned[column] < lower) |
                (cleaned[column] > upper)
            ).sum()
        )

        cleaned[column] = cleaned[column].clip(
            lower=lower,
            upper=upper
        )

        operations.append({
            "column": column,
            "operation": "outlier_clipping",
            "affected_values": affected
        })

    if cleaned.empty:
        raise ValueError(
            "Cleaning would remove all dataset records."
        )

    cleaned = cleaned.reset_index(drop=True)

    after = analyze_dataset(cleaned)

    return cleaned, {
        "before": before,
        "after": after,
        "operations": operations,
        "removed_rows": len(df) - len(cleaned),
        "quality_improvement": round(
            after["quality_score"] -
            before["quality_score"], 2
        )
    }