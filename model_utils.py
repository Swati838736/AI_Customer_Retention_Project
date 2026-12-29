"""Data preparation, model training, evaluation and prediction helpers.

The analytics logic lives here (not in ``app.py``) so that it can be tested
independently and reused by scripts such as ``train_artifacts.py``.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "Churned"
ID_COLUMNS = ["Customer_ID"]
RANDOM_STATE = 42
TEST_SIZE = 0.20

# Retention teams care more about catching churners than about raw accuracy,
# so the default decision threshold is below the statistical 0.5 cut-off.
# 0.40 is the F1-optimal threshold on cross-validated training predictions
# (the unrounded value is about 0.41), rounded to a readable value.
# It can be overridden with the CHURN_THRESHOLD environment variable.
DEFAULT_THRESHOLD = float(os.getenv("CHURN_THRESHOLD", "0.40"))
THRESHOLD_GRID = (0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60)
HIGH_RISK_BAND = 0.65
THRESHOLD_SELECTION_NOTE = (
    "The default 40% threshold was selected by maximising F1 on cross-validated "
    "training predictions (unrounded optimum about 41%), not on the test set."
)

DATA_DICTIONARY = pd.DataFrame(
    [
        ("Customer_ID", "Text", "Unique anonymised customer identifier"),
        ("Age_Group", "Category", "Customer age band"),
        ("Region", "Category", "Operating region"),
        ("Customer_Segment", "Category", "Commercial customer segment"),
        ("Tenure_Months", "Integer", "Months since customer acquisition"),
        ("Monthly_Spend_INR", "Numeric", "Average monthly customer spend"),
        ("Transactions_90D", "Integer", "Transactions in previous 90 days"),
        ("Support_Tickets_90D", "Integer", "Support tickets in previous 90 days"),
        ("Avg_Response_Hours", "Numeric", "Average support response time"),
        ("Satisfaction_Score", "Integer 1-5", "Latest customer satisfaction rating"),
        ("App_Logins_30D", "Integer", "Application logins in previous 30 days"),
        ("Days_Since_Last_Purchase", "Integer", "Recency of last purchase"),
        ("Discount_Usage_Pct", "Percentage", "Share of purchases using discounts"),
        ("Payment_Failures_90D", "Integer", "Failed payments in previous 90 days"),
        ("Churned", "Yes/No", "Target variable indicating churn"),
    ],
    columns=["Field", "Type", "Definition"],
)


def load_data(path):
    """Read the customer dataset from an Excel or CSV file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")
    if path.suffix.lower() in [".xlsx", ".xls"]:
        return pd.read_excel(path)
    return pd.read_csv(path)


def prepare_data(df):
    """Clean the target column and blank strings.

    Rows whose target is not ``Yes``/``No`` are removed because they cannot be
    used for supervised learning. The number of removed rows is stored in
    ``df.attrs`` so the interface can report it.
    """
    if TARGET not in df.columns:
        raise ValueError(f"Dataset must contain a '{TARGET}' column.")

    result = df.copy()
    original_rows = len(result)

    result[TARGET] = result[TARGET].astype(str).str.strip().str.title()
    result = result[result[TARGET].isin(["Yes", "No"])].copy()

    for col in result.columns:
        if col != TARGET and result[col].dtype == "object":
            result[col] = result[col].replace(r"^\s*$", pd.NA, regex=True)

    result.attrs["original_rows"] = original_rows
    result.attrs["dropped_rows"] = original_rows - len(result)
    result.attrs["missing_values"] = int(result.isna().sum().sum())
    return result


def get_feature_columns(df):
    """Return predictors only: identifiers and the target are excluded."""
    return [c for c in df.columns if c != TARGET and c not in ID_COLUMNS]


