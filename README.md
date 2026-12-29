# AI-Powered Customer Intelligence and Retention Platform

A runnable academic prototype for customer churn analytics and churn-risk
prediction using Python, pandas, scikit-learn and Streamlit.

Project ID: **BCA-S6-MAJOR-AI-001** • UG BCA • Semester 6 • Major Project

## What the prototype does

1. Loads the supplied anonymised client dataset (`data/customer_churn.xlsx`).
2. Cleans the target and prepares numeric and categorical features.
3. Trains a random forest classifier inside a leakage-safe scikit-learn pipeline.
4. Evaluates the model at a configurable business threshold.
5. Lets a retention user explore KPIs, segments, risk indicators and customer-level
   churn risk.
6. Generates reproducible evidence artifacts for the project workbook.

## Features

- Customer KPI dashboard and observed churn rate
- Segment-level churn analysis and risk-indicator charts
- Customer attribute form for churn-risk prediction
- Configurable decision threshold (default 40%)
- Random forest classifier with preprocessing pipeline
- Accuracy, precision, recall, F1, ROC-AUC, majority baseline and confusion matrix
- Threshold trade-off table and model comparison
- Feature importance and a model card with limitations
- Dataset explorer, data dictionary and CSV download
- Reproducible artifacts (`model.joblib`, metrics, charts, architecture diagram)
- 15 automated tests (model + interface)
- Docker packaging for cloud-ready deployment design

## Project structure

```text
AI_Customer_Retention_Project/
├── app.py                      # Streamlit interface (6 pages)
├── model_utils.py              # Data prep, training, evaluation, prediction
├── train_artifacts.py          # Generates reproducible evidence in artifacts/
├── requirements.txt            # Runtime and test dependencies
├── requirements-lock.txt       # Exact versions used for the evidence
├── Dockerfile
├── .dockerignore
├── data/
│   ├── customer_churn.xlsx     # Supplied client dataset (2,200 x 15)
│   └── reference/              # Competitor Alpha/Beta reference files
├── artifacts/                  # Generated evidence (not required to run)
│   ├── model.joblib
│   ├── metrics.json
│   ├── model_comparison.csv
│   ├── feature_importance.csv
│   ├── threshold_tradeoff.csv
│   ├── confusion_matrix.png
│   ├── feature_importance.png
│   ├── threshold_tradeoff.png
│   ├── churn_by_segment.png
│   ├── churn_by_payment_failures.png
│   ├── architecture.png
│   └── summary.txt
├── docs/
│   ├── architecture.md
│   ├── requirements_traceability.md
│   ├── test_plan.md
│   ├── competitor_data_notes.md
│   ├── Student_Project_Workbook_Template.docx
│   ├── Student_Project_Workbook_Completed.docx
│   └── screenshots/            # App screenshots for the workbook
├── tools/
│   ├── fill_workbook.py        # Rebuilds the completed workbook
│   └── capture_screenshots.py  # Captures app screenshots
└── tests/
    ├── test_model.py
    └── test_app.py
```

## Run locally on Windows

1. Install Python 3.10 or 3.11 from https://www.python.org/downloads/. During
   setup, select **Add Python to PATH**.
2. Open the project folder.
3. In File Explorer, click the address bar, type `cmd`, and press Enter.
4. Create and activate a virtual environment:

   ```bat
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```bat
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

6. Start the app:

   ```bat
   streamlit run app.py
   ```

7. Open the local address printed in the terminal, normally
   http://localhost:8501.

To stop the app, press `Ctrl+C` in the terminal.

### Optional configuration

| Variable | Default | Purpose |
|---|---|---|
| `CHURN_DATA_PATH` | `data/customer_churn.xlsx` | Alternative dataset path |
| `CHURN_ARTIFACT_DIR` | `artifacts` | Where generated evidence is written |
| `CHURN_THRESHOLD` | `0.40` | Default decision threshold |

Example:

```bat
set CHURN_THRESHOLD=0.45
streamlit run app.py
```

## Run the tests

```bat
python -m pytest -q
```

The suite covers data cleaning, stratified splitting, metric ranges, threshold
behaviour, unknown categories, feature importance, model persistence and every
Streamlit page.

## Generate evidence artifacts

```bat
python train_artifacts.py
```

This writes the model, metrics, comparison tables, charts and architecture
diagram under `artifacts/`. It is deterministic because the split uses random
seed 42.

## Model approach

- **Target:** `Churned` (`Yes` / `No`)
- **Excluded feature:** `Customer_ID`, because it is an identifier rather than a
  behavioural predictor
- **Features:** 13 (3 categorical, 10 numeric)
- **Split:** stratified 80% training / 20% testing, fixed random seed 42
- **Model:** Random Forest, 300 trees, maximum depth 8, minimum 5 samples per
  leaf, balanced subsample weights
- **Numeric features:** median imputation and scaling
- **Categorical features:** most-frequent imputation and one-hot encoding
  (`handle_unknown="ignore"`)
- **Preprocessing:** inside the scikit-learn pipeline, fitted on training data only

### Actual held-out test results (threshold 40%)

| Metric | Value |
|---|---|
| Accuracy | 0.502 |
| Precision | 0.332 |
| Recall | 0.690 |
| F1-score | 0.448 |
| ROC-AUC | 0.579 |
| Majority-class baseline accuracy | 0.707 |
| Test rows | 440 |
| Actual churners in test set | 129 |
| Confusion matrix `[[TN, FP], [FN, TP]]` | `[[132, 179], [40, 89]]` |

