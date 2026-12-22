"""Interpretable machine learning models (SVM and XGBoost / Gradient Boosting)."""

from __future__ import annotations

from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def build_models(random_state: int = 42) -> dict[str, Pipeline]:
    """Construct interpretable benchmark classifiers scaled via StandardScaler."""
    models: dict[str, Pipeline] = {
        "SVM (RBF)": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    CalibratedClassifierCV(
                        SVC(
                            kernel="rbf",
                            C=1.5,
                            class_weight="balanced",
                            random_state=random_state,
                        ),
                        method="sigmoid",
                        cv=5,
                        ensemble=False,
                    ),
                ),
            ]
        ),
        "SVM (Linear)": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    CalibratedClassifierCV(
                        SVC(
                            kernel="linear",
                            C=0.5,
                            class_weight="balanced",
                            random_state=random_state,
                        ),
                        method="sigmoid",
                        cv=5,
                        ensemble=False,
                    ),
                ),
            ]
        ),
    }

    try:
        from xgboost import XGBClassifier  # type: ignore

        tree_clf = XGBClassifier(
            n_estimators=120,
            max_depth=3,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.8,
            eval_metric="logloss",
            random_state=random_state,
            n_jobs=1,
        )
        models["XGBoost"] = Pipeline([("scaler", StandardScaler()), ("clf", tree_clf)])
    except ImportError:
        gb_clf = GradientBoostingClassifier(
            n_estimators=100,
            max_depth=2,
            learning_rate=0.06,
            random_state=random_state,
        )
        models["GradientBoosting"] = Pipeline([("scaler", StandardScaler()), ("clf", gb_clf)])

    return models