def build_pipeline(X, classifier=None):
    """Build a preprocessing + classifier pipeline.

    Imputation and scaling are fitted inside the pipeline, so they are learned
    from training data only and do not leak test information.
    """
    numeric_features = X.select_dtypes(include=["number"]).columns.tolist()
    categorical_features = [c for c in X.columns if c not in numeric_features]

    numeric_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocessor = ColumnTransformer(
        [
            ("numeric", numeric_pipeline, numeric_features),
            ("categorical", categorical_pipeline, categorical_features),
        ]
    )

    if classifier is None:
        classifier = RandomForestClassifier(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )

    return Pipeline([("preprocessor", preprocessor), ("classifier", classifier)])


def split_data(df):
    """Return a reproducible stratified 80/20 train/test split."""
    feature_columns = get_feature_columns(df)
    X = df[feature_columns]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    return feature_columns, X_train, X_test, y_train, y_test


def train_model(df):
    """Train the churn classifier and return the bundle used by the app."""
    feature_columns, X_train, X_test, y_train, y_test = split_data(df)
    model = build_pipeline(X_train)
    model.fit(X_train, y_train)
    return {
        "model": model,
        "feature_columns": feature_columns,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
    }


def _positive_probabilities(model, X):
    classes = list(model.classes_)
    if "Yes" not in classes:
        raise ValueError("The trained model does not contain a 'Yes' class.")
    return model.predict_proba(X)[:, classes.index("Yes")]


def threshold_tradeoff(y_true, probabilities, grid=THRESHOLD_GRID):
    """Return precision/recall/F1 at several decision thresholds."""
    rows = []
    for threshold in grid:
        predictions = np.where(probabilities >= threshold, "Yes", "No")
        rows.append(
            {
                "threshold": threshold,
                "precision": float(
                    precision_score(y_true, predictions, pos_label="Yes", zero_division=0)
                ),
                "recall": float(
                    recall_score(y_true, predictions, pos_label="Yes", zero_division=0)
                ),
                "f1": float(f1_score(y_true, predictions, pos_label="Yes", zero_division=0)),
                "flagged": int((predictions == "Yes").sum()),
            }
        )
    return rows


def evaluate_model(model, X_test, y_test, threshold=DEFAULT_THRESHOLD):
    """Evaluate at a business threshold and include a majority-class baseline."""
    probabilities = _positive_probabilities(model, X_test)
    predictions = np.where(probabilities >= threshold, "Yes", "No")
    actual = (y_test == "Yes").astype(int)

    metrics = {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(
            precision_score(y_test, predictions, pos_label="Yes", zero_division=0)
        ),
        "recall": float(recall_score(y_test, predictions, pos_label="Yes", zero_division=0)),
        "f1": float(f1_score(y_test, predictions, pos_label="Yes", zero_division=0)),
        "roc_auc": float(roc_auc_score(actual, probabilities)),
        "baseline_accuracy": float(max((y_test == "No").mean(), (y_test == "Yes").mean())),
        "test_rows": int(len(y_test)),
        "actual_churners": int((y_test == "Yes").sum()),
        "flagged_customers": int((predictions == "Yes").sum()),
        "confusion": confusion_matrix(y_test, predictions, labels=["No", "Yes"]).tolist(),
        "threshold_table": threshold_tradeoff(y_test, probabilities),
    }
    return metrics


