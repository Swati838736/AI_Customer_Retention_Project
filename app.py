"""Streamlit interface for the AI-Powered Customer Intelligence & Retention Platform.

The interface contains presentation logic only. Data cleaning, model training,
evaluation and prediction live in ``model_utils.py`` so they can be tested and
reused by ``train_artifacts.py``.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from model_utils import (
    DATA_DICTIONARY,
    DEFAULT_THRESHOLD,
    TARGET,
    THRESHOLD_SELECTION_NOTE,
    compare_models,
    evaluate_model,
    feature_importance,
    load_data,
    predict_customer,
    prepare_data,
    review_flags,
    train_model,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = Path(os.getenv("CHURN_DATA_PATH", BASE_DIR / "data" / "customer_churn.xlsx"))
ARTIFACT_DIR = Path(os.getenv("CHURN_ARTIFACT_DIR", BASE_DIR / "artifacts"))

st.set_page_config(
    page_title="Customer Intelligence & Retention",
    page_icon="📊",
    layout="wide",
)
st.title("AI-Powered Customer Intelligence & Retention Platform")
st.caption(
    "Academic prototype • Customer churn analytics, risk prediction, and retention insights"
)


@st.cache_resource(show_spinner=False)
def get_training_bundle(path, mtime):
    """Load, clean and train once per dataset version (cached across sessions)."""
    df = prepare_data(load_data(path))
    bundle = train_model(df)
    metrics = evaluate_model(
        bundle["model"], bundle["X_test"], bundle["y_test"], DEFAULT_THRESHOLD
    )
    importance = feature_importance(bundle["model"], bundle["feature_columns"])
    return df, bundle, metrics, importance


@st.cache_data(show_spinner=False)
def get_comparison(path, mtime):
    """Model comparison is only computed when the evaluation page is opened."""
    df = prepare_data(load_data(path))
    return compare_models(df)


if not DATA_PATH.exists():
    st.error(f"Dataset not found: {DATA_PATH}")
    st.info("Confirm that data/customer_churn.xlsx exists relative to app.py.")
    st.stop()

try:
    with st.spinner("Training and evaluating the churn model..."):
        df, bundle, base_metrics, importance = get_training_bundle(
            str(DATA_PATH), DATA_PATH.stat().st_mtime
        )
except Exception as exc:  # pragma: no cover - defensive UI guard
    st.error(f"Could not load or train on the dataset: {exc}")
    st.stop()

if TARGET not in df.columns:
    st.error(f"Required target column '{TARGET}' was not found.")
    st.stop()

model = bundle["model"]
feature_columns = bundle["feature_columns"]

# ---------------------------------------------------------------------------
# Sidebar: navigation and the business decision threshold
# ---------------------------------------------------------------------------
st.sidebar.header("Navigation")
page = st.sidebar.radio(
    "Choose a page",
    [
        "Overview Dashboard",
        "Customer Insights",
        "Predict Churn Risk",
        "Model Evaluation",
        "Model Card",
        "Dataset Explorer",
    ],
)

st.sidebar.divider()
st.sidebar.subheader("Decision settings")
threshold = st.sidebar.slider(
    "Churn decision threshold",
    min_value=0.20,
    max_value=0.60,
    value=min(max(DEFAULT_THRESHOLD, 0.20), 0.60),
    step=0.05,
    help=(
        "A customer is flagged when the predicted churn probability is at or above "
        "this value. Lower thresholds catch more churners but create more false alarms."
    ),
)
st.sidebar.caption(f"A customer is flagged when P(churn) ≥ **{threshold:.0%}**")
st.sidebar.info(
    f"Default {DEFAULT_THRESHOLD:.0%} is a retention-oriented choice: it trades some "
    "precision for much higher recall. Change it to see the trade-off on the Model "
    "Evaluation page. " + THRESHOLD_SELECTION_NOTE
)

metrics = evaluate_model(model, bundle["X_test"], bundle["y_test"], threshold)

# ---------------------------------------------------------------------------
# Page: Overview Dashboard
# ---------------------------------------------------------------------------
if page == "Overview Dashboard":
    st.subheader("Customer KPI Dashboard")

    total = len(df)
    churned = int((df[TARGET] == "Yes").sum())
    retained = total - churned
    churn_rate = (churned / total * 100) if total else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total customers", f"{total:,}")
    c2.metric("Churned customers", f"{churned:,}")
    c3.metric("Retained customers", f"{retained:,}")
    c4.metric("Observed churn rate", f"{churn_rate:.2f}%")

    dropped = df.attrs.get("dropped_rows", 0)
    missing = df.attrs.get("missing_values", int(df.isna().sum().sum()))
    st.caption(
        f"Data quality: {dropped:,} row(s) removed because the target was not Yes/No • "
        f"{missing:,} missing value(s) in the cleaned dataset."
    )

    st.markdown("### Churn distribution")
    counts = df[TARGET].value_counts().reindex(["Yes", "No"], fill_value=0)
    left, right = st.columns(2)
    with left:
        st.bar_chart(
            pd.DataFrame(
                {"Customers": [counts["Yes"], counts["No"]]},
                index=["Churned", "Not churned"],
            )
        )
        st.caption("Customer count by observed churn status.")
    with right:
        if "Customer_Segment" in df.columns:
            seg = pd.crosstab(df["Customer_Segment"], df[TARGET], normalize="index") * 100
            if "Yes" not in seg.columns:
                seg["Yes"] = 0
            st.bar_chart(seg[["Yes"]].rename(columns={"Yes": "Churn rate (%)"}))
            st.caption("Churn rate by customer segment (%). Differences are small in this dataset.")

    st.info(
        "The observed churn rate describes this historical dataset; it does not prove why "
        "customers churn. Use the Customer Insights page to compare segments and indicators."
    )

# ---------------------------------------------------------------------------
# Page: Customer Insights
# ---------------------------------------------------------------------------
elif page == "Customer Insights":
    st.subheader("Customer-level and segment-level insights")

    segment_candidates = [c for c in ["Customer_Segment", "Region", "Age_Group"] if c in df.columns]
    segment_col = st.selectbox("Select a segment field", segment_candidates or [TARGET])

    if segment_col != TARGET:
        insight = (
            df.groupby(segment_col, dropna=False)
            .agg(
                Customers=(TARGET, "size"),
                Churned=(TARGET, lambda s: (s == "Yes").sum()),
            )
            .reset_index()
        )
        insight["Churn_Rate_Pct"] = (insight["Churned"] / insight["Customers"] * 100).round(2)
        st.dataframe(insight, use_container_width=True, hide_index=True)
        st.bar_chart(insight.set_index(segment_col)["Churn_Rate_Pct"])
        st.caption(f"Churn rate by {segment_col} (%). Association is not proof of causation.")

    st.divider()
    st.markdown("### Risk indicators")
    risk_candidates = [
        c
        for c in [
            "Payment_Failures_90D",
            "Support_Tickets_90D",
            "Satisfaction_Score",
            "Days_Since_Last_Purchase",
            "App_Logins_30D",
            "Tenure_Months",
        ]
        if c in df.columns
    ]
    if risk_candidates:
        risk_field = st.selectbox("Churn rate by indicator value", risk_candidates)
        by_value = (
            df.groupby(risk_field)[TARGET]
            .apply(lambda s: (s == "Yes").mean() * 100)
            .rename("Churn rate (%)")
        )
        st.bar_chart(by_value)
        st.caption(
            f"Churn rate for each observed value of {risk_field}. "
            "Higher values are not automatically causal."
        )

    st.divider()
    st.markdown("### Average numeric measures by churn status")
    numeric_candidates = [
        c
        for c in [
            "Tenure_Months",
            "Monthly_Spend_INR",
            "Transactions_90D",
            "Support_Tickets_90D",
            "Avg_Response_Hours",
            "Satisfaction_Score",
            "App_Logins_30D",
            "Days_Since_Last_Purchase",
            "Discount_Usage_Pct",
            "Payment_Failures_90D",
        ]
        if c in df.columns
    ]
    if numeric_candidates:
        metric = st.selectbox("Compare average numeric measure", numeric_candidates)
        comparison = (
            df.groupby(TARGET)[metric]
            .mean()
            .reindex(["Yes", "No"])
            .rename(index={"Yes": "Churned", "No": "Not churned"})
        )
        st.bar_chart(comparison)
        st.caption(
            f"Average {metric} by observed churn status. Association is not proof of causation."
        )

# ---------------------------------------------------------------------------
# Page: Predict Churn Risk
# ---------------------------------------------------------------------------
elif page == "Predict Churn Risk":
    st.subheader("Predict churn risk for a customer")
    st.write(
        "Enter customer attributes below. The model returns a risk estimate to "
        "support—not replace—human decisions."
    )

    with st.form("customer_form"):
        values = {}
        cols = st.columns(2)
        for idx, col in enumerate(feature_columns):
            series = df[col]
            with cols[idx % 2]:
                label = col.replace("_", " ")
                if pd.api.types.is_numeric_dtype(series):
                    default = float(series.median()) if series.notna().any() else 0.0
                    is_integer = pd.api.types.is_integer_dtype(series)
                    values[col] = st.number_input(
                        label,
                        value=default,
                        step=1.0 if is_integer else 0.1,
                        format="%.0f" if is_integer else "%.1f",
                    )
                else:
                    options = sorted(series.dropna().astype(str).unique().tolist()) or ["Unknown"]
                    values[col] = st.selectbox(label, options)
        submitted = st.form_submit_button("Predict churn risk", type="primary")

    if submitted:
        result = predict_customer(model, values, feature_columns, threshold)
        probability = result["probability"]

        c1, c2, c3 = st.columns(3)
        c1.metric("Estimated churn probability", f"{probability:.1%}")
        c2.metric("Decision threshold", f"{threshold:.0%}")
        c3.metric("Model classification", "Higher risk (Yes)" if result["label"] == "Yes" else "Lower risk (No)")
        st.progress(min(max(probability, 0.0), 1.0))

        if result["band"] == "High":
            st.error(
                "High risk: review recent support issues, service experience and suitable "
                "retention options."
            )
        elif result["band"] == "Medium":
            st.warning(
                "Medium risk: monitor engagement and consider a proactive customer check-in."
            )
        else:
            st.success(
                "Low risk: no immediate high-risk signal from this model. Continue normal "
                "customer care."
            )

        flags = review_flags(values)
        st.markdown("#### Inputs worth reviewing")
        if flags:
            for flag in flags:
                st.write(
                    f"- **{flag['message']}** — entered value: `{flag['value']}` "
                    f"(`{flag['field']}`)"
                )
            st.caption(
                "These are transparent business rules based on the entered values, "
                "not the model's internal explanation."
            )
        else:
            st.write("No rule-based warning was triggered by the entered values.")

        st.markdown("#### Model-wide top drivers")
        top = importance.head(5).copy()
        top["importance"] = top["importance"].round(3)
        st.dataframe(top, use_container_width=True, hide_index=True)
        st.caption(
            "Global feature importance from the random forest. It describes the model "
            "overall, not an individual decision. Predictions are decision support only."
        )

# ---------------------------------------------------------------------------
# Page: Model Evaluation
# ---------------------------------------------------------------------------
elif page == "Model Evaluation":
    st.subheader("Held-out test-set evaluation")
    st.caption(
        f"Metrics use a stratified 80/20 split (seed 42) and a decision threshold of "
        f"**{threshold:.0%}**. Lower the threshold in the sidebar to trade precision for recall."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Accuracy", f"{metrics['accuracy']:.3f}")
    c2.metric("Precision", f"{metrics['precision']:.3f}")
    c3.metric("Recall", f"{metrics['recall']:.3f}")
    c4.metric("F1-score", f"{metrics['f1']:.3f}")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("ROC-AUC", f"{metrics['roc_auc']:.3f}")
    c6.metric("Majority baseline", f"{metrics['baseline_accuracy']:.3f}")
    c7.metric("Customers flagged", f"{metrics['flagged_customers']:,}")
    c8.metric("Actual churners", f"{metrics['actual_churners']:,}")

    st.info(
        f"Accuracy alone is misleading here: predicting 'No' for every customer would score "
        f"about {metrics['baseline_accuracy']:.1%}. The model is therefore judged mainly on "
        "recall (churners caught), precision and ROC-AUC."
    )

    st.markdown("#### Confusion matrix")
    st.write("Rows = actual, columns = predicted; order: No, Yes.")
    st.dataframe(
        pd.DataFrame(
            metrics["confusion"],
            index=["Actual No", "Actual Yes"],
            columns=["Predicted No", "Predicted Yes"],
        ),
        use_container_width=True,
    )

    st.markdown("#### Threshold trade-off")
    tradeoff = pd.DataFrame(metrics["threshold_table"])
    st.dataframe(
        tradeoff.style.format(
            {
                "threshold": "{:.0%}",
                "precision": "{:.3f}",
                "recall": "{:.3f}",
                "f1": "{:.3f}",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "A retention team usually prefers higher recall because missing a churner is "
        "costlier than a wasted retention offer. The default 40% threshold reflects that."
    )

    st.markdown("#### Feature importance")
    top_importance = importance.head(12).set_index("feature")["importance"]
    st.bar_chart(top_importance)
    st.caption(
        "Importances are close together, which shows the dataset has only weak churn signal. "
        "Do not present these associations as causal effects."
    )

    st.markdown("#### Model comparison")
    with st.spinner("Comparing baseline, logistic regression and random forest..."):
        comparison = get_comparison(str(DATA_PATH), DATA_PATH.stat().st_mtime)
    comparison_display = comparison.copy()
    for column in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
        comparison_display[column] = comparison_display[column].map(
            lambda value: f"{value:.3f}"
        )
    comparison_display["cv_auc"] = comparison_display["cv_auc"].map(
        lambda value: "n/a" if pd.isna(value) else f"{value:.3f}"
    )
    st.dataframe(comparison_display, use_container_width=True, hide_index=True)
    st.caption(
        "5-fold cross-validated ROC-AUC (cv_auc) is more reliable than a single split. "
        "Values near 0.5 would mean the model is no better than random ranking."
    )

    st.markdown(
        """
        **How to interpret:** Recall indicates the share of actual churners identified.
        Precision indicates how many customers flagged as churn risks actually churned in
        the test set. Accuracy alone can hide missed churners, so review recall, precision
        and F1 together. Results are generated locally and may vary if the dataset or model
        settings change.
        """
    )

# ---------------------------------------------------------------------------
# Page: Model Card
# ---------------------------------------------------------------------------
elif page == "Model Card":
    st.subheader("Model card and limitations")

    st.markdown(
        f"""
        **Intended use.** Decision support for a retention team: rank customers by churn
        risk and prioritise human follow-up. It is an academic prototype, not an automated
        decision system.

        **Not intended for.** Denying service, pricing decisions, automated account closure,
        credit decisions, or any use with real personal data without governance approval.

        **Data.** 2,200 anonymised customer records with 15 columns. The target is `Churned`
        (`Yes`/`No`). The shipped dataset has no missing values and no duplicate identifiers.

        **Model.** Random Forest classifier (300 trees, max depth 8, minimum 5 samples per
        leaf, balanced subsample weights) inside a scikit-learn pipeline with median
        imputation and scaling for numeric fields, and most-frequent imputation plus one-hot
        encoding for categorical fields.

        **Split and threshold.** Stratified 80/20 train/test split with random seed 42.
        The default decision threshold is **{threshold:.0%}**, chosen to favour recall.
        {THRESHOLD_SELECTION_NOTE}

        **Evaluation.** Accuracy {metrics['accuracy']:.3f}, precision {metrics['precision']:.3f},
        recall {metrics['recall']:.3f}, F1 {metrics['f1']:.3f}, ROC-AUC {metrics['roc_auc']:.3f}
        on the held-out test set. Majority-class baseline accuracy is
        {metrics['baseline_accuracy']:.3f}.
        """
    )

    st.markdown("#### Known limitations")
    st.markdown(
        """
        - The dataset has weak churn signal: the strongest single correlation is about 0.14,
          and cross-validated ROC-AUC is only around 0.6.
        - The model misses many churners at the 50% threshold; the 35% default improves
          recall but creates more false positives.
        - Feature importance shows association, not causation. Retention actions must be
          tested, not assumed to work.
        - The prototype retrains on the supplied file and has no production monitoring,
          drift detection, authentication or audit trail.
        - Segment differences are small (for example Growth 30.1% vs Value 27.9% churn),
          so segment-only targeting is weak.
        """
    )

    st.markdown("#### Privacy and ethics")
    st.markdown(
        """
        - `Customer_ID` is excluded from the feature set, and the supplied data is anonymised.
        - Predictions should be reviewed by a human and never used to deny service.
        - The app displays only aggregate data and user-entered attributes; it does not
          expose personal records through the prediction form.
        - Risk bands are illustrative project rules, not validated business policy.
        """
    )

    st.markdown("#### Requirements traceability")
    traceability = pd.DataFrame(
        [
            ("FR-01", "Display total, churned and retained customers", "Overview Dashboard", "Implemented"),
            ("FR-02", "Calculate and display observed churn rate", "Overview Dashboard", "Implemented"),
            ("FR-03", "Compare churn across segments", "Customer Insights", "Implemented"),
            ("FR-04", "Accept customer attributes and show risk", "Predict Churn Risk", "Implemented"),
            ("FR-05", "Display metrics and confusion matrix", "Model Evaluation", "Implemented"),
            ("FR-06", "Display dataset and missing values", "Dataset Explorer", "Implemented"),
            ("NFR-01", "Understandable labels and outputs", "All pages", "Implemented"),
            ("NFR-02", "Separate data/model logic from UI", "model_utils.py", "Implemented"),
            ("NFR-03", "Reproducible split and seed", "model_utils.py (seed 42)", "Implemented"),
            ("NFR-04", "Portable packaging", "Dockerfile, requirements.txt", "Implemented"),
        ],
        columns=["ID", "Requirement", "Evidence in prototype", "Status"],
    )
    st.dataframe(traceability, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# Page: Dataset Explorer
# ---------------------------------------------------------------------------
elif page == "Dataset Explorer":
    st.subheader("Dataset Explorer")
    st.write(f"Rows: **{len(df):,}** | Columns: **{len(df.columns)}**")
    st.caption(
        f"Rows removed during cleaning: {df.attrs.get('dropped_rows', 0):,} • "
        f"Missing values after cleaning: {df.attrs.get('missing_values', int(df.isna().sum().sum())):,}"
    )

    st.markdown("#### Data dictionary")
    st.dataframe(DATA_DICTIONARY, use_container_width=True, hide_index=True)

    st.markdown("#### Missing values by column")
    missing = df.isna().sum().rename("Missing values").to_frame()
    st.dataframe(missing, use_container_width=True)

    st.markdown("#### Cleaned dataset")
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.download_button(
        "Download cleaned dataset as CSV",
        df.to_csv(index=False).encode("utf-8"),
        "customer_churn_cleaned.csv",
        "text/csv",
    )

st.divider()
st.caption(
    "Prototype disclaimer: predictions are estimates from historical data and must not be "
    "treated as guaranteed outcomes."
)
