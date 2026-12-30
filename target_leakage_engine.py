import numpy as np
import pandas as pd

from pandas.api.types import (
    is_numeric_dtype,
    is_bool_dtype
)


def detect_target_leakage(X, y, problem_type):

    if problem_type not in ("regression", "classification"):
        raise ValueError("Invalid problem type.")

    if not X.columns.is_unique:
        raise ValueError("Duplicate feature columns detected.")

    if not X.index.equals(y.index):
        raise ValueError("Feature and target indices are not aligned.")

    blocked = []
    warnings = []
    findings = []

    for column in X.columns:

        feature = X[column]

        valid = feature.notna() & y.notna()

        x = feature[valid]
        target = y[valid]

        if len(x) < 20:
            continue

        if x.nunique() < 2 or target.nunique() < 2:
            continue

        coverage = len(x) / len(y)

        if coverage < 0.80:
            continue

        numeric_pair = (
            is_numeric_dtype(x)
            and is_numeric_dtype(target)
            and not is_bool_dtype(x)
            and not is_bool_dtype(target)
        )

        if numeric_pair:

            a = x.to_numpy(dtype=float)
            b = target.to_numpy(dtype=float)

            if not (
                np.isfinite(a).all()
                and np.isfinite(b).all()
            ):
                continue

            exact = np.array_equal(a, b)

        else:

            exact = bool(
                (
                    x.astype("string")
                    == target.astype("string")
                ).all()
            )

        if exact:

            if len(x) == len(y):

                blocked.append(str(column))

                findings.append({
                    "feature": str(column),
                    "risk": "exact_target_copy",
                    "severity": "critical",
                    "coverage": round(coverage, 4)
                })

            else:

                warnings.append(
                    f"Feature '{column}' matches the target "
                    "on every available value. Review possible "
                    "target leakage."
                )

                findings.append({
                    "feature": str(column),
                    "risk": "partial_target_copy",
                    "severity": "high",
                    "coverage": round(coverage, 4)
                })

            continue

        if problem_type == "regression" and numeric_pair:

            if target.nunique() < 5:
                continue

            centered = b - b.mean()
            denominator = np.dot(centered, centered)

            if not np.isfinite(denominator) or denominator <= 0:
                continue

            slope = np.dot(
                centered, a - a.mean()
            ) / denominator

            intercept = a.mean() - slope * b.mean()

            if not (
                np.isfinite(slope)
                and np.isfinite(intercept)
                and slope != 0
            ):
                continue

            predicted = slope * b + intercept

            scale = float(np.ptp(a))

            if not np.isfinite(scale) or scale <= 0:
                continue

            residual = np.max(np.abs(a - predicted))

            if np.isfinite(residual) and residual <= scale * 1e-10:

                warnings.append(
                    f"Feature '{column}' has an almost exact "
                    "linear relationship with the target. "
                    "Verify that it is available before prediction."
                )

                findings.append({
                    "feature": str(column),
                    "risk": "linear_target_transformation",
                    "severity": "high",
                    "coverage": round(coverage, 4)
                })

        elif problem_type == "classification":

            if x.nunique() != target.nunique():
                continue

            pairs = pd.DataFrame({
                "feature": x.to_numpy(),
                "target": target.to_numpy()
            })

            forward = pairs.groupby(
                "feature", observed=True
            )["target"].nunique()

            reverse = pairs.groupby(
                "target", observed=True
            )["feature"].nunique()

            if (
                forward.eq(1).all()
                and reverse.eq(1).all()
            ):

                warnings.append(
                    f"Feature '{column}' maps one-to-one to "
                    "the target classes. Verify that it does "
                    "not encode the prediction outcome."
                )

                findings.append({
                    "feature": str(column),
                    "risk": "encoded_target_mapping",
                    "severity": "high",
                    "coverage": round(coverage, 4)
                })

    return {
        "blocked_features": blocked,
        "warnings": warnings,
        "findings": findings,
        "critical_count": len(blocked),
        "warning_count": len(warnings)
    }
