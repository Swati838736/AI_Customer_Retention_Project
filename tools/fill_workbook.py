"""Fill the supplied Student Project Workbook with project-specific answers.

Source : docs/Student_Project_Workbook_Template.docx
Output : docs/Student_Project_Workbook_Completed.docx

Every one of the 36 answers is structured with explicit labelled elements such as
DEFINITION, FORMULA, PSEUDOCODE, DIAGRAM, METRIC and DECISION RULE, as required
by the workbook's "Illustrative Reference" instruction. Two evidence charts are
embedded after Activity 4 Question 3 and the architecture diagram after
Activity 8 Question 1.

Declaration checkboxes are deliberately left for the student to tick.
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE = BASE_DIR / "docs" / "Student_Project_Workbook_Template.docx"
OUTPUT = BASE_DIR / "docs" / "Student_Project_Workbook_Completed.docx"
ARTIFACT_DIR = BASE_DIR / "artifacts"

# Figures are inserted after these zero-based answer indexes (marker order).
WORKBOOK_FIGURES = {
    11: [
        (
            ARTIFACT_DIR / "churn_by_segment.png",
            "Figure 1: Churn rate by customer segment (Growth 30.07%, Premium 29.63%, "
            "Value 27.93%) compared with the overall churn rate of 29.23%.",
        ),
        (
            ARTIFACT_DIR / "churn_by_payment_failures.png",
            "Figure 2: Churn rate by payment failures in the last 90 days: 21.87% at 0 "
            "failures rising to 39.95% at 4 failures (dashed line = overall 29.23%).",
        ),
    ],
    21: [
        (
            ARTIFACT_DIR / "architecture.png",
            "Figure 3: Platform architecture and data flow - model_utils.py analytics "
            "layer, app.py Streamlit interface, artifacts/ evidence and Docker packaging.",
        ),
    ],
}

ANSWERS = [
    # ------------------------------------------------------------------ Activity 1
    """DEFINITION: The prototype improves retention decision-making by ranking customers by churn risk so the retention team can prioritise human follow-up instead of contacting all 2,200 customers.
METRIC: Observed churn rate = 643 / 2,200 x 100 = 29.23%; held-out recall = 0.690; precision = 0.332; F1 = 0.448; ROC-AUC = 0.579; 268 of 440 test customers flagged at the 40% threshold.
FORMULA: recall = TP / (TP + FN); precision = TP / (TP + FP); F1 = 2 x precision x recall / (precision + recall).
DECISION RULE: A customer is prioritised for follow-up when predicted P(churn) >= 0.40. A future business KPI is retained customers or retained revenue among contacted customers versus a control group, which this observational prototype cannot prove.""",
    """DEFINITION: A measurable outcome is a target that can be checked on the held-out test set without using future information.
DECISION RULE: Success = recall >= 0.65 of actual churners while precision >= 0.30, so the retention team receives a prioritised list with manageable false alarms.
METRIC: Measured at the 40% threshold: churn rate = 643 / 2,200 x 100 = 29.23%; recall = TP / (TP + FN) = 89 / (89 + 40) = 0.690; precision = TP / (TP + FP) = 89 / (89 + 179) = 0.332; F1 = 2 x (0.332 x 0.690) / (0.332 + 0.690) = 0.448; ROC-AUC = 0.579 on 440 test rows.
NOTE: The recall target (>= 0.65) is met at 0.690 and the precision target (>= 0.30) is met at 0.332. A real reduction in churn would require a controlled retention campaign and is not claimed from this observational dataset.""",
    """DEFINITION: Out of scope means capabilities deliberately excluded from the academic prototype to keep it feasible, explainable and ethical.
DIAGRAM:
  In scope: dataset analysis -> churn model -> risk score -> decision-support UI
  Out of scope: CRM/email/SMS integration | automated offers or pricing | authentication | production database | payment processing
  Out of scope (continued): causal impact proof | competitor benchmarking | deep learning/NLP | mobile app | real personal data
DECISION RULE: The prototype only ranks risk and suggests follow-up; a human decides and executes any retention action. The supplied competitor files contain only a data dictionary and blank templates, so no competitor benchmark is claimed.""",
    # ------------------------------------------------------------------ Activity 2
    """DEFINITION: A functional requirement is an observable behaviour the platform must perform.
REQUIREMENTS:
- FR-01: Display total, churned and retained customer counts.
- FR-02: Calculate and display the observed churn rate.
- FR-03: Compare churn across customer segments and risk indicators.
- FR-04: Accept 13 customer attributes and return a churn probability, classification and risk band.
- FR-05: Display evaluation metrics and a confusion matrix.
- FR-06: Display the dataset, data dictionary and missing-value counts.
METRIC: Nine implemented requirements (FR-01 to FR-09) are mapped to screens and tests in docs/requirements_traceability.md; the additional three are FR-07 configurable threshold, FR-08 feature importance and FR-09 CSV download / evidence artifacts.""",
    """DEFINITION: A requirement is observable when a user or test can see whether the system did it.
PSEUDOCODE:
  GIVEN the app is opened with data/customer_churn.xlsx
  WHEN the dataset loads
    THEN show total, churned, retained and churn-rate values (FR-01, FR-02)
  WHEN the user selects a segment field
    THEN show a churn-rate table and bar chart (FR-03)
  WHEN the user submits the 13-field form
    THEN show P(churn), threshold label, risk band and review flags (FR-04)
  WHEN the user moves the threshold slider
    THEN recompute precision, recall, F1, flagged count and confusion matrix (FR-05, FR-07)
  WHEN the user opens Dataset Explorer
    THEN show rows, columns, data dictionary, missing values and CSV download (FR-06, FR-09)
