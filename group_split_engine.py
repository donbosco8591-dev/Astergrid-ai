
import numpy as np
import pandas as pd

from sklearn.model_selection import (
    GroupShuffleSplit,
    GroupKFold,
    StratifiedGroupKFold
)


def create_group_split(X, y, groups, problem_type):

    if problem_type not in ["classification", "regression"]:
        raise ValueError("Invalid problem type.")

    if not (len(X) == len(y) == len(groups)):
        raise ValueError("Group data is not aligned.")

    if not X.index.equals(y.index):
        raise ValueError("Features and target are not aligned.")

    if not X.index.equals(groups.index):
        raise ValueError("Group index is not aligned.")

    if groups.isna().any():
        raise ValueError(
            "Selected group column contains missing values."
        )

    groups = groups.astype(str).to_numpy()
    labels = y.to_numpy()

    if len(np.unique(groups)) < 10:
        raise ValueError(
            "At least 10 distinct groups are required."
        )

    splitter = GroupShuffleSplit(
        n_splits=30,
        test_size=0.20,
        random_state=42
    )

    all_classes = set(labels) if (
        problem_type == "classification"
    ) else None

    best = None
    candidates = []

    for dev_idx, test_idx in splitter.split(
        X, y, groups
    ):

        dev_groups = groups[dev_idx]
        test_groups = groups[test_idx]

        if set(dev_groups) & set(test_groups):
            continue

        if len(np.unique(dev_groups)) < 5:
            continue

        if len(dev_idx) < 25 or len(test_idx) < 10:
            continue

        cost = abs(len(test_idx) / len(X) - 0.20)

        if problem_type == "classification":

            if set(labels[dev_idx]) != all_classes:
                continue

            if set(labels[test_idx]) != all_classes:
                continue

            for label in all_classes:
                overall = np.mean(labels == label)
                test_ratio = np.mean(
                    labels[test_idx] == label
                )
                cost += abs(overall - test_ratio)

        candidates.append((cost, dev_idx, test_idx))

    candidates.sort(key=lambda item: item[0])

    for cost, dev_idx, test_idx in candidates:

        dev_groups = groups[dev_idx]

        if problem_type == "classification":

            cv = StratifiedGroupKFold(
                n_splits=5,
                shuffle=True,
                random_state=42
            )

        else:
            cv = GroupKFold(n_splits=5)

        folds = list(cv.split(
            X.iloc[dev_idx],
            y.iloc[dev_idx],
            dev_groups
        ))

        valid = True

        for train_idx, val_idx in folds:

            train_groups = set(dev_groups[train_idx])
            val_groups = set(dev_groups[val_idx])

            if train_groups & val_groups:
                valid = False
                break

            if problem_type == "classification":

                dev_labels = labels[dev_idx]

                if (
                    set(dev_labels[train_idx]) != all_classes
                    or set(dev_labels[val_idx]) != all_classes
                ):
                    valid = False
                    break

        if valid:
            best = (dev_idx, test_idx, folds)
            break

    if best is None:
        raise ValueError(
            "A reliable group-aware split could not be "
            "created. Review group sizes and target classes."
        )

    dev_idx, test_idx, folds = best

    split_info = {
        "split_strategy": "group_aware",
        "total_records": len(X),
        "development_records": len(dev_idx),
        "test_records": len(test_idx),
        "development_percentage": round(
            len(dev_idx) / len(X) * 100, 2
        ),
        "test_percentage": round(
            len(test_idx) / len(X) * 100, 2
        ),
        "total_groups": len(np.unique(groups)),
        "development_groups": len(
            np.unique(groups[dev_idx])
        ),
        "test_groups": len(
            np.unique(groups[test_idx])
        ),
        "group_overlap": 0,
        "cv_group_overlap": 0,
        "cross_validation_folds": len(folds),
        "random_state": 42
    }

    scoring = (
        "f1_macro"
        if problem_type == "classification"
        else "neg_mean_absolute_error"
    )

    return (
        X.iloc[dev_idx],
        X.iloc[test_idx],
        y.iloc[dev_idx],
        y.iloc[test_idx],
        folds,
        scoring,
        split_info
    )
