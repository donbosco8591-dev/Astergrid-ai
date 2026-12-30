from xai_engine import explain_global_model
import pandas as pd
import numpy as np

from pandas.api.types import (
    is_numeric_dtype,
    is_bool_dtype,
    is_integer_dtype
)


def detect_problem_type(df, target):

    if target not in df.columns:
        raise ValueError("Target column not found.")

    y = df[target].dropna()

    if is_numeric_dtype(y) and not is_bool_dtype(y):
        y = y[np.isfinite(y)]

    unique_count = int(y.nunique())
    total_rows = len(y)

    if unique_count < 2:
        raise ValueError(
            "Target must contain at least two different values."
        )

    if is_bool_dtype(y):
        problem_type = "classification"
        reason = "Boolean target detected."

    elif not is_numeric_dtype(y):
        problem_type = "classification"
        reason = "Categorical target detected."

    elif unique_count == 2:
        problem_type = "classification"
        reason = "Two unique target values detected."

    elif (
        is_integer_dtype(y)
        and unique_count <= 10
        and unique_count / total_rows <= 0.05
    ):
        problem_type = "classification"
        reason = "Low-cardinality integer target detected."

    else:
        problem_type = "regression"
        reason = "Numerical target detected."

    return {
        "target": target,
        "recommended_problem_type": problem_type,
        "reason": reason,
        "valid_rows": total_rows,
        "unique_values": unique_count,
        "missing_or_invalid_rows": len(df) - total_rows,
        "manual_override_allowed": True
    }


print("Predictive Engine initialized successfully.")

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline


def build_preprocessor(df, features):

    if not features:
        raise ValueError("Select at least one input feature.")

    if len(features) != len(set(features)):
        raise ValueError("Duplicate features selected.")

    missing = [c for c in features if c not in df.columns]

    if missing:
        raise ValueError(f"Columns not found: {missing}")

    numeric_features = [
        c for c in features
        if is_numeric_dtype(df[c])
        and not is_bool_dtype(df[c])
    ]

    categorical_features = [
        c for c in features
        if c not in numeric_features
    ]

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(
            strategy="median"
        )),
        ("scaler", StandardScaler())
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(
            strategy="most_frequent"
        )),
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False
        ))
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, numeric_features),
        ("categorical", categorical_pipeline,
         categorical_features)
    ], remainder="drop")

    return preprocessor, {
        "numeric_features": numeric_features,
        "categorical_features": categorical_features
    }


print("ML Preprocessing Engine ready.")

from sklearn.linear_model import (
    LinearRegression,
    LogisticRegression
)

from sklearn.ensemble import (
    RandomForestRegressor,
    RandomForestClassifier,
    GradientBoostingRegressor,
    GradientBoostingClassifier
)

from sklearn.dummy import (
    DummyRegressor,
    DummyClassifier
)


def get_models(problem_type):

    from sklearn.linear_model import Ridge

    if problem_type == "regression":

        return {
            "Linear Regression": LinearRegression(),

            "Ridge Regression": Ridge(alpha=1.0),

            "Random Forest": RandomForestRegressor(
                n_estimators=100,
                random_state=42,
                n_jobs=2
            ),

            "Regularized Random Forest": RandomForestRegressor(
                n_estimators=100,
                max_depth=12,
                min_samples_split=10,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=2
            ),

            "Gradient Boosting": GradientBoostingRegressor(
                n_estimators=100,
                random_state=42
            )
        }

    elif problem_type == "classification":

        return {
            "Logistic Regression": LogisticRegression(
                max_iter=2000,
                random_state=42
            ),

            "Random Forest": RandomForestClassifier(
                n_estimators=100,
                random_state=42,
                n_jobs=2,
                class_weight="balanced"
            ),

            "Regularized Random Forest": RandomForestClassifier(
                n_estimators=100,
                max_depth=12,
                min_samples_split=10,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=2,
                class_weight="balanced"
            ),

            "Gradient Boosting": GradientBoostingClassifier(
                n_estimators=100,
                random_state=42
            )
        }

    raise ValueError("Unsupported problem type.")


