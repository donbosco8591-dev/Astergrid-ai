import pandas as pd


CANDIDATE_MARKERS = frozenset({
    "",
    "?",
    "??",
    "na",
    "n/a",
    "n.a.",
    "nan",
    "null",
    "none",
    "missing",
    "unknown",
    "not available",
    "not applicable",
    "undefined",
    "<na>"
})


def normalize_marker(value):
    return str(value).strip().casefold()


def detect_missing_markers(df, custom_markers=None):
    markers = set(CANDIDATE_MARKERS)

    if custom_markers is not None:
        markers.update(
            normalize_marker(value)
            for value in custom_markers
        )

    results = []
    total_candidates = 0

    for column in df.columns:
        series = df[column]

        if pd.api.types.is_numeric_dtype(series):
            continue

        if pd.api.types.is_datetime64_any_dtype(series):
            continue

        values = series.dropna()

        if values.empty:
            continue

        normalized = (
            values.astype("string")
            .str.strip()
            .str.casefold()
        )

        mask = normalized.isin(markers)

        if not mask.any():
            continue

        counts = normalized[mask].value_counts()

        for marker, count in counts.items():
            count = int(count)

            results.append({
                "column": str(column),
                "marker": str(marker),
                "affected_rows": count,
                "percentage": round(
                    count / len(df) * 100, 2
                ),
                "requires_confirmation": True
            })

            total_candidates += count

    standard_missing = int(df.isna().sum().sum())

    return {
        "standard_missing": standard_missing,
        "potential_missing": total_candidates,
        "combined_if_confirmed": (
            standard_missing + total_candidates
        ),
        "markers": results
    }


def apply_confirmed_markers(df, confirmed_markers):
    if not isinstance(confirmed_markers, dict):
        raise ValueError(
            "Confirmed markers must be mapped by column."
        )

    if not df.columns.is_unique:
        raise ValueError(
            "Duplicate column names must be resolved first."
        )

    cleaned = df.copy(deep=True)
    operations = []

    for column, markers in confirmed_markers.items():

        if column not in cleaned.columns:
            raise ValueError(f"Invalid column: {column}")

        if not isinstance(markers, (list, tuple, set)):
            raise ValueError(
                f"Markers for {column} must be a collection."
            )

        selected = {
            normalize_marker(value)
            for value in markers
        }

        series = cleaned[column]

        normalized = (
            series.astype("string")
            .str.strip()
            .str.casefold()
        )

        mask = series.notna() & normalized.isin(selected)

        count = int(mask.sum())

        if count:
            cleaned[column] = series.mask(mask)

            operations.append({
                "column": str(column),
                "converted_to_missing": count,
                "markers": sorted(selected)
            })

    return cleaned, operations