DECISION RULE: Pass if the stated output appears without an exception. Each behaviour is exercised in the running app and covered by the automated tests; the full mapping is in docs/requirements_traceability.md.""",
    """DEFINITION: A non-functional requirement describes a quality attribute (how well the system works) rather than a feature.
METRIC:
- NFR-01 Usability: labels, captions and risk bands are readable by a non-technical retention user; without it a correct probability can be misread.
- NFR-02 Maintainability: model logic is isolated in model_utils.py, so analytics can be tested without Streamlit and reused by train_artifacts.py.
- NFR-03 Reproducibility: fixed seed 42, stratified split and pinned versions in requirements-lock.txt let anyone regenerate the reported metrics.
DECISION RULE: A change is acceptable only if pytest stays at 15 passed, metrics regenerate identically and outputs remain plain-language. Also implemented: privacy (Customer_ID excluded), portability (Dockerfile), graceful failure (missing-file message) and testability (15 tests).""",
    # ------------------------------------------------------------------ Activity 3
    """DEFINITION: A useful predictor is a field available before churn that shows a measurable association with the churn outcome.
METRIC: Correlations with Churned: Payment_Failures_90D 0.136, Support_Tickets_90D 0.098, Satisfaction_Score -0.098, Days_Since_Last_Purchase 0.079, Discount_Usage_Pct -0.041, App_Logins_30D -0.031, Transactions_90D 0.026, Tenure_Months -0.017, Monthly_Spend_INR -0.014, Avg_Response_Hours -0.005.
METRIC: Random-forest importance top six: Days_Since_Last_Purchase 0.118, Monthly_Spend_INR 0.102, Discount_Usage_Pct 0.093, Avg_Response_Hours 0.092, Tenure_Months 0.086, Payment_Failures_90D 0.086.
DECISION RULE: Keep all 13 behavioural and demographic features because importances are close (about 0.03-0.12); treat weak categorical fields (Age_Group, Region, Customer_Segment) as secondary and verify with cross-validation.""",
    """DEFINITION: A feature hypothesis links an observed association to a plausible behaviour without claiming that the feature causes churn.
DIAGRAM:
  Payment_Failures_90D     -> billing friction / payment method problem      -> churn risk?
  Support_Tickets_90D      -> unresolved problem / effort to get help        -> churn risk?
  Satisfaction_Score       -> poor service experience                        -> churn risk?
  Days_Since_Last_Purchase -> disengagement                                  -> churn risk?
  App_Logins_30D           -> weak habit / low perceived value               -> churn risk?
  Tenure_Months            -> weak relationship with the company             -> churn risk?
  Avg_Response_Hours       -> slow service                                   -> churn risk?
  Discount_Usage_Pct       -> price sensitivity                              -> churn risk?
DECISION RULE: Treat every arrow as a hypothesis and test it with a controlled experiment or better data before using it as a retention lever. The dataset is observational (max |r| about 0.14), so no causal effect is claimed.""",
    """DEFINITION: Class imbalance means one outcome occurs much more often than the other; data quality means the data is complete, valid and representative.
METRIC: 2,200 rows x 15 columns; 643 churned (29.23%) vs 1,557 retained (70.77%); 0 missing values; 0 duplicate Customer_IDs; Satisfaction_Score range 1-5; no negative numeric values.
FORMULA: majority-class accuracy = max(1,557; 643) / 2,200 = 0.707; imbalance ratio = 1,557 / 643 = 2.42 : 1.
DECISION RULE: Do not judge the model by accuracy alone (the all-"No" baseline scores 0.707); also report recall, precision, F1 and ROC-AUC, use stratified splitting and class weights, and document the weak signal (max |r| about 0.14, CV AUC about 0.61) plus the lack of a time column.""",
    # ------------------------------------------------------------------ Activity 4
    """DEFINITION: Churn rate is the percentage of customers in a group who left during the observation period.
FORMULA: churn_rate = churned customers / total customers x 100.
METRIC:
- Overall: 643 / 2,200 x 100 = 29.23%.
- Customer_Segment: Growth 227 / 755 = 30.07%; Premium 216 / 729 = 29.63%; Value 200 / 716 = 27.93%.
- Region: East 142 / 439 = 32.35%; West 137 / 454 = 30.18%; South 140 / 477 = 29.35%; North 112 / 412 = 27.18%; Central 112 / 418 = 26.79%.
- Age_Group: 18-24 31.44%; 35-44 29.65%; 25-34 28.47%; 45-54 28.29%; 55+ 28.29%.
DECISION RULE: Treat a segment as materially different only if its churn rate separates from the overall 29.23% by a useful margin. The largest region gap is East vs Central = 5.56 percentage points and the segment range is only 2.14 points, so segment alone is a weak targeting rule and behavioural indicators should lead.""",
    """DEFINITION: Churn rate = (churned customers / total customers) x 100. It is the share of a defined customer group that churned in a period.
FORMULA: churn_rate = (N_churned / N_total) x 100; for a segment, both N_churned and N_total are filtered to that segment.
EXAMPLE: Overall = 643 / 2,200 x 100 = 29.23%; Growth = 227 / 755 x 100 = 30.07%.
PSEUDOCODE:
  Input: DataFrame df with column Churned in {Yes, No}
  overall = (df["Churned"] == "Yes").sum() / len(df) * 100
  rate(segment) = (df_segment["Churned"] == "Yes").sum() / len(df_segment) * 100
  Return overall, rate(segment)
