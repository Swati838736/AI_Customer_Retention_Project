# Test Plan and Results

Environment: Windows, Python 3.11.9, Streamlit 1.66.0, scikit-learn 1.9.1,
pandas 2.3.3. Automated suite run with `python -m pytest -q`.

| Test ID | Module | Scenario | Expected result | Actual result | Pass/Fail |
|---|---|---|---|---|---|
| TC-01 | Application | Start the app with the supplied dataset | App loads without exception and shows the title | Loaded; 0 console errors in browser; `test_app_starts_without_exception` passed | Pass |
| TC-02 | Dashboard | Check KPI cards | 2,200 total, 643 churned, 1,557 retained, 29.23% churn | All four values correct | Pass |
| TC-03 | Insights | Select a segment field | Churn-rate table and bar chart render | Rendered for `Customer_Segment`, `Region` and `Age_Group` | Pass |
| TC-04 | Insights | Select a risk indicator | Churn rate by indicator value renders | Rendered for all six indicators | Pass |
| TC-05 | Prediction | Submit the form with default values | Probability and classification are shown | Probability returned; `test_prediction_form_returns_a_probability` passed | Pass |
| TC-06 | Prediction | Enter an unseen category | Pipeline handles it without crashing | `handle_unknown="ignore"`; probability in [0, 1] | Pass |
| TC-07 | Evaluation | Open the evaluation page | Accuracy, precision, recall, F1, ROC-AUC, baseline and confusion matrix render | Rendered; `test_metrics_are_in_valid_ranges` passed | Pass |
| TC-08 | Evaluation | Lower the threshold | Recall and number of flagged customers increase | `test_lower_threshold_increases_recall` passed | Pass |
| TC-09 | Evaluation | Compare models | Baseline, logistic regression and random forest comparison table renders | `artifacts/model_comparison.csv` generated | Pass |
| TC-10 | Explorer | Open the dataset explorer | Row/column counts, data dictionary, missing values and data render | Rendered; 0 missing values, 0 duplicate IDs | Pass |
| TC-11 | Explorer | Download the cleaned dataset | A readable CSV file is produced | Button rendered; CSV encoding verified in code review | Pass |
| TC-12 | Packaging | Build and run the Docker image | Image builds and health check returns 200 | Not executed — Docker is not installed on the development machine; `Dockerfile` reviewed and health check configured | Not run |
| TC-13 | Automated suite | Run `python -m pytest -q` | All tests pass | 15 passed | Pass |
| TC-14 | Data quality | Profile the supplied dataset | No duplicate IDs, no missing values, valid ranges | 2,200 rows, 0 duplicates, 0 missing values, ranges valid | Pass |
| TC-15 | Persistence | Save and reload the model bundle | Predictions are identical after reload | `test_model_bundle_roundtrip` passed | Pass |

## Commands used

```bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe train_artifacts.py
.venv\Scripts\python.exe -m streamlit run app.py
```

## Defects and limitations found

1. The original model used the statistical 0.5 threshold and missed 98 of 129
   test-set churners. Fixed by evaluating a threshold table and selecting 0.40
   from cross-validated training predictions.
2. The original model was retrained on every session. Fixed with
   `st.cache_resource`, keyed on the dataset modification time.
3. Accuracy alone was misleading because the majority-class baseline is 70.68%.
   The evaluation page now reports the baseline, ROC-AUC and recall explicitly.
4. The dataset has weak signal (maximum absolute correlation about 0.14 and
   cross-validated ROC-AUC about 0.61), so the model is presented as decision
   support, not an automated decision system.
5. Docker execution could not be verified on the development machine because
   Docker is not installed. The Dockerfile and health check are provided for
   deployment on a machine with Docker.