def feature_importance(model, feature_columns):
    """Aggregate one-hot encoded importances back to the original columns."""
    classifier = model.named_steps.get("classifier")
    if not hasattr(classifier, "feature_importances_"):
        return pd.DataFrame(columns=["feature", "importance"])

    preprocessor = model.named_steps["preprocessor"]
    names = preprocessor.get_feature_names_out()
    values = classifier.feature_importances_

    # Longest names first so that e.g. "Support_Tickets_90D" is matched before
    # a shorter column that happens to be its prefix.
    ordered = sorted(feature_columns, key=len, reverse=True)
    rows = []
    for name, value in zip(names, values):
        original = name.split("__", 1)[-1]
        match = next(
            (c for c in ordered if original == c or original.startswith(f"{c}_")),
            original,
        )
        rows.append({"feature": match, "importance": float(value)})

    return (
        pd.DataFrame(rows)
        .groupby("feature", as_index=False)["importance"]
        .sum()
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def compare_models(df, threshold=DEFAULT_THRESHOLD):
    """Compare a majority baseline, logistic regression and random forest.

    The same train/test split and 5-fold cross-validation seed are used so the
    comparison is reproducible and suitable as project evidence.
    """
    feature_columns, X_train, X_test, y_train, y_test = split_data(df)
    X = df[feature_columns]
    y = df[TARGET]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    candidates = [
        ("Baseline (majority class)", DummyClassifier(strategy="most_frequent")),
        (
            "Logistic Regression",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE),
        ),
        ("Random Forest (tuned)", None),
    ]

    rows = []
    for name, classifier in candidates:
        pipeline = build_pipeline(X_train, classifier=classifier)
        pipeline.fit(X_train, y_train)
        probabilities = _positive_probabilities(pipeline, X_test)
        predictions = np.where(probabilities >= threshold, "Yes", "No")

        row = {
            "model": name,
            "accuracy": float(accuracy_score(y_test, predictions)),
            "precision": float(
                precision_score(y_test, predictions, pos_label="Yes", zero_division=0)
            ),
            "recall": float(
                recall_score(y_test, predictions, pos_label="Yes", zero_division=0)
            ),
            "f1": float(f1_score(y_test, predictions, pos_label="Yes", zero_division=0)),
            "roc_auc": float(
                roc_auc_score((y_test == "Yes").astype(int), probabilities)
            ),
            "cv_auc": np.nan,
        }

        if name != "Baseline (majority class)":
            scores = cross_val_score(
                build_pipeline(X, classifier=classifier),
                X,
                y,
                cv=cv,
                scoring="roc_auc",
                n_jobs=-1,
            )
            row["cv_auc"] = float(np.mean(scores))

        rows.append(row)

    return pd.DataFrame(rows)


def predict_customer(model, values, feature_columns, threshold=DEFAULT_THRESHOLD):
    """Return probability, threshold decision and a simple risk band."""
    row = pd.DataFrame([{c: values[c] for c in feature_columns}])
    probability = float(_positive_probabilities(model, row)[0])

    if probability >= HIGH_RISK_BAND:
        band = "High"
    elif probability >= threshold:
        band = "Medium"
    else:
        band = "Low"

    return {
        "probability": probability,
        "label": "Yes" if probability >= threshold else "No",
        "band": band,
        "threshold": float(threshold),
    }


def review_flags(values):
    """Heuristic input checks shown alongside a prediction.

    These are transparent business rules, not model explanations. They help the
    user see which entered attributes deserve a manual review.
    """
    rules = [
        ("Payment_Failures_90D", lambda v: v >= 3, "3+ failed payments in 90 days"),
        ("Support_Tickets_90D", lambda v: v >= 5, "5+ support tickets in 90 days"),
        ("Satisfaction_Score", lambda v: v <= 2, "Satisfaction score of 2 or lower"),
        ("Days_Since_Last_Purchase", lambda v: v >= 90, "No purchase for 90+ days"),
        ("App_Logins_30D", lambda v: v <= 5, "5 or fewer app logins in 30 days"),
        ("Avg_Response_Hours", lambda v: v >= 24, "Average support response of 24+ hours"),
        ("Tenure_Months", lambda v: v <= 6, "Customer tenure of 6 months or less"),
    ]

    flags = []
    for column, test, message in rules:
        if column not in values:
            continue
        try:
            if test(float(values[column])):
                flags.append({"field": column, "value": values[column], "message": message})
        except (TypeError, ValueError):
            continue
    return flags


def save_model_bundle(path, model, feature_columns, metrics=None, threshold=DEFAULT_THRESHOLD):
    """Persist the fitted pipeline and its metadata with joblib."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": model,
        "feature_columns": list(feature_columns),
        "metrics": metrics or {},
        "threshold": float(threshold),
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "sklearn_version": __import__("sklearn").__version__,
    }
    joblib.dump(bundle, path)
    return bundle


def load_model_bundle(path):
    """Load a bundle created by :func:`save_model_bundle`."""
    return joblib.load(Path(path))


def save_metrics(path, metrics):
    """Write metrics to JSON so the numbers are reproducible evidence."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return path
