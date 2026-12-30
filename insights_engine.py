import pandas as pd
import numpy as np

from analytics_engine import detect_identifiers


def generate_insights(df):

    insights = []

    def add_insight(category, title, description, priority):
        insights.append({
            "category": category,
            "title": title,
            "description": description,
            "priority": priority
        })

    rows, columns = df.shape
    total_cells = rows * columns

    if rows == 0 or columns == 0:
        return {
            "total_insights": 0,
            "insights": []
        }

    # 1. Dataset overview

    add_insight(
        "Overview",
        "Dataset Overview",
        f"The dataset contains {rows:,} records "
        f"across {columns:,} columns.",
        "info"
    )

    # 2. Missing values

    missing = int(df.isna().sum().sum())

    if missing > 0:

        percentage = missing / total_cells * 100

        add_insight(
            "Data Quality",
            "Missing Values Detected",
            f"{missing:,} missing values were found "
            f"({percentage:.2f}% of all cells).",
            "high" if percentage >= 10 else "medium"
        )

    else:

        add_insight(
            "Data Quality",
            "Complete Dataset",
            "No missing values were detected.",
            "positive"
        )

    # 3. Duplicate records

    duplicates = int(df.duplicated().sum())

    if duplicates > 0:

        add_insight(
            "Data Quality",
            "Duplicate Records Detected",
            f"{duplicates:,} duplicate records were found. "
            "Review them before analysis or model training.",
            "medium"
        )

    else:

        add_insight(
            "Data Quality",
            "No Duplicate Records",
            "All dataset rows are unique.",
            "positive"
        )

    # 4. Numerical analysis

    identifiers = set(detect_identifiers(df))

    numeric_columns = [
        col for col in df.select_dtypes(
            include="number"
        ).columns
        if col not in identifiers
    ]

    numeric_df = df[numeric_columns].replace(
        [np.inf, -np.inf], np.nan
    )

    for col in numeric_columns:

        values = numeric_df[col].dropna()

        if len(values) < 4:
            continue

        mean = float(values.mean())
        median = float(values.median())

        if not np.isfinite([mean, median]).all():
            continue

        # Distribution summary

        add_insight(
            "Statistics",
            f"{col} Summary",
            f"The average value of {col} is "
            f"{mean:,.2f}, while the median is "
            f"{median:,.2f}.",
            "info"
        )

        # 5. Outlier detection using IQR

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        if iqr > 0:

            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

            outliers = int(
                ((values < lower) |
                 (values > upper)).sum()
            )

            if outliers > 0:

                percentage = outliers / len(values) * 100

                add_insight(
                    "Data Quality",
                    f"Potential Outliers in {col}",
                    f"{outliers:,} values ({percentage:.2f}%) "
                    "fall outside the standard IQR bounds. "
                    "These may be valid unusual observations.",
                    "medium"
                )

    # 6. Strong correlations

    # Limit correlation analysis to 50 numeric columns
    # to avoid excessive computation on wide datasets.

    correlation_columns = numeric_columns[:50]

    if len(correlation_columns) >= 2:

        correlation_data = numeric_df[correlation_columns]

        matrix = correlation_data.corr(
            method="pearson",
            min_periods=10
        )

        for i, col1 in enumerate(matrix.columns):

            for j in range(i + 1, len(matrix.columns)):

                col2 = matrix.columns[j]
                value = matrix.iloc[i, j]

                if pd.isna(value):
                    continue

                if abs(value) >= 0.7:

                    direction = (
                        "positive" if value > 0
                        else "negative"
                    )

                    add_insight(
                        "Correlation",
                        f"{col1} and {col2}",
                        f"A strong {direction} linear "
                        f"correlation was detected "
                        f"(r = {value:.3f}). "
                        "Correlation does not imply causation.",
                        "info"
                    )

    # 7. Categorical patterns

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns

    for col in categorical_columns:

        if col in identifiers:
            continue

        values = df[col].dropna()

        if values.empty:
            continue

        unique_count = values.nunique()

        if unique_count < 2 or unique_count > 50:
            continue

        counts = values.value_counts()
        # Only report a unique leader
        if counts.empty or counts.iloc[0] <= 1:
            continue
        if (counts == counts.iloc[0]).sum() > 1:
            continue

        top_category = str(counts.index[0])
        top_count = int(counts.iloc[0])

        percentage = top_count / len(values) * 100

        add_insight(
            "Category Analysis",
            f"Most Frequent Category in {col}",
            f"{top_category} is the most frequent "
            f"category with {top_count:,} records "
            f"({percentage:.2f}% of non-missing values).",
            "info"
        )

    # 8. Prioritize important findings

    priority_order = {
        "high": 0,
        "medium": 1,
        "positive": 2,
        "info": 3
    }

    insights.sort(
        key=lambda item: priority_order.get(
            item["priority"], 4
        )
    )

    return {
        "total_insights": len(insights),
        "high_priority": sum(
            item["priority"] == "high"
            for item in insights
        ),
        "medium_priority": sum(
            item["priority"] == "medium"
            for item in insights
        ),
        "positive_insights": sum(
            item["priority"] == "positive"
            for item in insights
        ),
        "correlation_columns_analyzed": len(
            correlation_columns
        ),
        "insights": insights
    }


if __name__ == "__main__":
    print("DATAMIND INSIGHTS ENGINE READY")