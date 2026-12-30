
import math


def analyze_model_health(
    problem_type,
    train_metrics,
    test_metrics,
    cv_mean,
    cv_std,
    baseline_cv
):

    if problem_type not in (
        "regression", "classification"
    ):
        raise ValueError("Invalid problem type.")

    regression = problem_type == "regression"

    metric = "mae" if regression else "f1_score"

    train = float(train_metrics[metric])
    test = float(test_metrics[metric])
    cv = float(cv_mean)
    std = float(cv_std)
    baseline = float(baseline_cv)

    if not all(math.isfinite(v) for v in (
        train, test, cv, std, baseline
    )):
        raise ValueError("Invalid diagnostic metrics.")

    if std < 0:
        raise ValueError(
            "Standard deviation cannot be negative."
        )

    scores = (train, test, cv, baseline)

    if regression:

        if any(value < 0 for value in scores):
            raise ValueError(
                "MAE cannot be negative."
            )

    else:

        if any(
            not 0 <= value <= 1
            for value in scores
        ):
            raise ValueError(
                "Macro F1 scores must be between 0 and 1."
            )

    eps = 1e-12

    if regression:
        gap = (cv - train) / max(abs(cv), eps)
        test_gap = (test - cv) / max(abs(cv), eps)
        stability = std / max(abs(cv), eps)

        improvement = (
            (baseline - cv) / max(abs(baseline), eps)
        )

        weak_training = (
            baseline > eps and train >= baseline * 0.90
        )

        overfit_limit = 0.30
        generalization_limit = 0.25
        stability_limit = 0.20

    else:
        gap = train - cv
        test_gap = cv - test
        stability = std
        improvement = cv - baseline

        weak_training = train <= baseline + 0.05

        overfit_limit = 0.10
        generalization_limit = 0.10
        stability_limit = 0.08

    recommendations = []

    if gap > overfit_limit:
        overfitting = "elevated"

        recommendations.append(
            "Review model complexity, feature leakage "
            "and regularization."
        )
    else:
        overfitting = "no_strong_signal"

    if weak_training and improvement <= 0.05:
        underfitting = "possible"

        recommendations.append(
            "Review feature quality, target definition "
            "and model capacity."
        )
    else:
        underfitting = "no_strong_signal"

    if stability > stability_limit:
        model_stability = "variable"

        recommendations.append(
            "Review dataset size, class balance "
            "and variation between validation folds."
        )
    else:
        model_stability = "relatively_stable"

    if test_gap > generalization_limit:
        generalization = "performance_drop"

        recommendations.append(
            "Investigate distribution differences "
            "between development and test data."
        )
    else:
        generalization = "no_large_drop"

    if improvement <= 0:
        recommendations.append(
            "Model did not outperform the validation "
            "baseline. Review its practical usefulness."
        )

    if not recommendations:
        recommendations.append(
            "No major warning triggered by current "
            "heuristics. Validate on independent data "
            "before production use."
        )

    return {
        "metric": "MAE" if regression else "Macro F1",
        "training_score": train,
        "validation_score": cv,
        "test_score": test,
        "baseline_score": baseline,
        "validation_std": std,
        "training_validation_gap": round(gap, 6),
        "validation_test_gap": round(test_gap, 6),
        "baseline_improvement": round(improvement, 6),
        "gap_type": (
            "relative" if regression else "absolute"
        ),
        "overfitting_risk": overfitting,
        "underfitting_risk": underfitting,
        "model_stability": model_stability,
        "generalization": generalization,
        "recommendations": recommendations,
        "assessment_type": "heuristic",
        "note": (
            "Diagnostic indicators are not definitive "
            "proof of model reliability. Independent "
            "evaluation and leakage review remain necessary."
        )
    }
