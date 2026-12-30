from sklearn.base import clone
from sklearn.ensemble import (
    RandomForestRegressor,
    RandomForestClassifier
)


def build_tuning_candidates(models, problem_type):

    if problem_type not in ("regression", "classification"):
        raise ValueError("Unsupported problem type.")

    base = models.get("Random Forest")

    expected_type = (
        RandomForestRegressor
        if problem_type == "regression"
        else RandomForestClassifier
    )

    if not isinstance(base, expected_type):
        raise ValueError("Random Forest base model is unavailable.")

    configurations = {
        "Random Forest - Balanced Depth": {
            "max_depth": 20,
            "min_samples_split": 4,
            "min_samples_leaf": 2,
            "max_features": 0.8
        },

        "Random Forest - Flexible Depth": {
            "max_depth": None,
            "min_samples_split": 6,
            "min_samples_leaf": 3,
            "max_features": 0.8
        },

        "Random Forest - Controlled Depth": {
            "max_depth": 16,
            "min_samples_split": 6,
            "min_samples_leaf": 3,
            "max_features": 1.0
        }
    }

    candidates = {}

    for name, params in configurations.items():

        model = clone(base)
        model.set_params(**params)
        candidates[name] = model

    return candidates