def get_baseline(problem_type):

    if problem_type == "regression":
        return DummyRegressor(strategy="median")

    if problem_type == "classification":
        return DummyClassifier(strategy="most_frequent")

    raise ValueError("Unsupported problem type.")


print("All 6 ML models and baseline models ready.")


def prepare_training_data(df, features, target, problem_type):

    if problem_type not in ["regression", "classification"]:
        raise ValueError("Invalid problem type.")

    if not df.columns.is_unique:
        raise ValueError("Dataset contains duplicate column names.")

    if not features or target in features:
        raise ValueError("Select valid input and target columns.")

    if len(features) != len(set(features)):
        raise ValueError("Duplicate features selected.")

    if any(c not in df.columns for c in features + [target]):
        raise ValueError("Selected columns not found.")

    from analytics_engine import detect_identifiers

    identifiers = set(detect_identifiers(df))

    if target in identifiers:
        raise ValueError(
            "An identifier cannot be used as a prediction target."
        )

    blocked_identifiers = [
        column for column in features
        if column in identifiers
    ]

    if blocked_identifiers:
        raise ValueError(
            "Identifier columns cannot be used as predictive "
            "features: "
            + ", ".join(map(str, blocked_identifiers))
            + ". Remove these columns from the feature selection."
        )

    data = df[features + [target]].copy()

    for col in data.columns:
        if is_numeric_dtype(data[col]):
            data[col] = data[col].replace(
                [np.inf, -np.inf], np.nan
            )

    data = data.dropna(subset=[target])

    if len(data) < 50:
        raise ValueError(
            "At least 50 valid records are required for training."
        )

    if data[target].nunique() < 2:
        raise ValueError("Target has insufficient variation.")

    warnings = []

    if len(data) < 200:
        warnings.append(
            "Small dataset. Model performance may be unstable."
        )

    X = data[features].copy()
    y = data[target].copy()

    for col in features:

        if X[col].nunique(dropna=True) < 2:
            raise ValueError(
                f"Feature '{col}' has insufficient variation."
            )

        if not is_numeric_dtype(X[col]) or is_bool_dtype(X[col]):

            if X[col].nunique() > 100:
                raise ValueError(
                    f"Feature '{col}' has too many categories."
                )

            X[col] = X[col].map(
                lambda v: str(v) if pd.notna(v) else np.nan
            )

        else:
            X[col] = X[col].astype(float)

        if X[col].nunique() == len(X):
            warnings.append(
                f"Feature '{col}' contains unique values. "
                "Check whether it is an identifier."
            )

    if problem_type == "regression":

        if not is_numeric_dtype(y) or is_bool_dtype(y):
            raise ValueError(
                "Regression requires a numerical target."
            )

        y = y.astype(float)

    else:

        y = y.astype(str)

        if y.nunique() > 20:
            raise ValueError("Too many target classes.")

        if y.value_counts().min() < 10:
            raise ValueError(
                "Each target class requires at least 10 records."
            )

        if y.value_counts(normalize=True).max() > 0.8:
            warnings.append(
                "Class imbalance detected."
            )

    return X, y, {
        "original_rows": len(df),
        "training_ready_rows": len(data),
        "excluded_rows": len(df) - len(data),
        "feature_count": len(features),
        "warnings": warnings
    }


print("ML Training Validation ready.")

from sklearn.model_selection import (
    train_test_split,
    KFold,
    StratifiedKFold,
    cross_val_score
)

from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)