DECISION RULE: Always divide by the group's own total (not by 2,200) and label the result as observed historical churn, not a prediction; it does not prove causation.""",
    """DEFINITION: A visualisation should make a business comparison visible at a glance; both charts below are embedded after this answer (Figures 1 and 2) and appear on the Customer Insights page.
DIAGRAM:
  Chart 1 - Churn rate by Customer_Segment (bars, overall 29.23% dashed line)
    Growth 30.07% (227/755) | Premium 29.63% (216/729) | Value 27.93% (200/716)
  Business message: all three segments are within 2.14 points of each other, so segment-only retention campaigns are unlikely to be efficient; target behaviour instead.
DIAGRAM:
  Chart 2 - Churn rate by Payment_Failures_90D (bars, overall 29.23% dashed line)
    0: 21.87% | 1: 22.72% | 2: 31.93% | 3: 30.59% | 4: 39.95%
  Business message: churn is about 18 points higher at 4 failures than at 0, so proactive billing recovery is a plausible retention lever (association, not proof).
DECISION RULE: Prioritise payment-failure recovery (39.95% churn at 4 failures) over segment-only offers, and validate the action with a control group.""",
    # ------------------------------------------------------------------ Activity 5
    """DEFINITION: Feature preparation converts raw fields into clean, numeric, leakage-safe inputs for the model.
PSEUDOCODE:
  Input: raw DataFrame D (2,200 x 15)
  1. Clean target: strip, title-case, keep only Churned in {Yes, No}
  2. Replace blank strings with missing values (NA)
  3. Split D into D_train (80%, 1,760 rows) and D_test (20%, 440 rows),
       stratify by Churned, random seed 42
  4. Fit preprocessing on D_train only:
       numeric     -> median imputation -> StandardScaler
       categorical -> most-frequent imputation -> OneHotEncoder(handle_unknown="ignore")
  5. Transform D_train and D_test with the fitted preprocessing
  6. Drop Customer_ID and Churned from X; keep all 13 predictors
  7. Train the classifier on transformed D_train; evaluate on transformed D_test
DIAGRAM:
  raw Excel -> clean target/blanks -> stratified split -> fit Pipeline on train
            -> transform train/test -> RandomForest -> metrics
DECISION RULE: Never fit an imputer, scaler or encoder on test data; all preprocessing must live inside the pipeline so the held-out test set stays unseen. Scaling is kept for pipeline reuse with logistic regression even though a random forest does not need it.""",
    """DEFINITION: Encoding turns categories into numbers; imputation fills gaps; scaling puts numeric fields on a comparable range; leakage prevention keeps test information out of training.
FORMULA: z = (x - mean_train) / std_train for StandardScaler, with mean_train and std_train learned only from D_train.
METRIC:
- Categorical (Age_Group, Region, Customer_Segment): OneHotEncoder(handle_unknown="ignore") expands 3 columns into dummy indicators; an unseen category gets all-zero dummies instead of crashing the prediction form.
- Missing values: median imputation for numeric fields, most-frequent imputation for categorical fields; the supplied data has 0 missing values, but the pipeline is robust to gaps.
- Scaling: StandardScaler on numeric fields; not required by trees, but keeps the pipeline reusable for logistic regression.
DECISION RULE: Fit every transformer on X_train only and reuse it to transform X_test; exclude target-derived fields; select the threshold only from cross-validated training predictions, never from the test set.""",
    """DEFINITION: An excluded variable is a column that must not be used as a predictor because it is an identifier, the target, or unavailable at prediction time.
METRIC:
- Customer_ID (excluded): arbitrary identifier with 2,200 unique values; using it would let the model memorise rows and fail on new customers.
- Churned (excluded from X): it is the target label, not an input.
- All other 13 columns are kept: 3 categorical + 10 numeric, all measured before the churn outcome.
DECISION RULE: Exclude any field created after churn (for example a retention offer accepted later, a closure date or a post-churn refund) because it leaks the outcome or is unavailable when scoring a live customer.""",
    # ------------------------------------------------------------------ Activity 6
    """DEFINITION: Random Forest is an ensemble of decision trees that averages many bootstrapped trees to reduce variance and capture non-linear patterns.
FORMULA: final probability = (1 / B) x sum over b = 1..B of tree_b(x), with B = 300 trees.
METRIC: RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5, class_weight="balanced_subsample", random_state=42) inside a preprocessing pipeline.
DECISION RULE: Selected for mixed numeric/categorical tabular data of 2,200 rows: it handles non-linearity and interactions, resists outliers, supports class imbalance and provides feature importance. Test results at 40%: accuracy 0.502, precision 0.332, recall 0.690, F1 0.448, ROC-AUC 0.579, CV AUC 0.612 - the best test ROC-AUC and F1 among the compared models.""",
    """METRIC:
- Majority baseline: accuracy 0.707, recall 0.000, F1 0.000, ROC-AUC 0.500 - useless for retention.
- Logistic regression: accuracy 0.441, precision 0.311, recall 0.744, F1 0.438, ROC-AUC 0.558, CV AUC 0.617 - interpretable coefficients, assumes linear log-odds, may miss interactions.
- Random forest (tuned): accuracy 0.502, precision 0.332, recall 0.690, F1 0.448, ROC-AUC 0.579, CV AUC 0.612 - non-linear and mixed-type friendly, less transparent, larger artefact.
DECISION RULE: Use logistic regression when every coefficient must be explained directly; use random forest when non-linear tabular patterns matter. Deep learning is rejected for 2,200 rows because it adds complexity without a justified data-size or accuracy benefit. The random forest is chosen for its best test ROC-AUC/F1 with feature importance for interpretation.""",
    """DEFINITION: A stratified hold-out split trains on one part of the data and evaluates on unseen rows while preserving the churn ratio.
FORMULA: train = 80% of 2,200 = 1,760 rows; test = 20% = 440 rows; churn share = 643 / 2,200 = 29.23% in both parts.
METRIC: The test set has 129 actual churners (129 / 440 = 29.32%), close to the overall 29.23%.
PSEUDOCODE:
  X_train, X_test, y_train, y_test = train_test_split(
      X, y, test_size=0.20, random_state=42, stratify=y)
  fit pipeline on X_train, y_train only
  predict on X_test; select threshold from 5-fold CV on training data only
DECISION RULE: Never train on the test set or tune the threshold on it; use seed 42 so the split is reproducible. Five-fold cross-validation on training data (RF CV AUC 0.612) supplements the single split; a time-based split is not possible because the dataset has no timestamp.""",
    # ------------------------------------------------------------------ Activity 7
    """DEFINITION: At the selected decision threshold, predict "Yes" when P(churn) >= 0.40.
FORMULA:
- accuracy = (TP + TN) / total = (89 + 132) / 440 = 0.502
- precision = TP / (TP + FP) = 89 / (89 + 179) = 0.332
- recall = TP / (TP + FN) = 89 / (89 + 40) = 0.690
- F1 = 2 x precision x recall / (precision + recall) = 0.448
METRIC: ROC-AUC = 0.579; majority-class baseline accuracy = 0.707; 268 customers flagged; 129 actual churners among 440 test rows.
DECISION RULE: Report all four metrics together because accuracy (0.502) is below the all-"No" baseline (0.707). At the 0.50 threshold the model would reach about accuracy 0.661 but catch only about 29.5% of churners, so the 40% threshold is preferred for retention.""",
    """DEFINITION: A confusion matrix counts test predictions against actual outcomes; rows are actual, columns are predicted.
DIAGRAM:
                        Predicted No     Predicted Yes
  Actual No (311)       132 (TN)         179 (FP)
  Actual Yes (129)       40 (FN)           89 (TP)
FORMULA: accuracy = (132 + 89) / 440 = 0.502; precision = 89 / (89 + 179) = 0.332; recall = 89 / (89 + 40) = 0.690; specificity = 132 / 311 = 0.424.
DECISION RULE: FN = 40 missed churners (costly: lost customer, no intervention); FP = 179 unnecessary contacts (cost: retention offer time or discount). Lowering the threshold increases TP and FP while reducing FN; the sidebar slider shows this trade-off live.""",
    """DEFINITION: A false negative (FN) is a churner predicted as retained; a false positive (FP) is a retained customer predicted as churn.
METRIC: At 40%: FN = 40 (31.0% of 129 churners missed), FP = 179; recall 0.690, precision 0.332. At 50%: FN = 91, FP = 58 (recall about 0.295).
DECISION RULE: In retention, FN is usually more costly because the customer leaves and future revenue is lost without any chance to intervene, while an FP costs one contact or offer. This justifies lowering the threshold to 0.40. The exact choice depends on offer cost versus customer lifetime value and team capacity; test it with a controlled campaign rather than assuming a universal rule.""",
    # ------------------------------------------------------------------ Activity 8
    """DEFINITION: The architecture separates the analytics/model layer (model_utils.py) from the application layer (app.py) and offline evidence generation (train_artifacts.py); the rendered diagram is embedded after this answer as Figure 3.
DIAGRAM:
  data/customer_churn.xlsx (2,200 x 15)
      -> load_data -> prepare_data -> stratified 80/20 split
      -> Pipeline(impute, scale, one-hot) -> RandomForest(300 trees)
      -> evaluate_model -> metrics + confusion matrix + threshold table -> artifacts/
      -> app.py (6 Streamlit pages) -> retention user (risk score + review flags)
      -> Dockerfile -> container on port 8501 (health check /_stcore/health)
METRIC: 6 UI pages; 13 features; 15 automated tests; artifacts/ holds model.joblib, metrics.json, CSV tables and PNG charts.""",
    """DEFINITION: Separation of concerns means each layer has one job and communicates through a small, documented boundary.
DIAGRAM:
  Interface (app.py): Streamlit pages, forms, charts, navigation, threshold slider
      (no model training code)
  Business/model logic (model_utils.py): prepare_data, build_pipeline, train_model,
      evaluate_model, predict_customer, review_flags, save/load bundle
  Storage: data/customer_churn.xlsx (input); artifacts/model.joblib and metrics.json
      (persisted model and evidence)
METRIC: pytest imports and tests model_utils without Streamlit (11 model tests + 4 UI tests); train_artifacts.py reuses the same functions, so analytics code exists in one place.
DECISION RULE: The UI may call model_utils, but model_utils must never import Streamlit; any new front end (FastAPI, mobile) must be able to reuse the same analytics functions unchanged.""",
    """DEFINITION: A module boundary is a stable public function or endpoint that hides internal implementation details.
DIAGRAM:
  model_utils public API:
    load_data | prepare_data | build_pipeline | split_data | train_model | evaluate_model
    feature_importance | compare_models | predict_customer | review_flags
    save_model_bundle | load_model_bundle | save_metrics
  Proposed HTTP API:
    POST /predict -> {probability, label, band, threshold}
    GET /health | GET /metrics | GET /model-info
PSEUDOCODE:
  On startup: load artifacts/model.joblib once
  POST /predict(attributes):
     validate the 13 fields; row = DataFrame([attributes])
     probability = model.predict_proba(row)[:, churn_index]
     Return probability, label = "Yes" if probability >= threshold else "No"
DECISION RULE: Keep the service stateless and version the model artefact; add repository and artefact-store boundaries when prediction logs and shared model storage are introduced.""",
    # ------------------------------------------------------------------ Activity 9
    """DEFINITION: The working prototype is a six-page Streamlit app backed by a tested analytics module and reproducible artefacts.
FEATURES:
- Overview Dashboard: 4 KPI cards (2,200 / 643 / 1,557 / 29.23%), churn distribution, segment churn chart.
- Customer Insights: segment selector (Customer_Segment, Region, Age_Group), risk-indicator chart, numeric comparison by churn status.
- Predict Churn Risk: 13-field form -> P(churn), threshold, classification, risk band, rule-based input review flags, top drivers table.
- Model Evaluation: accuracy, precision, recall, F1, ROC-AUC, baseline, confusion matrix, threshold table, feature importance, model comparison.
- Model Card: intended use, limitations, privacy and ethics, requirements traceability.
- Dataset Explorer: data dictionary, missing values by column, cleaned data, CSV download.
METRIC: Sidebar threshold slider 0.20-0.60 (default 0.40); st.cache_resource; Dockerfile with health check; 15 automated tests passing.""",
    """DEFINITION: Traceability links every implemented feature to a requirement ID and test evidence.
DIAGRAM:
  FR-01, FR-02 -> Overview Dashboard KPI cards -> test_app_starts_without_exception
  FR-03        -> Customer Insights segment table/chart -> test_every_page_renders_without_exception
  FR-04        -> Predict Churn Risk form/output -> test_prediction_form_returns_a_probability
  FR-05, FR-07 -> Model Evaluation metrics + threshold slider -> test_metrics_are_in_valid_ranges; test_lower_threshold_increases_recall
  FR-06, FR-09 -> Dataset Explorer + CSV download -> test_every_page_renders_without_exception
  FR-08        -> feature importance table/chart -> test_feature_importance_sums_to_one
  NFR-01..07   -> labels, model_utils separation, seed 42, Dockerfile, no Customer_ID, missing-file message, 15 tests
DECISION RULE: A feature is "done" only when its requirement row in docs/requirements_traceability.md names a screen and at least one test or artefact; currently all FR-01 to FR-09 and NFR-01 to NFR-07 are marked Implemented.""",
    """DEFINITION: The user journey is the path from customer information to a decision-support action.
PSEUDOCODE:
  1. Open app -> Overview shows 2,200 customers, 29.23% churn and the segment chart
  2. Open Customer Insights -> compare segments and risk indicators (payment failures, tickets, satisfaction)
  3. Open Predict Churn Risk -> 13 inputs prefilled with medians/modes; edit customer values
  4. Submit -> see P(churn), classification at threshold (default 40%),
       risk band Low/Medium/High and input review flags
  5. Decide -> a human reviews the flags and chooses follow-up such as billing recovery or a check-in
  6. Check -> Model Evaluation and Model Card explain limits; Dataset Explorer verifies the data
DECISION RULE: Low (< 0.40): normal care; Medium (0.40-0.65): monitor and proactive check-in; High (>= 0.65): human review for billing/support action. The model only supports, never automates, the decision.""",
    # ------------------------------------------------------------------ Activity 10
    """DEFINITION: Containerisation packages the app, dependencies and runtime into one portable image.
DIAGRAM:
  Dockerfile -> python:3.11-slim -> pip install -r requirements.txt
             -> COPY app, model_utils, data, artifacts -> EXPOSE 8501
             -> CMD streamlit run app.py --server.address=0.0.0.0 --server.port=8501
PSEUDOCODE:
  docker build -t customer-retention-app .
  docker run --rm -p 8501:8501 customer-retention-app
  Health check every 30s: GET http://localhost:8501/_stcore/health
DECISION RULE: Deploy the image to any container service (Azure Container Apps, AWS ECS/Fargate, Google Cloud Run) exposing the HTTP port and supplying configuration through environment variables. Build/deploy status: NOT RUN on the development machine because Docker is not installed; Dockerfile and health check are provided and reviewed.""",
    """DEFINITION: A deployment needs four separated concerns: compute (service), learned parameters (artefact), settings (configuration) and data that must survive restarts.
DIAGRAM:
  Application service -> Streamlit container, port 8501, stateless, replicas behind a load balancer
  Model artefact      -> artifacts/model.joblib (pipeline, 13 features, metrics, threshold 0.40)
  Configuration       -> CHURN_DATA_PATH, CHURN_ARTIFACT_DIR, CHURN_THRESHOLD
                         supplied through environment variables or a managed secret store
  Persistent data     -> input dataset (object storage or database) | prediction logs (PostgreSQL)
                         | metric history (storage)
METRIC: Current prototype reads data/customer_churn.xlsx (2,200 rows) locally and writes artifacts/ locally; no production database is included.
DECISION RULE: Bake the model artefact into the image or mount it from shared storage; keep settings out of source code; in production move datasets and logs to managed storage with backup and access control.""",
    """DEFINITION: Scalability is the ability to serve more load; secrets management protects credentials; monitoring detects failures and drift.
DIAGRAM:
  Load balancer -> [stateless app replica 1..n] -> shared model artefact store
                                      -> PostgreSQL prediction/audit log
                                      -> monitoring: logs, latency, errors, risk drift, metrics
PSEUDOCODE:
  IF traffic grows THEN add replicas
  IF model inference dominates THEN extract a FastAPI /predict service and cache repeated requests
  IF recall or precision on newly labelled data drops below the agreed floor THEN alert and retrain
DECISION RULE: Prototype baseline: single process, CHURN_THRESHOLD env var, no secrets, container health check /_stcore/health and local logs. Production rule: secrets only from a managed vault or environment variables, never source code; authentication required before any real customer data; drift, latency, error rate and recall monitored with alerts. Drift detection, authentication and an audit trail remain documented future work.""",
    # ------------------------------------------------------------------ Activity 11
    """DEFINITION: A functional test checks that a stated behaviour works for given inputs and expected outputs.
METRIC:
- TC-01 App starts with dataset: no exception, title shown - Pass (browser + AppTest, 0 console errors).
- TC-02 Dashboard KPIs: 2,200 total / 643 churned / 1,557 retained / 29.23% - Pass.
- TC-03 Segment insights: table and chart render for Customer_Segment, Region, Age_Group - Pass.
- TC-04 Risk-indicator insights: chart renders for all six indicators - Pass.
- TC-05 Prediction form: returns probability and classification - Pass.
- TC-07 Evaluation page: metrics, baseline, threshold table and confusion matrix render - Pass.
- TC-10 Dataset Explorer: rows, columns, data dictionary and missing values render - Pass.
DECISION RULE: A test passes when actual output equals expected and no exception is raised; the automated suite adds 15 passing tests, and TC-12 (Docker) is honestly "Not run" because Docker is not installed.""",
    """DEFINITION: Each test record states the expected result, the actual result and the pass/fail status (full table in docs/test_plan.md).
METRIC:
- TC-05 Prediction: expected a probability in [0,1] and a label; actual probability returned and classification displayed - Pass.
- TC-06 Unseen category: expected no crash; actual probability in [0,1] using handle_unknown="ignore" - Pass.
- TC-07 Metrics: expected values in [0,1] and confusion total 440; actual accuracy 0.502, recall 0.690, confusion total 440 - Pass.
- TC-08 Threshold: expected lower threshold -> higher recall; actual recall 0.690 at 40% vs 0.295 at 50%, flagged 268 vs 96 - Pass.
- TC-11 Download: expected CSV export; actual download button renders and CSV encoding verified in code - Pass.
- TC-12 Docker: expected image build + health 200; actual not executed (Docker not installed) - Not run.
- TC-13 Automated suite: expected all pass; actual 15 passed - Pass.
DECISION RULE: Pass requires the expected condition to hold without exception; "Not run" is reported separately and never counted as a pass.""",
    """DEFINITION: A defect is a gap between expected and actual behaviour; a limitation is a known boundary of the prototype.
METRIC:
- Defect 1: at the original 0.5 threshold, recall was 0.240 (98 of 129 test churners missed). Fixed with a threshold table and 0.40 selected from cross-validated training predictions -> recall 0.690, FN down to 40.
- Defect 2: the app retrained on every session (slow). Fixed with st.cache_resource keyed on dataset modification time.
- Defect 3: accuracy alone was misleading (0.655 below the 0.707 majority baseline). Fixed by displaying baseline, ROC-AUC, recall, precision, F1 and a model comparison.
- Limitation: weak dataset signal (max |r| about 0.14, CV AUC about 0.61), so predictions are decision support only; documented in the Model Card.
- Limitation: Docker build not tested because Docker is not installed; documented in README and test plan.
DECISION RULE: Before release, each defect must have a test or documented mitigation; accuracy below the majority baseline is never presented as success.""",
    # ------------------------------------------------------------------ Activity 12
    """DEFINITION: A finding is evidence-based when it is supported by a measured KPI, model result, visualisation or test, not by opinion.
FINDING 1: Payment failures and support tickets are the strongest churn indicators (payment failures: 21.87% churn at 0 vs 39.95% at 4; support tickets: 23.81% at 0 vs 37.00% at 5).
FINDING 2: Customer segment alone is a weak differentiator (Growth 30.07%, Premium 29.63%, Value 27.93%; range 2.14 points).
FINDING 3: The model is a useful screening tool but not accurate enough to automate decisions (recall 0.690, precision 0.332, accuracy 0.502 vs 0.707 majority baseline, ROC-AUC 0.579).
DECISION RULE: Base retention priorities on findings that have both a measurable lift and a plausible mechanism; validate each action with a control group before scaling.""",
    """METRIC:
- Finding 1: payment-failure and ticket churn tables on Customer Insights (0 failures 96/439 = 21.87%; 4 failures 169/423 = 39.95%; 5 tickets 101/273 = 37.00%); correlations 0.136 and 0.098; Figure 2 in this workbook.
- Finding 2: segment churn table and chart (Growth 227/755 = 30.07%, Premium 216/729 = 29.63%, Value 200/716 = 27.93%); also screenshot 02_customer_insights_segment.png.
- Finding 3: artifacts/metrics.json and confusion_matrix.png (accuracy 0.502, precision 0.332, recall 0.690, F1 0.448, ROC-AUC 0.579, confusion [[132,179],[40,89]]); threshold test (recall 0.690 at 40% vs 0.295 at 50%); pytest 15 passed.
DECISION RULE: A finding is accepted only if its number can be reproduced with python train_artifacts.py and matches the source CSV/JSON or screenshot; all findings describe association, not causation.""",
    """DEFINITION: A retention action is a concrete intervention triggered by a risk signal; a technical enhancement is a planned improvement to the platform.
ACTIONS:
- Billing recovery (>= 3 payment failures; churn about 31-40%): send retry and update-payment prompts, offer alternative payment methods; measure retained rate versus a control group.
- Support escalation (>= 5 support tickets or satisfaction <= 2; churn about 34-38%): assign a senior agent, resolve open issues and follow up; measure closure and retention versus a control group.
- Re-engagement (>= 90 days since last purchase or <= 5 app logins in 30 days): send a relevant check-in; test against a control group.
ENHANCEMENTS:
- Enhancement 1: FastAPI model service with PostgreSQL prediction/audit logs, authentication, drift monitoring and a shared model artefact store.
- Enhancement 2: time-based validation with a clear observation window, SHAP explanations and cost-based threshold optimisation from real offer-cost and lifetime-value data.
DECISION RULE: Run actions as controlled experiments; scale only when the measured retention lift exceeds the offer cost. Current rules are hypotheses from association, not proven levers.""",
]


