
import numpy as np
import pandas as pd

from date_query_engine import detect_date_format


def parse_temporal_column(series):

    if series.isna().any():
        raise ValueError(
            "Selected time column contains missing values."
        )

    date_format = detect_date_format(series)

    if date_format is None:
        raise ValueError(
            "Unsupported or ambiguous date format. "
            "Use YYYY-MM-DD or an unambiguous date format."
        )

    if pd.api.types.is_datetime64_any_dtype(series):

        parsed = pd.to_datetime(
            series, errors="coerce", utc=True
        )

    else:

        values = series.astype(str).str.strip()

        if date_format == "iso":

            parsed = pd.to_datetime(
                values,
                format="ISO8601",
                errors="coerce",
                utc=True
            )

        else:

            parts = values.str.split(" ", n=1)

            dates = parts.str[0]

            parsed = pd.to_datetime(
                dates,
                format=(
                    "%m/%d/%Y"
                    if date_format == "mdy"
                    else "%d/%m/%Y"
                ),
                errors="coerce",
                utc=True
            )

            times = parts.str[1].fillna("00:00:00")

            times = times.map(
                lambda value: value + ":00"
                if value.count(":") == 1
                else value
            )

            parsed = parsed + pd.to_timedelta(
                times, errors="coerce"
            )

    if parsed.isna().any():
        raise ValueError(
            "Invalid timestamps detected."
        )

    return parsed


def create_temporal_split(
    X, y, timestamps,
    problem_type,
    protection_groups=None
):

    if problem_type not in (
        "classification", "regression"
    ):
        raise ValueError("Invalid problem type.")

    if not X.index.is_unique:
        raise ValueError("Dataset index must be unique.")

    if not X.index.equals(y.index):
        raise ValueError("Target index is not aligned.")

    if not X.index.equals(timestamps.index):
        raise ValueError("Time column is not aligned.")

    times = parse_temporal_column(timestamps)

    order = np.argsort(
        times.to_numpy(), kind="stable"
    )

    X_sorted = X.iloc[order]
    y_sorted = y.iloc[order]
    times = times.iloc[order]

    time_codes, unique_times = pd.factorize(
        times, sort=False
    )

    n_times = len(unique_times)

    if n_times < 12:
        raise ValueError(
            "At least 12 distinct timestamps are required "
            "for temporal validation."
        )

    # Candidate boundaries are between timestamps.
    boundaries = np.flatnonzero(
        time_codes[1:] != time_codes[:-1]
    ) + 1

    # Remove boundaries that would separate linked records.
    groups = None

    if protection_groups is not None:

        if not X.index.equals(protection_groups.index):
            raise ValueError(
                "Protection groups are not aligned."
            )

        if protection_groups.isna().any():
            raise ValueError(
                "Protection groups contain missing values."
            )

        groups = protection_groups.iloc[order].to_numpy()

        spans = {}

        for i, group in enumerate(groups):

            if group not in spans:
                spans[group] = [i, i]
            else:
                spans[group][1] = i

        changes = np.zeros(len(X) + 1, dtype=int)

        for first, last in spans.values():

            if first < last:
                changes[first + 1] += 1
                changes[last + 1] -= 1

        blocked = np.cumsum(changes)

        boundaries = boundaries[
            blocked[boundaries] == 0
        ]

    n = len(X_sorted)

    if len(boundaries) < 6:
        raise ValueError(
            "Insufficient safe chronological boundaries. "
            "Linked records may span multiple periods."
        )

    # Find boundaries near the desired row proportions.
    # Keep a minimum of 10 rows in every validation block.
    def nearest_boundary(desired, lower, upper):

        valid = boundaries[
            (boundaries >= lower)
            & (boundaries <= upper)
        ]

        if not len(valid):
            return None

        return int(
            valid[np.argmin(np.abs(valid - desired))]
        )

    test_start = nearest_boundary(
        n * 0.80,
        max(60, int(np.ceil(n * 0.65))),
        min(n - 10, int(np.floor(n * 0.90)))
    )

    if test_start is None:
        raise ValueError(
            "A reliable chronological holdout split "
            "could not be created."
        )

    first_train_end = nearest_boundary(
        test_start * 0.35,
        10,
        test_start - 50
    )

    if first_train_end is None:
        raise ValueError(
            "Insufficient initial training records."
        )

    cuts = [first_train_end]

    for i in range(1, 5):

        desired = first_train_end + (
            test_start - first_train_end
        ) * i / 5

        cut = nearest_boundary(
            desired,
            cuts[-1] + 10,
            test_start - (5 - i) * 10
        )

        if cut is None:
            raise ValueError(
                "Five safe chronological validation "
                "folds could not be created."
            )

        cuts.append(cut)

    cuts.append(test_start)

    labels = set(y_sorted)

    folds = []
    fold_details = []

    for i in range(5):

        train_idx = np.arange(cuts[i])

        val_idx = np.arange(
            cuts[i], cuts[i + 1]
        )

        train_end = times.iloc[train_idx].max()
        val_start = times.iloc[val_idx].min()

        if train_end >= val_start:
            raise ValueError(
                "Temporal overlap detected."
            )

        if groups is not None:

            if (
                set(groups[train_idx])
                & set(groups[val_idx])
            ):
                raise ValueError(
                    "Protection group overlap detected."
                )

        if problem_type == "classification":

            if (
                set(y_sorted.iloc[train_idx]) != labels
                or set(y_sorted.iloc[val_idx]) != labels
            ):
                raise ValueError(
                    "Not all target classes occur in every "
                    "chronological training and validation "
                    "window."
                )

        folds.append((train_idx, val_idx))

        fold_details.append({
            "fold": i + 1,
            "training_records": len(train_idx),
            "validation_records": len(val_idx),
            "training_end": train_end.isoformat(),
            "validation_start": val_start.isoformat(),
            "validation_end": (
                times.iloc[val_idx].max().isoformat()
            )
        })

    dev_end = times.iloc[:test_start].max()
    test_begin = times.iloc[test_start:].min()

    if dev_end >= test_begin:
        raise ValueError("Temporal holdout overlap detected.")

    if groups is not None:

        if (
            set(groups[:test_start])
            & set(groups[test_start:])
        ):
            raise ValueError(
                "Holdout protection group overlap detected."
            )

    if problem_type == "classification":

        if set(y_sorted.iloc[test_start:]) != labels:
            raise ValueError(
                "Chronological test data does not "
                "contain all target classes."
            )

    split_info = {
        "split_strategy": "temporal",
        "total_records": n,
        "development_records": test_start,
        "test_records": n - test_start,
        "development_percentage": round(
            test_start / n * 100, 2
        ),
        "test_percentage": round(
            (n - test_start) / n * 100, 2
        ),
        "cross_validation_folds": len(folds),
        "distinct_timestamps": n_times,
        "development_start": times.iloc[0].isoformat(),
        "development_end": dev_end.isoformat(),
        "test_start": test_begin.isoformat(),
        "test_end": times.iloc[-1].isoformat(),
        "temporal_overlap": 0,
        "cv_temporal_overlap": 0,
        "temporal_verified": True,
        "fold_details": fold_details
    }

    scoring = (
        "f1_macro"
        if problem_type == "classification"
        else "neg_mean_absolute_error"
    )

    return (
        X_sorted.iloc[:test_start],
        X_sorted.iloc[test_start:],
        y_sorted.iloc[:test_start],
        y_sorted.iloc[test_start:],
        folds,
        scoring,
        split_info
    )