def split_training_data(X, y, problem_type):

    if problem_type not in ["regression", "classification"]:
        raise ValueError("Invalid problem type.")

    stratify = y if problem_type == "classification" else None

    X_dev, X_test, y_dev, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=stratify
    )

    if problem_type == "classification":

        if y_dev.value_counts().min() < 5:
            raise ValueError(
                "Insufficient class samples for 5-fold validation."
            )

        if y_test.nunique() != y.nunique():
            raise ValueError(
                "Test data does not contain all target classes."
            )

        cv = StratifiedKFold(
            n_splits=5,
            shuffle=True,
            random_state=42
        )

        scoring = "f1_macro"

    else:

        cv = KFold(
            n_splits=5,
            shuffle=True,
            random_state=42
        )

        scoring = "neg_mean_absolute_error"

    split_info = {
        "total_records": len(X),
        "development_records": len(X_dev),
        "test_records": len(X_test),
        "training_percentage_per_fold": 64,
        "validation_percentage_per_fold": 16,
        "test_percentage": 20,
        "cross_validation_folds": 5,
        "random_state": 42
    }

    return (
        X_dev, X_test,
        y_dev, y_test,
        cv, scoring, split_info
    )


def evaluate_model(y_true, y_pred, problem_type):

    if problem_type == "regression":

        return {
            "r2_score": (
                round(float(r2_score(y_true, y_pred)), 4)
                if np.unique(y_true).size > 1 else None
            ),
            "mae": round(float(
                mean_absolute_error(y_true, y_pred)
            ), 4),
            "rmse": round(float(
                np.sqrt(mean_squared_error(y_true, y_pred))
            ), 4)
        }

    if problem_type == "classification":

        labels = sorted(set(y_true) | set(y_pred))

        return {
            "accuracy": round(float(
                accuracy_score(y_true, y_pred)
            ), 4),
            "precision": round(float(
                precision_score(
                    y_true, y_pred,
                    average="macro",
                    zero_division=0
                )
            ), 4),
            "recall": round(float(
                recall_score(
                    y_true, y_pred,
                    average="macro",
                    zero_division=0
                )
            ), 4),
            "f1_score": round(float(
                f1_score(
                    y_true, y_pred,
                    average="macro",
                    zero_division=0
                )
            ), 4),
            "confusion_matrix": confusion_matrix(
                y_true, y_pred, labels=labels
            ).tolist(),
            "class_labels": labels
        }

    raise ValueError("Invalid problem type.")


print("80:20 Data Split and 5-Fold Validation ready.")