# ---------------------------------------------------------------------------
# Parsing and Word formatting helpers
# ---------------------------------------------------------------------------

LABEL_PATTERN = re.compile(r"^([A-Z][A-Z0-9 /&()-]{1,30}):\s*(.*)$")
CODE_LABELS = {"PSEUDOCODE", "DIAGRAM"}
LABEL_COLOR = RGBColor(0x1F, 0x3A, 0x5F)
CODE_COLOR = RGBColor(0x22, 0x22, 0x22)


def parse_answer(answer):
    """Turn an answer string into a list of renderable blocks.

    Block kinds: "labeled" (bold label + text), "label" (standalone heading),
    "code" (monospace pseudocode/diagram line), "bullet" and "text".
    """
    lines = [line.rstrip() for line in answer.splitlines() if line.strip()]
    blocks = []
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        match = LABEL_PATTERN.match(stripped)
        if match:
            label = match.group(1).strip()
            rest = match.group(2).strip()
            if label in CODE_LABELS:
                blocks.append(("label", label, ""))
                index += 1
                code_lines = []
                if rest:
                    code_lines.append(rest)
                while index < len(lines):
                    next_line = lines[index]
                    next_stripped = next_line.strip()
                    if LABEL_PATTERN.match(next_stripped) or next_stripped.startswith("- "):
                        break
                    code_lines.append(next_line.rstrip())
                    index += 1
                for code_line in code_lines:
                    blocks.append(("code", "", code_line))
                continue
            index += 1
            if not rest and index < len(lines):
                next_stripped = lines[index].strip()
                if not LABEL_PATTERN.match(next_stripped) and not next_stripped.startswith("- "):
                    rest = next_stripped
                    index += 1
            blocks.append(("labeled", label, rest))
            continue
        if stripped.startswith("- "):
            blocks.append(("bullet", "", stripped[2:].strip()))
            index += 1
            continue
        blocks.append(("text", "", stripped))
        index += 1
    return blocks


