
import numpy as np

from sklearn.base import clone
from sklearn.metrics import f1_score, mean_absolute_error


def generate_learning_curve(
    model,
    X,
    y,
    cv,
    problem_type,
    groups=None,
    timestamps=None
):

    if problem_type not in (
        "regression", "classification"
    ):
        raise ValueError("Invalid problem type.")

    classification = problem_type == "classification"

    y = np.asarray(y)

    if len(X) != len(y):
        raise ValueError("Training data length mismatch.")

    if groups is not None:
        groups = np.asarray(groups)

        if len(groups) != len(X):
            raise ValueError("Group length mismatch.")

    temporal = timestamps is not None

    if temporal:

        import pandas as pd

        if not timestamps.index.equals(X.index):
            raise ValueError("Timestamp index mismatch.")

        timestamps = pd.DatetimeIndex(timestamps)

        if len(timestamps) != len(X):
            raise ValueError("Timestamp length mismatch.")

        if timestamps.hasnans:
            raise ValueError("Missing timestamps.")

        if not timestamps.is_monotonic_increasing:
            raise ValueError(
                "Temporal data must be chronologically sorted."
            )

    folds = (
        list(cv.split(X, y))
        if hasattr(cv, "split")
        else list(cv)
    )

    fractions = [0.25, 0.50, 0.75, 1.0]

    labels = np.unique(y)

    buckets = {
        fraction: [] for fraction in fractions
    }

    def score(actual, predicted):

        if classification:
            return float(f1_score(
                actual,
                predicted,
                labels=labels,
                average="macro",
                zero_division=0
            ))

        return float(mean_absolute_error(
            actual, predicted
        ))

    for fold_number, (train_idx, val_idx) in enumerate(folds):

        train_idx = np.asarray(train_idx)
        val_idx = np.asarray(val_idx)

        if np.intersect1d(train_idx, val_idx).size:
            raise ValueError("Validation overlap detected.")

        rng = np.random.default_rng(42 + fold_number)

        if temporal:

            if (
                timestamps[train_idx].max()
                >= timestamps[val_idx].min()
            ):
                raise ValueError("Temporal leakage detected.")

            ordered_rows = train_idx[
                np.argsort(
                    timestamps[train_idx].asi8,
                    kind="stable"
                )
            ]

            ordered_times = timestamps[ordered_rows]

            boundaries = np.flatnonzero(
                ordered_times[1:] != ordered_times[:-1]
            ) + 1

            boundaries = np.append(
                boundaries, len(ordered_rows)
            )

            if groups is not None:

                if (
                    set(groups[train_idx])
                    & set(groups[val_idx])
                ):
                    raise ValueError("Group leakage detected.")

                spans = {}

                for pos, group in enumerate(
                    groups[ordered_rows]
                ):
                    if group not in spans:
                        spans[group] = [pos, pos]
                    else:
                        spans[group][1] = pos

                changes = np.zeros(
                    len(ordered_rows) + 1, dtype=int
                )

                for first, last in spans.values():
                    if first < last:
                        changes[first + 1] += 1
                        changes[last + 1] -= 1

                blocked = np.cumsum(changes)

                boundaries = boundaries[
                    blocked[boundaries] == 0
                ]

        elif groups is not None:

            train_groups = np.unique(groups[train_idx])
            val_groups = np.unique(groups[val_idx])

            if np.intersect1d(train_groups, val_groups).size:
                raise ValueError("Group leakage detected.")

            ordered_groups = rng.permutation(train_groups)

        else:
            ordered_rows = rng.permutation(train_idx)

        for fraction in fractions:

            if temporal:

                desired = int(np.ceil(
                    len(ordered_rows) * fraction
                ))

                eligible = boundaries[
                    boundaries <= desired
                ]

                if not len(eligible):
                    continue

                subset = ordered_rows[:int(eligible[-1])]

            elif groups is not None:

                count = max(
                    1,
                    int(np.ceil(
                        len(ordered_groups) * fraction
                    ))
                )

                selected_groups = ordered_groups[:count]

                subset = train_idx[
                    np.isin(
                        groups[train_idx],
                        selected_groups
                    )
                ]

            else:

                count = max(
                    1,
                    int(np.ceil(
                        len(ordered_rows) * fraction
                    ))
                )

                subset = ordered_rows[:count]

            if len(subset) < 10:
                continue

            if classification:

                if len(np.unique(y[subset])) != len(labels):
                    continue

                if len(np.unique(y[val_idx])) != len(labels):
                    continue

            candidate = clone(model)

            candidate.fit(
                X.iloc[subset],
                y[subset]
            )

            train_score = score(
                y[subset],
                candidate.predict(X.iloc[subset])
            )

            validation_score = score(
                y[val_idx],
                candidate.predict(X.iloc[val_idx])
            )

            if not np.isfinite([
                train_score, validation_score
            ]).all():
                continue

            buckets[fraction].append({
                "records": len(subset),
                "training": train_score,
                "validation": validation_score
            })

    points = []

    for fraction in fractions:

        records = buckets[fraction]

        point = {
            "training_fraction": fraction,
            "successful_folds": len(records),
            "total_folds": len(folds),
            "status": "unavailable"
        }

        if records and len(records) == len(folds):

            point.update({
                "status": "available",
                "average_training_records": round(
                    float(np.mean([
                        r["records"] for r in records
                    ])), 2
                ),
                "training_score": float(np.mean([
                    r["training"] for r in records
                ])),
                "validation_score": float(np.mean([
                    r["validation"] for r in records
                ])),
                "validation_std": float(np.std([
                    r["validation"] for r in records
                ]))
            })

        points.append(point)

    return {
        "metric": (
            "Macro F1" if classification else "MAE"
        ),
        "higher_is_better": classification,
        "strategy": (
            "temporal" if temporal
            else "group_aware" if groups is not None
            else "random"
        ),
        "points": points,
        "held_out_test_used": False,
        "note": (
            "Learning curves use development data only. "
            "Scores are diagnostic estimates for the "
            "selected model, not independent evidence "
            "of future performance."
        )
    }