### Why the threshold is 40%, not 50%

At the statistical 0.5 cut-off the model has higher accuracy (about 0.66) but
catches only about 29% of churners. For a retention team, a missed churner is
usually more expensive than a wasted retention offer, so recall matters more.
The 40% threshold was selected by maximising F1 on cross-validated training
predictions (unrounded optimum about 41%), not by tuning on the test set. The
sidebar slider lets the user see the full trade-off.

### Model comparison at the 40% threshold

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | 5-fold CV AUC |
|---|---|---|---|---|---|---|
| Baseline (majority class) | 0.707 | 0.000 | 0.000 | 0.000 | 0.500 | — |
| Logistic Regression | 0.441 | 0.311 | 0.744 | 0.438 | 0.558 | 0.617 |
| Random Forest (tuned) | 0.502 | 0.332 | 0.690 | 0.448 | 0.579 | 0.612 |

### Top model drivers

`Days_Since_Last_Purchase`, `Monthly_Spend_INR`, `Discount_Usage_Pct`,
`Avg_Response_Hours`, `Tenure_Months` and `Payment_Failures_90D` have the
largest aggregated random-forest importances. They are close together, which
reflects the weak signal in the dataset.

## Key exploratory findings

- Overall churn: **29.23%** (643 of 2,200).
- Payment failures: 4 failures → **40.0%** churn vs 0–1 failures → about **22%**.
- Support tickets: 5–7 tickets → **33–37%** churn vs 0–3 tickets → about **22–25%**.
- Satisfaction: scores 1–2 → **35–38%** churn vs score 4 → **21.7%**.
- Region: East **32.35%** vs Central **26.79%**.
- Segment: Growth **30.07%** vs Value **27.93%** — segment alone is a weak
  differentiator.
- Data quality: 0 missing values, 0 duplicate identifiers, valid numeric ranges.

These are associations in historical data, not proof of causation.

## Run with Docker

From the project folder:

```bash
docker build -t customer-retention-app .
docker run --rm -p 8501:8501 customer-retention-app
```

Then open http://localhost:8501. The image includes a health check on
`/_stcore/health`.

> Docker was not installed on the development machine, so the image build could
> not be executed here. The Dockerfile and health check are provided and reviewed.

## Evidence map for the workbook

| Evidence | Location |
|---|---|
| Source code | `app.py`, `model_utils.py`, `train_artifacts.py` |
| Requirements and traceability | `docs/requirements_traceability.md` |
| Architecture and data flow | `docs/architecture.md`, `artifacts/architecture.png` |
| Test plan and results | `docs/test_plan.md`, `artifacts/test_results.txt` |
| Model evaluation | `artifacts/metrics.json`, `artifacts/confusion_matrix.png` |
| Workbook charts | `artifacts/churn_by_segment.png`, `artifacts/churn_by_payment_failures.png` |
| Threshold trade-off | `artifacts/threshold_tradeoff.csv`, `artifacts/threshold_tradeoff.png` |
| Feature importance | `artifacts/feature_importance.csv`, `artifacts/feature_importance.png` |
| Model comparison | `artifacts/model_comparison.csv` |
| Dataset notes | `docs/competitor_data_notes.md` |
| Completed workbook (36 structured answers + embedded figures) | `docs/Student_Project_Workbook_Completed.docx` |
| App screenshots | `docs/screenshots/` |

## Limitations and academic notes

- The dataset has weak churn signal. The strongest absolute correlation is about
  0.14 and cross-validated ROC-AUC is about 0.61, so predictions are modest.
- Accuracy alone is misleading: predicting "No" for everyone scores about 0.707.
- The model is decision support, not an automated decision system.
- Churn associations do not prove causation.
- No authentication, production database, drift monitoring or audit trail is
  included in this academic prototype.
- The supplied "competitor" files contain a data dictionary and blank templates,
  not competitor benchmark data, so no competitor comparisons are fabricated.
- Review all outputs, explain your own implementation, and follow your
  institution's rules on AI-assisted work.

## Suggested screenshots for submission

The generated screenshots are in `docs/screenshots/`:

1. `01_overview_dashboard.png` - KPI cards and churn charts
2. `02_customer_insights_segment.png` - segment churn table and chart
3. `03_customer_insights_risk_indicator.png` - churn rate by payment failures
4. `04_predict_form.png` - prediction form
5. `05_predict_result.png` - prediction result and risk band
6. `06_model_evaluation_metrics.png` - metrics, confusion matrix and threshold table
7. `07_model_evaluation_threshold_and_importance.png` - feature importance and model comparison
8. `08_model_card.png` - limitations and traceability
9. `09_dataset_explorer.png` - data dictionary and missing values

Regenerate them with `python tools/capture_screenshots.py` while the app is
running on port 8503.

## Troubleshooting

- `streamlit is not recognized`: activate `.venv`, then run
  `python -m streamlit run app.py`.
- Missing package error: run `pip install -r requirements.txt` again.
- Dataset not found: confirm `data/customer_churn.xlsx` exists relative to
  `app.py`, or set `CHURN_DATA_PATH`.
- Port already in use: run
  `python -m streamlit run app.py --server.port 8502` and open
  http://localhost:8502.
- Tests fail because the dataset is missing: restore
  `data/customer_churn.xlsx`.