def add_run(paragraph, text, *, bold=False, italic=False, size=10, name="Calibri", color=None):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = name
    if color is not None:
        run.font.color.rgb = color
    return run


def shade_paragraph(paragraph, fill):
    """Apply background shading to a paragraph (used for code blocks)."""
    p_pr = paragraph._p.get_or_add_pPr()
    for existing in p_pr.findall(qn("w:shd")):
        p_pr.remove(existing)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    p_pr.insert_element_before(
        shd,
        "w:tabs",
        "w:suppressAutoHyphens",
        "w:spacing",
        "w:ind",
        "w:jc",
        "w:rPr",
        "w:sectPr",
        "w:pPrChange",
    )


def style_base(paragraph, *, space_before=0, space_after=3):
    paragraph_format = paragraph.paragraph_format
    paragraph_format.space_before = Pt(space_before)
    paragraph_format.space_after = Pt(space_after)


def render_block(paragraph, block):
    kind, label, text = block
    paragraph.clear()

    if kind == "labeled":
        style_base(paragraph, space_before=2, space_after=3)
        add_run(paragraph, f"{label}:", bold=True, color=LABEL_COLOR)
        add_run(paragraph, f" {text}")
    elif kind == "label":
        style_base(paragraph, space_before=4, space_after=2)
        add_run(paragraph, f"{label}:", bold=True, color=LABEL_COLOR)
    elif kind == "code":
        style_base(paragraph, space_before=0, space_after=1)
        paragraph_format = paragraph.paragraph_format
        paragraph_format.left_indent = Pt(10)
        paragraph_format.right_indent = Pt(4)
        paragraph_format.keep_together = True
        add_run(paragraph, text if text else " ", size=9, name="Consolas", color=CODE_COLOR)
        shade_paragraph(paragraph, "F2F5F8")
    elif kind == "bullet":
        style_base(paragraph, space_before=0, space_after=2)
        paragraph_format = paragraph.paragraph_format
        paragraph_format.left_indent = Pt(16)
        paragraph_format.first_line_indent = Pt(-10)
        add_run(paragraph, "\u2022  ")
        add_run(paragraph, text)
    else:
        style_base(paragraph, space_before=0, space_after=3)
        add_run(paragraph, text)


