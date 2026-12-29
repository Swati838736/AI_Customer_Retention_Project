"""Functional and analytical tests for the churn prototype.

Run from the project folder:

    pytest -q
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from model_utils import (
    DEFAULT_THRESHOLD,
    TARGET,
    evaluate_model,
    feature_importance,
    get_feature_columns,
    load_model_bundle,
    predict_customer,
    prepare_data,
    review_flags,
    save_model_bundle,
    train_model,
)

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "customer_churn.xlsx"


@pytest.fixture(scope="session")
def dataset():
    if not DATA_PATH.exists():
        pytest.skip(f"Dataset not found: {DATA_PATH}")
    return prepare_data(pd.read_excel(DATA_PATH))


@pytest.fixture(scope="session")
def trained(dataset):
    return train_model(dataset)


def test_target_is_binary_and_clean(dataset):
    assert set(dataset[TARGET].unique()) == {"Yes", "No"}
    assert dataset[TARGET].isna().sum() == 0


def test_feature_columns_exclude_identifiers(dataset):
    features = get_feature_columns(dataset)
    assert TARGET not in features
    assert "Customer_ID" not in features
    assert len(features) == 13


def test_split_is_stratified(trained):
    assert len(trained["X_train"]) == 1760
    assert len(trained["X_test"]) == 440
    assert int((trained["y_test"] == "Yes").sum()) == 129


def test_metrics_are_in_valid_ranges(trained):
    metrics = evaluate_model(
        trained["model"], trained["X_test"], trained["y_test"], DEFAULT_THRESHOLD
    )
    for key in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
        assert 0.0 <= metrics[key] <= 1.0
    assert sum(sum(row) for row in metrics["confusion"]) == metrics["test_rows"]
    assert metrics["baseline_accuracy"] > 0.70
    assert metrics["roc_auc"] > 0.50


def test_lower_threshold_increases_recall(trained):
    low = evaluate_model(trained["model"], trained["X_test"], trained["y_test"], 0.30)
    high = evaluate_model(trained["model"], trained["X_test"], trained["y_test"], 0.50)
    assert low["recall"] >= high["recall"]
    assert low["flagged_customers"] >= high["flagged_customers"]


def test_prediction_returns_valid_probability(trained):
    values = {}
    for column in trained["feature_columns"]:
        series = trained["X_train"][column]
        if pd.api.types.is_numeric_dtype(series):
            values[column] = float(series.median())
        else:
            values[column] = str(series.mode().iloc[0])

    result = predict_customer(
        trained["model"], values, trained["feature_columns"], DEFAULT_THRESHOLD
    )
    assert 0.0 <= result["probability"] <= 1.0
    assert result["label"] in {"Yes", "No"}
    assert result["band"] in {"Low", "Medium", "High"}
    assert result["threshold"] == DEFAULT_THRESHOLD


def test_unknown_category_is_handled(trained):
    values = {}
    for column in trained["feature_columns"]:
        series = trained["X_train"][column]
        if pd.api.types.is_numeric_dtype(series):
            values[column] = float(series.median())
        else:
            values[column] = "NEVER_SEEN_CATEGORY"

    result = predict_customer(
        trained["model"], values, trained["feature_columns"], DEFAULT_THRESHOLD
    )
    assert 0.0 <= result["probability"] <= 1.0


def test_feature_importance_sums_to_one(trained):
    importance = feature_importance(trained["model"], trained["feature_columns"])
    assert not importance.empty
    assert set(importance["feature"]).issubset(set(trained["feature_columns"]))
    assert np.isclose(importance["importance"].sum(), 1.0, atol=1e-6)


def test_model_bundle_roundtrip(tmp_path, trained):
    path = tmp_path / "model.joblib"
    save_model_bundle(
        path,
        trained["model"],
        trained["feature_columns"],
        metrics={"accuracy": 0.0},
        threshold=DEFAULT_THRESHOLD,
    )
    loaded = load_model_bundle(path)
    assert loaded["feature_columns"] == trained["feature_columns"]
    assert loaded["threshold"] == DEFAULT_THRESHOLD

    original = trained["model"].predict_proba(trained["X_test"].head(10))
    restored = loaded["model"].predict_proba(trained["X_test"].head(10))
    assert np.allclose(original, restored)


def test_review_flags_detect_risk_and_clear_safe_profiles():
    risky = {
        "Payment_Failures_90D": 4,
        "Support_Tickets_90D": 6,
        "Satisfaction_Score": 1,
        "Days_Since_Last_Purchase": 100,
        "App_Logins_30D": 2,
        "Avg_Response_Hours": 30,
        "Tenure_Months": 3,
    }
    safe = {
        "Payment_Failures_90D": 0,
        "Support_Tickets_90D": 1,
        "Satisfaction_Score": 5,
        "Days_Since_Last_Purchase": 10,
        "App_Logins_30D": 25,
        "Avg_Response_Hours": 4,
        "Tenure_Months": 40,
    }
    assert len(review_flags(risky)) == 7
    assert review_flags(safe) == []


def test_prepare_data_drops_invalid_targets_and_blanks():
    raw = pd.DataFrame(
        {
            "Customer_ID": ["A", "B", "C", "D"],
            "Age_Group": ["18-24", "25-34", "  ", "35-44"],
            TARGET: [" yes ", "Maybe", "NO", "yes"],
            "Tenure_Months": [1, 2, 3, 4],
        }
    )
    cleaned = prepare_data(raw)
    assert len(cleaned) == 3
    assert set(cleaned[TARGET].unique()) == {"Yes", "No"}
    assert cleaned.attrs["dropped_rows"] == 1
    assert pd.isna(cleaned.loc[cleaned["Customer_ID"] == "C", "Age_Group"]).all()
