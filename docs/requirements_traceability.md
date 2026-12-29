# Requirements Traceability

## Functional requirements

| ID | Requirement | Acceptance criteria | Implementation | Test evidence | Status |
|---|---|---|---|---|---|
| FR-01 | Display total, churned and retained customer counts | Four KPI cards show correct values for the loaded dataset | `app.py` Overview Dashboard | `tests/test_app.py::test_app_starts_without_exception`; manual KPI check | Implemented |
| FR-02 | Calculate and display observed churn rate | Churn rate equals churned / total × 100, shown to two decimals | `app.py` Overview Dashboard | KPI check: 643 / 2,200 = 29.23% | Implemented |
| FR-03 | Compare churn across customer segments | User can select segment field and see churn-rate table and chart | `app.py` Customer Insights | `tests/test_app.py::test_every_page_renders_without_exception` | Implemented |
| FR-04 | Accept customer attributes and display a churn-risk estimate | Form accepts all 13 features and returns a probability and classification | `app.py` Predict Churn Risk; `model_utils.predict_customer` | `tests/test_app.py::test_prediction_form_returns_a_probability`; `tests/test_model.py::test_prediction_returns_valid_probability` | Implemented |
| FR-05 | Display model evaluation metrics and a confusion matrix | Accuracy, precision, recall, F1, ROC-AUC, baseline and confusion matrix are visible | `app.py` Model Evaluation | `tests/test_model.py::test_metrics_are_in_valid_ranges` | Implemented |
| FR-06 | Display the dataset and missing-value counts | Row/column counts, data dictionary, missing-value table and full data are visible | `app.py` Dataset Explorer | `tests/test_app.py::test_every_page_renders_without_exception` | Implemented |
| FR-07 | Support a configurable decision threshold | Slider changes the flagging threshold and updates metrics | `app.py` sidebar; `model_utils.evaluate_model` | `tests/test_model.py::test_lower_threshold_increases_recall` | Implemented |
| FR-08 | Show the main model drivers | Feature-importance table/chart is available | `app.py` Predict and Model Evaluation | `tests/test_model.py::test_feature_importance_sums_to_one` | Implemented |
| FR-09 | Provide reproducible evidence artifacts | Script writes model, metrics, charts and comparison table | `train_artifacts.py`; `artifacts/` | `artifacts/summary.txt` | Implemented |

## Non-functional requirements

| ID | Requirement | Why it matters | Implementation | Status |
|---|---|---|---|---|
| NFR-01 | Usable labels and understandable outputs | The prototype is for a non-technical retention team | Plain-language labels, captions and risk bands | Implemented |
| NFR-02 | Maintainable separation of concerns | Analytics must be testable and reusable | `model_utils.py` separated from `app.py` | Implemented |
| NFR-03 | Reproducibility | Results must be explainable and repeatable | Fixed seed 42, stratified split, pinned versions in `requirements-lock.txt` | Implemented |
| NFR-04 | Portability | The solution must be deployable | `Dockerfile`, `.dockerignore`, `requirements.txt` | Implemented |
| NFR-05 | Data privacy | The dataset is anonymised and identifiers must not influence the model | `Customer_ID` excluded; no personal data displayed | Implemented |
| NFR-06 | Graceful failure | A missing or malformed dataset should not crash silently | `app.py` checks file existence and shows an error | Implemented |
| NFR-07 | Testability | Behaviour should be verifiable without manual clicking | 15 automated tests (model + interface) | Implemented |

## Scope boundaries

- No authentication, user accounts or role-based access.
- No production database; the prototype reads a supplied Excel file.
- No automated retention campaign execution; recommendations are decision support.
- No real-time streaming or external CRM integration.
- No claim of causal impact from observational associations.