def next_paragraph(paragraph):
    next_element = paragraph._p.getnext()
    if next_element is None:
        return None
    return Paragraph(next_element, paragraph._parent)


def insert_paragraph_after(paragraph):
    new_element = OxmlElement("w:p")
    paragraph._p.addnext(new_element)
    return Paragraph(new_element, paragraph._parent)


def insert_picture_after(paragraph, image_path, width_inches):
    picture_paragraph = insert_paragraph_after(paragraph)
    picture_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    picture_paragraph.paragraph_format.space_before = Pt(6)
    picture_paragraph.paragraph_format.space_after = Pt(2)
    picture_paragraph.paragraph_format.keep_with_next = True
    picture_paragraph.add_run().add_picture(str(image_path), width=Inches(width_inches))
    return picture_paragraph


def insert_caption_after(paragraph, text):
    caption = insert_paragraph_after(paragraph)
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_after = Pt(8)
    run = caption.add_run(text)
    run.italic = True
    run.font.size = Pt(9)
    run.font.name = "Calibri"
    run.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    return caption


def body_width_inches(document):
    section = document.sections[0]
    width = section.page_width - section.left_margin - section.right_margin
    return width / 914400


def fill_answer(marker, answer):
    blocks = parse_answer(answer)
    placeholders = []
    cursor = marker
    while True:
        cursor = next_paragraph(cursor)
        if cursor is None:
            break
        text = cursor.text.strip()
        if text and set(text) == {"_"}:
            placeholders.append(cursor)
        else:
            break

    if not placeholders:
        raise RuntimeError(f"No answer space found after: {marker.text[:60]}")
    if not blocks:
        raise RuntimeError(f"Empty answer after: {marker.text[:60]}")

    last = None
    for index, block in enumerate(blocks):
        if index < len(placeholders):
            paragraph = placeholders[index]
        else:
            paragraph = insert_paragraph_after(last)
        render_block(paragraph, block)
        last = paragraph

    # Remove unused placeholder paragraphs so the workbook has no blank lines.
    for placeholder in placeholders[len(blocks):]:
        placeholder._element.getparent().remove(placeholder._element)

    return last


