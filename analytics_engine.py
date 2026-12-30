import pandas as pd
import numpy as np


# Convert numerical values into JSON-safe values
def safe_number(value):

    if pd.isna(value) or not np.isfinite(value):
        return None

    return round(float(value), 4)


# 1. Descriptive statistics
def descriptive_statistics(df):

    results = []

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:

        values = df[column].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        if values.empty:
            continue

        results.append({
            "column": column,
            "count": int(len(values)),
            "mean": safe_number(values.mean()),
            "median": safe_number(values.median()),
            "std": safe_number(values.std()),
            "variance": safe_number(values.var()),
            "minimum": safe_number(values.min()),
            "maximum": safe_number(values.max()),
            "sum": safe_number(values.sum()),
            "q1": safe_number(values.quantile(0.25)),
            "q3": safe_number(values.quantile(0.75)),
            "skewness": safe_number(values.skew())
        })

    return results


# 2. Correlation analysis
def correlation_analysis(df):

    numeric_df = df.select_dtypes(
        include="number"
    ).replace([np.inf, -np.inf], np.nan)

    columns = numeric_df.columns.tolist()

    if len(columns) < 2:
        return {
            "columns": columns,
            "matrix": [],
            "relationships": []
        }

    correlation = numeric_df.corr(
        method="pearson",
        min_periods=3
    )

    matrix = [
        [safe_number(value) for value in row]
        for row in correlation.to_numpy()
    ]

    relationships = []

    for i in range(len(columns)):
        for j in range(i + 1, len(columns)):

            value = correlation.iloc[i, j]

            if pd.isna(value):
                continue

            if abs(value) >= 0.7:
                strength = "Strong"
            elif abs(value) >= 0.4:
                strength = "Moderate"
            else:
                strength = "Weak"

            relationships.append({
                "column_1": columns[i],
                "column_2": columns[j],
                "correlation": safe_number(value),
                "strength": strength,
                "direction": (
                    "Positive" if value > 0
                    else "Negative" if value < 0
                    else "None"
                ),
                "paired_records": int(
                    numeric_df[
                        [columns[i], columns[j]]
                    ].dropna().shape[0]
                )
            })

    relationships.sort(
        key=lambda item: abs(item["correlation"]),
        reverse=True
    )

    return {
        "columns": columns,
        "matrix": matrix,
        "relationships": relationships
    }


# 3. Categorical analysis
def categorical_analysis(df):

    results = []

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns

    for column in categorical_columns:

        values = df[column].dropna().astype(str)

        if values.empty:
            continue

        counts = values.value_counts()

        categories = []

        for category, count in counts.head(10).items():

            categories.append({
                "category": str(category),
                "count": int(count),
                "percentage": round(
                    count / len(values) * 100, 2
                )
            })

        results.append({
            "column": column,
            "unique_categories": int(values.nunique()),
            "most_common": str(counts.index[0]),
            "valid_records": int(len(values)),
            "missing_records": int(df[column].isna().sum()),
            "categories": categories,
            "other_count": int(counts.iloc[10:].sum())
        })

    return results


# 4. Distribution analysis
def distribution_analysis(df):

    results = []

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:

        values = df[column].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        if values.empty:
            continue

        counts, edges = np.histogram(
            values.to_numpy(dtype=float),
            bins=10
        )

        bins = []

        for i in range(len(counts)):

            bins.append({
                "lower": safe_number(edges[i]),
                "upper": safe_number(edges[i + 1]),
                "count": int(counts[i])
            })

        results.append({
            "column": column,
            "bins": bins
        })

    return results


# 5. Automatic statistical insights
def generate_insights(df, statistics, correlations):

    insights = []

    insights.append({
        "type": "overview",
        "message": (
            f"The dataset contains {len(df):,} records "
            f"and {len(df.columns)} columns."
        )
    })

    missing = int(df.isna().sum().sum())

    if missing > 0:

        insights.append({
            "type": "warning",
            "message": (
                f"The dataset contains {missing:,} "
                "missing values."
            )
        })

    duplicates = int(df.duplicated().sum())

    if duplicates > 0:

        insights.append({
            "type": "warning",
            "message": (
                f"{duplicates:,} duplicate rows detected."
            )
        })

    for item in statistics:

        skewness = item["skewness"]

        if skewness is not None and abs(skewness) > 1:

            direction = (
                "right" if skewness > 0 else "left"
            )

            insights.append({
                "type": "distribution",
                "message": (
                    f"{item['column']} has a highly "
                    f"{direction}-skewed distribution."
                )
            })

    for item in correlations["relationships"][:5]:

        if (
            abs(item["correlation"]) >= 0.7
            and item["paired_records"] >= 10
        ):

            insights.append({
                "type": "correlation",
                "message": (
                    f"{item['column_1']} and "
                    f"{item['column_2']} have a strong "
                    f"{item['direction'].lower()} "
                    f"correlation "
                    f"({item['correlation']}). "
                    "Correlation does not imply causation."
                )
            })

    return insights


