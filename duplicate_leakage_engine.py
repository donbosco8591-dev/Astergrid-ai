
import numpy as np
import pandas as pd


def build_protection_groups(X, y, entity_groups=None):

    if not X.index.equals(y.index):
        raise ValueError("Features and target are not aligned.")

    if not X.index.is_unique:
        raise ValueError("Dataset index must be unique.")

    n = len(X)

    parent = np.arange(n)
    sizes = np.ones(n, dtype=int)

    def find(i):

        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]

        return int(i)

    def union(a, b):

        a = find(a)
        b = find(b)

        if a == b:
            return

        if sizes[a] < sizes[b]:
            a, b = b, a

        parent[b] = a
        sizes[a] += sizes[b]

    def normalize(value):

        if pd.isna(value):
            return (0, None)

        return (1, value)

    feature_keys = [
        tuple(normalize(value) for value in row)
        for row in X.itertuples(index=False, name=None)
    ]

    first_seen = {}
    feature_counts = {}
    feature_targets = {}

    duplicate_feature_rows = 0
    exact_duplicate_rows = 0

    full_records = set()

    for i, key in enumerate(feature_keys):

        target_value = normalize(y.iloc[i])

        full_key = (key, target_value)

        if full_key in full_records:
            exact_duplicate_rows += 1

        full_records.add(full_key)

        feature_counts[key] = (
            feature_counts.get(key, 0) + 1
        )

        feature_targets.setdefault(
            key, set()
        ).add(target_value)

        if key in first_seen:

            union(i, first_seen[key])
            duplicate_feature_rows += 1

        else:

            first_seen[key] = i

    original_entity_count = None

    if entity_groups is not None:

        if not X.index.equals(entity_groups.index):
            raise ValueError("Entity groups are not aligned.")

        if entity_groups.isna().any():
            raise ValueError(
                "Entity group contains missing values."
            )

        first_entity = {}

        for i, value in enumerate(entity_groups.astype(str)):

            if value in first_entity:
                union(i, first_entity[value])

            else:
                first_entity[value] = i

        original_entity_count = len(first_entity)

    roots = np.array([find(i) for i in range(n)], dtype=np.int64)

    codes, unique_roots = pd.factorize(
        roots, sort=False
    )

    groups = pd.Series(
        codes,
        index=X.index,
        name="protection_group"
    )

    conflicting_keys = [
        key for key, targets in feature_targets.items()
        if len(targets) > 1
    ]

    group_sizes = groups.value_counts()

    report = {
        "total_records": n,
        "unique_feature_patterns": len(first_seen),
        "duplicate_feature_rows": duplicate_feature_rows,
        "exact_duplicate_rows": exact_duplicate_rows,
        "duplicate_feature_patterns": sum(
            count > 1
            for count in feature_counts.values()
        ),
        "conflicting_target_patterns": len(
            conflicting_keys
        ),
        "conflicting_target_records": sum(
            feature_counts[key]
            for key in conflicting_keys
        ),
        "original_entity_groups": original_entity_count,
        "protection_groups": len(unique_roots),
        "largest_protection_group": (
            int(group_sizes.max())
            if n else 0
        ),
        "largest_group_percentage": (
            round(float(group_sizes.max()) / n * 100, 2)
            if n else 0
        ),
        "records_removed": 0,
        "protection_required": bool(
            duplicate_feature_rows > 0
            or entity_groups is not None
        )
    }

    return groups, report
