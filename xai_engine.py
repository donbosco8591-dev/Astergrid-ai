import numpy as np
from sklearn.inspection import permutation_importance


def explain_global_model(model, X_test, y_test, problem_type):

    if problem_type == "regression":
        scoring = "neg_mean_absolute_error"
        metric = "MAE increase"

    elif problem_type == "classification":
        scoring = "f1_macro"
        metric = "Macro F1 decrease"

    else:
        raise ValueError("Unsupported problem type.")

    result = permutation_importance(
        model,
        X_test,
        y_test,
        scoring=scoring,
        n_repeats=5,
        random_state=42,
        n_jobs=1
    )

    importance = []

    for index, feature in enumerate(X_test.columns):

        mean = float(result.importances_mean[index])
        std = float(result.importances_std[index])

        if not np.isfinite(mean) or not np.isfinite(std):
            raise ValueError("Invalid importance score.")

        importance.append({
            "feature": feature,
            "importance": round(mean, 6),
            "std": round(std, 6)
        })

    importance.sort(
        key=lambda item: item["importance"],
        reverse=True
    )

    return {
        "method": "Permutation Importance",
        "metric": metric,
        "evaluated_records": len(X_test),
        "repeats": 5,
        "feature_importance": importance,
        "most_important_feature": (
            importance[0]["feature"]
            if importance and importance[0]["importance"] > 0
            else None
        ),
        "note": (
            "Importance measures model dependence, "
            "not causal relationships. Correlated features "
            "may affect importance scores."
        )
    }


if __name__ == "__main__":
    print("EXPLAINABLE AI ENGINE READY")


def explain_local_prediction(model, row, report):

    schema = report["input_schema"]
    features = report["features"]
    problem_type = report["problem_type"]

    predicted = model.predict(row)[0]

    if problem_type == "classification":
        classes = list(model.classes_)
        class_index = classes.index(predicted)

        def score(data):
            return float(
                model.predict_proba(data)[0][class_index]
            )

        metric = "Predicted class probability change"

    else:

        def score(data):
            return float(model.predict(data)[0])

        metric = "Predicted value change"

    original_score = score(row)
    effects = []
    used_fallback = False

    for feature in features:

        info = schema[feature]

        if info["type"] == "number":
            reference = info.get("median")

        else:
            reference = info.get("most_frequent")
            if reference is None:
                options = info.get("options", [])
                reference = options[0] if options else None
                used_fallback = used_fallback or reference is not None

        if reference is None:
            continue

        modified = row.copy()
        modified[feature] = reference

        reference_score = score(modified)
        effect = original_score - reference_score

        effects.append({
            "feature": feature,
            "input_value": str(row.iloc[0][feature]),
            "reference_value": str(reference),
            "effect": round(effect, 6)
        })

    effects.sort(
        key=lambda item: abs(item["effect"]),
        reverse=True
    )

    return {
        "method": "Reference-Based Feature Sensitivity",
        "metric": metric,
        "prediction": str(predicted),
        "original_score": original_score,
        "feature_effects": effects,
        "note": (
            "Each feature is changed independently. "
            "Effects are not additive or causal. "
            + ("This saved model uses the first available category for some features. Retrain it."
               if used_fallback else
               "Categorical references use the most common training category.")
        )
    }