# 6. Smart chart recommendations
def recommend_charts(df):

    recommendations = []

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns.tolist()

    for column in numeric_columns:

        recommendations.append({
            "chart": "histogram",
            "column": column,
            "reason": "Understand numerical distribution."
        })

    for column in categorical_columns:

        if 2 <= df[column].nunique() <= 20:

            recommendations.append({
                "chart": "bar",
                "column": column,
                "reason": "Compare category frequencies."
            })

    if len(numeric_columns) >= 2:

        recommendations.append({
            "chart": "scatter",
            "columns": numeric_columns[:2],
            "reason": "Explore numerical relationships."
        })

        recommendations.append({
            "chart": "heatmap",
            "columns": numeric_columns,
            "reason": "Visualize correlation relationships."
        })

    return recommendations


# 7. Main analytics engine
def analyze_advanced(df):

    if df.empty:
        raise ValueError("Dataset contains no records.")


    identifiers = detect_identifiers(df)
    analysis_df = df.drop(columns=identifiers)

    statistics = descriptive_statistics(analysis_df)

    correlations = correlation_analysis(analysis_df)

    categories = categorical_analysis(analysis_df)

    distributions = distribution_analysis(analysis_df)

    insights = generate_insights(
        df, statistics, correlations
    )

    charts = recommend_charts(analysis_df)

    return {
        "excluded_identifiers": identifiers,
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "statistics": statistics,
        "correlations": correlations,
        "categorical_analysis": categories,
        "distributions": distributions,
        "insights": insights,
        "chart_recommendations": charts
    }

    # Smart identifier detection
def detect_identifiers(df):
    import re

    identifiers = []

    known = {
        "id", "uuid", "guid", "identifier",
        "customerid", "employeeid", "studentid",
        "patientid", "productid", "userid",
        "orderid", "transactionid", "recordid",
        "invoiceid", "accountid", "memberid",
        "invoiceno", "invoicenumber",
        "orderno", "ordernumber",
        "rollno", "rollnumber",
        "serialno", "serialnumber",
        "accountno", "accountnumber",
        "phoneno", "phonenumber",
        "mobileno", "mobilenumber",
        "zipcode", "postalcode", "pincode",
        "stockcode", "productcode", "sku",
        "trackingnumber", "registrationnumber"
    }

    entity_names = {
        "patient", "customer", "employee", "student",
        "user", "member", "account", "invoice",
        "order", "transaction", "record", "encounter",
        "visit", "session", "product", "supplier",
        "vendor", "client", "device", "asset",
        "ticket", "booking", "shipment", "tracking",
        "registration", "serial", "roll", "phone",
        "mobile", "policy", "claim", "contract"
    }

    identifier_suffixes = {
        "id", "uuid", "guid", "identifier",
        "no", "num", "nbr", "number",
        "ref", "reference"
    }

    compound_names = {
        entity + suffix
        for entity in entity_names
        for suffix in identifier_suffixes
    }

    for column in df.columns:

        raw = str(column).strip()

        name = re.sub(
            r"([A-Z]+)([A-Z][a-z])",
            r"\1_\2",
            raw
        )

        name = re.sub(
            r"([a-z0-9])([A-Z])",
            r"\1_\2",
            name
        ).lower()

        name = re.sub(r"[^a-z0-9]+", "_", name)
        name = name.strip("_")

        compact = name.replace("_", "")
        tokens = name.split("_")

        contextual_identifier = (
            len(tokens) >= 2
            and tokens[-1] in identifier_suffixes
            and tokens[-2] in entity_names
        )

        if (
            compact in known
            or compact in compound_names
            or contextual_identifier
            or name.endswith("_id")
            or name.startswith("id_")
            or name.endswith("_uuid")
            or name.endswith("_identifier")
        ):
            identifiers.append(column)

    return identifiers
