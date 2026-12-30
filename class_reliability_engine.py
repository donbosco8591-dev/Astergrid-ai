import numpy as np


def analyze_class_reliability(metrics):

    labels = metrics["class_labels"]
    raw = np.asarray(metrics["confusion_matrix"])

    if (
        raw.ndim != 2
        or raw.shape[0] != raw.shape[1]
        or len(labels) != raw.shape[0]
        or len(labels) < 2
        or len(set(labels)) != len(labels)
    ):
        raise ValueError("Invalid confusion matrix structure.")

    if (
        not np.issubdtype(raw.dtype, np.integer)
        or np.any(raw < 0)
    ):
        raise ValueError("Invalid confusion matrix values.")

    matrix = raw.astype(float)
    total = float(matrix.sum())

    if not np.isfinite(total) or total <= 0:
        raise ValueError("Empty or invalid confusion matrix.")

    classes = []
    warnings = []

    missed_classes = []
    low_recall_classes = []

    for i, label in enumerate(labels):

        actual = int(matrix[i, :].sum())
        predicted = int(matrix[:, i].sum())
        correct = int(matrix[i, i])

        recall = correct / actual if actual else None
        precision = correct / predicted if predicted else None

        f1 = (
            2 * correct / (actual + predicted)
            if actual + predicted else None
        )

        status = "no_threshold_warning"

        if actual == 0:

            status = "insufficient_test_data"

            warnings.append(
                f"Class '{label}' has no actual test samples."
            )

        elif correct == 0:

            status = "missed_class"
            missed_classes.append(str(label))

            warnings.append(
                f"Class '{label}' was completely missed. "
                f"Zero of {actual} actual samples were detected."
            )

        elif recall < 0.50:

            status = "low_recall"
            low_recall_classes.append(str(label))

            warnings.append(
                f"Class '{label}' has recall below 50%. "
                "Review missed predictions."
            )

        if 0 < actual < 10:

            warnings.append(
                f"Class '{label}' has fewer than 10 test "
                "samples. Its performance estimate may be unstable."
            )

        classes.append({
            "class": str(label),
            "actual_samples": actual,
            "predicted_samples": predicted,
            "correct_predictions": correct,
            "missed_predictions": actual - correct,
            "precision": (
                round(precision, 4)
                if precision is not None else None
            ),
            "recall": (
                round(recall, 4)
                if recall is not None else None
            ),
            "f1_score": (
                round(f1, 4)
                if f1 is not None else None
            ),
            "status": status
        })

    return {
        "total_test_samples": int(total),
        "class_count": len(labels),
        "classes": classes,
        "missed_classes": missed_classes,
        "low_recall_classes": low_recall_classes,
        "warnings": warnings,
        "critical_warning": bool(missed_classes),
        "assessment_type": "heuristic"
    }