def find_table(document, first_cell):
    for table in document.tables:
        if table.rows and table.rows[0].cells[0].text.strip() == first_cell:
            return table
    raise RuntimeError(f"Table starting with '{first_cell}' not found")


def main():
    document = Document(SOURCE)

    markers = [
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.strip().startswith("Student Research / Analysis Space")
    ]
    if len(markers) != len(ANSWERS):
        raise RuntimeError(
            f"Expected {len(ANSWERS)} answer spaces, found {len(markers)}."
        )

    label_hints = ("DEFINITION:", "FORMULA:", "PSEUDOCODE:", "DIAGRAM:", "METRIC:", "DECISION RULE:")
    for index, answer in enumerate(ANSWERS):
        if not any(hint in answer for hint in label_hints):
            raise RuntimeError(f"Answer {index} has no labelled structured element.")

    cursors = [fill_answer(marker, answer) for marker, answer in zip(markers, ANSWERS)]

    max_width = max(4.0, min(6.2, body_width_inches(document) - 0.2))
    for answer_index, figures in WORKBOOK_FIGURES.items():
        anchor = cursors[answer_index]
        for image_path, caption in figures:
            if not image_path.exists():
                raise FileNotFoundError(
                    f"Workbook figure missing: {image_path}. Run: python train_artifacts.py"
                )
            picture_paragraph = insert_picture_after(anchor, image_path, max_width)
            anchor = insert_caption_after(picture_paragraph, caption)

    student = find_table(document, "Student Detail")
    student.cell(0, 1).text = "Completed"
    student.cell(1, 1).text = "[Enter your full name]"
    student.cell(2, 1).text = "[Enter enrolment number]"
    student.cell(3, 1).text = "BCA / Semester 6"
    student.cell(4, 1).text = "21 November 2026"

    evidence = find_table(document, "Evidence")
    evidence_rows = [
        "C:\\Work\\AI_Customer_Retention_Project - app.py, model_utils.py, train_artifacts.py, tests/",
        "Streamlit prototype with 6 pages; run: streamlit run app.py; screenshots in docs/screenshots/",
        "docs/architecture.md and artifacts/architecture.png (embedded as Figure 3 after Activity 8 Q1)",
        "artifacts/metrics.json, confusion_matrix.png, feature_importance.png, model_comparison.csv; Figures 1-2 embedded after Activity 4 Q3",
        "docs/requirements_traceability.md, docs/test_plan.md, artifacts/test_results.txt",
        "docs/screenshots/ (app pages); Dockerfile and README Docker section (Docker not installed on the development machine)",
    ]
    for row_index, value in enumerate(evidence_rows, start=1):
        evidence.cell(row_index, 1).text = value

    findings = find_table(document, "No.")
    finding_rows = [
        (
            "Payment failures and support tickets are the strongest churn indicators.",
            "4 payment failures -> 39.95% churn vs 0 -> 21.87%; 5 tickets -> 37.00% vs 0 -> 23.81%; correlations 0.136 and 0.098.",
            "Introduce proactive billing recovery and support escalation for customers with 3+ failures or 5+ tickets.",
            "Lower churn in the high-risk group; measure with a control group.",
        ),
        (
            "Customer segment alone is a weak differentiator.",
            "Growth 30.07%, Premium 29.63%, Value 27.93% (range 2.14 percentage points).",
            "Target behaviour and risk indicators rather than segment-only campaigns.",
            "Better retention ROI and less wasted contact.",
        ),
        (
            "The model is a useful screening tool but not accurate enough to automate decisions.",
            "At 40%: recall 0.690, precision 0.332, F1 0.448, ROC-AUC 0.579, accuracy 0.502 vs 0.707 baseline; confusion [[132,179],[40,89]].",
            "Keep human review, expose the threshold trade-off, and collect better features and time-based data.",
            "Catch about 69% of churners while accepting false positives; improve with better data.",
        ),
    ]
    for row_index, values in enumerate(finding_rows, start=1):
        for column_index, value in enumerate(values, start=1):
            findings.cell(row_index, column_index).text = value

    document.save(OUTPUT)
    print(f"Workbook written to: {OUTPUT}")
    print(f"Answers filled: {len(ANSWERS)}")
    print(f"Embedded figures: {len(document.inline_shapes)}")


if __name__ == "__main__":
    main()