def train_and_compare(
    df, features, target, problem_type,
    group_column=None, include_learning_curve=False, time_column=None, enable_tuning=False, progress=None):

    from sklearn.base import clone
    from sklearn.metrics import get_scorer
    from training_progress_engine import TrainingCancelled

    def update_progress(**values):
        if progress is not None:
            if progress.is_cancel_requested():
                raise TrainingCancelled()
            progress.update(**values)

    def tracked_scores(pipeline, model_name):
        scorer = get_scorer(scoring)
        scores = []

        update_progress(
            stage="Cross-validation",
            current_model=model_name,
            completed_folds=0,
            total_folds=len(cv)
        )

        for train_idx, val_idx in cv:
            update_progress()

            estimator = clone(pipeline)
            estimator.fit(
                X_dev.iloc[train_idx],
                y_dev.iloc[train_idx]
            )

            score = scorer(
                estimator,
                X_dev.iloc[val_idx],
                y_dev.iloc[val_idx]
            )

            scores.append(score)
            update_progress(completed_folds=len(scores))

        return np.asarray(scores, dtype=float)

    update_progress(stage="Preparing dataset")

    X, y, data_info = prepare_training_data(
        df, features, target, problem_type
    )

    from duplicate_leakage_engine import (
        build_protection_groups
    )

    entity_groups = None

    if time_column is not None:

        if time_column not in df.columns:
            raise ValueError(
                "Selected time column does not exist."
            )

        if time_column == target:
            raise ValueError(
                "Target cannot be used as the time column."
            )

        if time_column in features:
            raise ValueError(
                "Time column must not be a predictive feature."
            )

        if group_column is not None:
            raise ValueError(
                "Select either temporal or entity-group "
                "validation. Combined mode is not yet supported."
            )

        if not df.index.is_unique:
            raise ValueError(
                "Dataset index must be unique."
            )

    if group_column is not None:

        if group_column not in df.columns:
            raise ValueError(
                "Selected group column does not exist."
            )

        if group_column == target:
            raise ValueError(
                "Target cannot be used as the group column."
            )

        if group_column in features:
            raise ValueError(
                "Group column must not be a predictive feature."
            )

        if not df.index.is_unique:
            raise ValueError(
                "Dataset index must be unique."
            )

        entity_groups = df.loc[X.index, group_column]

    protection_groups, duplicate_report = (
        build_protection_groups(
            X, y, entity_groups
        )
    )

    update_progress(stage="Creating validation splits")

    protected_split = duplicate_report[
        "protection_required"
    ]

    if time_column is not None:

        from temporal_split_engine import (
            create_temporal_split
        )

        (
            X_dev, X_test,
            y_dev, y_test,
            cv, scoring, split_info
        ) = create_temporal_split(
            X,
            y,
            df.loc[X.index, time_column],
            problem_type,
            protection_groups if protected_split else None
        )

        split_info["time_column"] = time_column

    elif protected_split:

        from group_split_engine import create_group_split

        (
            X_dev, X_test,
            y_dev, y_test,
            cv, scoring, split_info
        ) = create_group_split(
            X, y, protection_groups, problem_type
        )

        if group_column is not None:
            split_info["group_column"] = group_column

        else:
            split_info["split_strategy"] = "duplicate_aware"

    else:

        (
            X_dev, X_test,
            y_dev, y_test,
            cv, scoring, split_info
        ) = split_training_data(X, y, problem_type)

        split_info["split_strategy"] = "random"

    # Target leakage audit using development data only.
    from target_leakage_engine import detect_target_leakage

    update_progress(stage="Checking target leakage")

    leakage_report = detect_target_leakage(
        X_dev,
        y_dev,
        problem_type
    )

    if leakage_report["blocked_features"]:

        blocked_names = ", ".join(
            leakage_report["blocked_features"]
        )

        raise ValueError(
            "Potential target leakage detected. "
            "These features exactly match the prediction "
            "target in the development data: "
            + blocked_names
            + ". Remove these features before training."
        )

    data_info["warnings"].extend(
        leakage_report["warnings"]
    )

    data_info["target_leakage"] = leakage_report

    split_info["target_leakage_checked"] = True
    split_info["target_leakage_warning_count"] = (
        leakage_report["warning_count"]
    )

    dev_groups = protection_groups.loc[X_dev.index]
    test_groups = protection_groups.loc[X_test.index]

    holdout_overlap = len(
        set(dev_groups) & set(test_groups)
    )

    folds = (
        list(cv.split(X_dev, y_dev))
        if hasattr(cv, "split")
        else list(cv)
    )

    cv_overlap = max(
        len(
            set(dev_groups.iloc[train_idx])
            & set(dev_groups.iloc[val_idx])
        )
        for train_idx, val_idx in folds
    )

    if holdout_overlap or cv_overlap:
        raise ValueError(
            "Duplicate protection validation failed."
        )

    cv = folds

    duplicate_report.update({
        "holdout_protection_group_overlap": holdout_overlap,
        "cv_protection_group_overlap": cv_overlap,
        "protection_verified": True
    })

    split_info["duplicate_protection"] = duplicate_report

    if duplicate_report["duplicate_feature_rows"] > 0:

        data_info["warnings"].append(
            "Identical feature records detected. "
            "Linked records are kept together during "
            "training, validation and testing."
        )

    if duplicate_report["conflicting_target_patterns"] > 0:

        data_info["warnings"].append(
            "Identical feature patterns have different "
            "target values. This may reflect legitimate "
            "variation, noise or missing explanatory features."
        )

    if group_column is None:

        from analytics_engine import detect_identifiers

        repeated_ids = [
            col for col in detect_identifiers(df)
            if df[col].dropna().duplicated().any()
        ]

        if repeated_ids:

            data_info["warnings"].append(
                "Repeated identifiers detected: "
                + ", ".join(map(str, repeated_ids))
                + ". Duplicate protection alone does not "
                "prevent all entity leakage. Consider "
                "selecting an entity group column."
            )

    models = get_models(problem_type)

    tuning_candidates = {}

    if enable_tuning:

        if len(X_dev) > 20000:
            raise ValueError(
                "Advanced Model Tuning currently supports "
                "up to 20,000 development records. "
                "Disable Advanced Model Tuning to continue "
                "with standard training."
            )

        from hyperparameter_engine import (
            build_tuning_candidates
        )

        tuning_candidates = build_tuning_candidates(
            models, problem_type
        )

        models.update(tuning_candidates)
    results = []
    pipelines = {}

    update_progress(total_models=len(models))

    for name, model in models.items():

        preprocessor, feature_info = build_preprocessor(
            X_dev, features
        )

        pipeline = Pipeline([
            ("preprocessor", preprocessor),
            ("model", model)
        ])

        scores = tracked_scores(pipeline, name)

        if problem_type == "regression":
            scores = -scores

        if not np.isfinite(scores).all():
            raise ValueError(
                f"Invalid validation scores for {name}."
            )

        results.append({
            "model": name,
            "cv_mean": float(np.mean(scores)),
            "cv_std": float(np.std(scores)),
            "fold_scores": scores.tolist()
        })

        pipelines[name] = pipeline
        update_progress(completed_models=len(results))

    baseline_preprocessor, _ = build_preprocessor(
        X_dev, features
    )

    baseline = Pipeline([
        ("preprocessor", baseline_preprocessor),
        ("model", get_baseline(problem_type))
    ])

    baseline_scores = tracked_scores(baseline, "Baseline")

    if problem_type == "regression":
        baseline_scores = -baseline_scores

    baseline_mean = float(np.mean(baseline_scores))

    results.sort(
        key=lambda item: item["cv_mean"],
        reverse=(problem_type == "classification")
    )

    best_result = results[0]
    best_name = best_result["model"]
    best_model = pipelines[best_name]

    if problem_type == "regression":
        beats_baseline = (
            best_result["cv_mean"] < baseline_mean
        )
        selection_metric = "MAE"

    else:
        beats_baseline = (
            best_result["cv_mean"] > baseline_mean
        )
        selection_metric = "Macro F1"

    update_progress(
        stage="Training selected model",
        current_model=best_name,
        completed_folds=0,
        total_folds=0
    )

    best_model.fit(X_dev, y_dev)

    update_progress(stage="Evaluating model")

    input_schema = {}

    for col in features:

        if col in feature_info["numeric_features"]:

            valid = X_dev[col].dropna()

            input_schema[col] = {
                "type": "number",
                "minimum": float(valid.min()) if len(valid) else None,
                "maximum": float(valid.max()) if len(valid) else None,
                "median": float(valid.median()) if len(valid) else None
            }

        else:

            options = sorted(
                X_dev[col].dropna().astype(str).unique().tolist()
            )

            input_schema[col] = {
                "type": "category",
                "options": options,
                "most_frequent": next(iter(X_dev[col].dropna().astype(str).mode()), None)
            }


    from model_health_engine import analyze_model_health

    training_predictions = best_model.predict(X_dev)

    train_metrics = evaluate_model(
        y_dev,
        training_predictions,
        problem_type
    )

    predictions = best_model.predict(X_test)

    test_metrics = evaluate_model(
        y_test, predictions, problem_type
    )

    baseline.fit(X_dev, y_dev)

    baseline_metrics = evaluate_model(
        y_test,
        baseline.predict(X_test),
        problem_type
    )

    if not beats_baseline:
        data_info["warnings"].append(
            "Best model did not outperform the baseline "
            "during cross-validation. Predictions may "
            "not be useful."
        )

    report = {
        "problem_type": problem_type,
        "target": target,
        "features": features,
        "best_model": best_name,
        "selection_metric": selection_metric,
        "model_comparison": results,

        "hyperparameter_tuning": {
            "enabled": bool(enable_tuning),
            "additional_candidates": len(tuning_candidates),
            "total_candidates": len(models),
            "selected_model": best_name,
            "tuned_candidate_selected": (
                best_name in tuning_candidates
            ),
            "selection_metric": selection_metric,
            "held_out_test_used_for_selection": False,
            "candidate_configurations": {
                name: {
                    key: model.get_params()[key]
                    for key in (
                        "max_depth",
                        "min_samples_split",
                        "min_samples_leaf",
                        "max_features"
                    )
                }
                for name, model in tuning_candidates.items()
            }
        },
        "baseline_cv_score": baseline_mean,
        "beats_baseline": bool(beats_baseline),
        "train_metrics": train_metrics,
        "test_metrics": test_metrics,
        "model_health": analyze_model_health(
            problem_type=problem_type,
            train_metrics=train_metrics,
            test_metrics=test_metrics,
            cv_mean=best_result["cv_mean"],
            cv_std=best_result["cv_std"],
            baseline_cv=baseline_mean
        ),
        "baseline_test_metrics": baseline_metrics,
        "data_info": data_info,
        "split_info": split_info,
        "input_schema": input_schema,
        "feature_info": feature_info
    }

    # Per-class reliability assessment.
    if problem_type == "classification":

        from class_reliability_engine import (
            analyze_class_reliability
        )

        update_progress(stage="Checking class reliability")

        class_report = analyze_class_reliability(
            test_metrics
        )

        report["class_reliability"] = class_report

        if class_report["warnings"]:
            report["model_health"]["recommendations"].extend(
                class_report["warnings"]
            )

    update_progress(stage="Generating explainability")

    try:
        report["explainability"] = explain_global_model(
            best_model,
            X_test,
            y_test,
            problem_type
        )

    except Exception:
        report["explainability"] = {
            "status": "unavailable",
            "note": "Feature importance could not be calculated."
        }

    update_progress(stage="Finalizing analysis")

    if include_learning_curve:
        update_progress(stage="Generating learning curve")

        if len(X_dev) > 10000:

            report["learning_curve"] = {
                "status": "unavailable",
                "note": (
                    "Learning curve generation currently "
                    "supports up to 10,000 development records."
                )
            }

        else:

            try:
                from learning_curve_engine import (
                    generate_learning_curve
                )

                curve_groups = None

                if protected_split:
                    curve_groups = (
                        protection_groups.loc[X_dev.index]
                        .to_numpy()
                    )

                curve_timestamps = None
                
                if time_column is not None:
                    from temporal_split_engine import parse_temporal_column
                
                    curve_timestamps = parse_temporal_column(
                        df.loc[X.index, time_column]
                    ).loc[X_dev.index]
                
                curve = generate_learning_curve(
                    model=best_model,
                    X=X_dev,
                    y=y_dev,
                    cv=cv,
                    problem_type=problem_type,
                    groups=curve_groups,
                            timestamps=curve_timestamps
                        )

                curve["status"] = (
                    "available"
                    if any(
                        point["status"] == "available"
                        for point in curve["points"]
                    )
                    else "unavailable"
                )

                report["learning_curve"] = curve

            except Exception as exc:

                import logging

                logging.getLogger(__name__).error('Learning curve generation failed', exc_info=False)

                report["learning_curve"] = {
                    "status": "unavailable",
                    "note": (
                        "Learning curve could not be generated. "
                        "Main model training remains completed."
                    )
                }

    else:

        report["learning_curve"] = {
            "status": "disabled",
            "note": "Learning curve analysis was not requested."
        }

    update_progress(stage="Analysis completed")

    return best_model, report


print("Automatic Model Training Engine ready.")
