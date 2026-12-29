# Architecture and Data Flow

## Component view

```mermaid
flowchart TD
    A["Client dataset<br/>Excel, 2,200 x 15"] --> B["Data preparation<br/>clean target, blanks to NA"]
    B --> C["Feature pipeline<br/>median/mode impute, scale, one-hot"]
    C --> D["Random forest<br/>300 trees, balanced"]
    D --> E["Evaluation<br/>threshold, metrics, confusion matrix"]
    E --> F["Evidence artifacts<br/>model.joblib, metrics.json, plots"]
    D --> G["Streamlit UI<br/>6 pages"]
    G --> H["Prediction output<br/>risk score + suggested action"]
    G --> I["Docker container<br/>port 8501"]
    U["Retention user<br/>analyst / manager"] --> G
```

A rendered version is generated at `artifacts/architecture.png` by
`python train_artifacts.py`.

## Responsibilities

| Layer | File / component | Responsibility |
|---|---|---|
| Data source | `data/customer_churn.xlsx` | Anonymised client customer records with the `Churned` target |
| Data preparation | `model_utils.prepare_data` | Normalise the target, drop invalid target rows, convert blank strings to missing values |
| Feature pipeline | `model_utils.build_pipeline` | Median imputation and scaling for numeric fields; most-frequent imputation and one-hot encoding for categorical fields |
| Model | `model_utils.train_model` | Stratified 80/20 split and random forest training |
| Evaluation | `model_utils.evaluate_model` | Accuracy, precision, recall, F1, ROC-AUC, baseline, confusion matrix and threshold table |
| Prediction | `model_utils.predict_customer` | Probability, threshold decision and risk band |
| Interface | `app.py` | Six Streamlit pages: overview, insights, prediction, evaluation, model card, dataset explorer |
| Evidence | `train_artifacts.py`, `artifacts/` | Reproducible model, metrics, charts and architecture diagram |
| Packaging | `Dockerfile`, `requirements.txt` | Cloud-ready container image |

## Request and data flow

1. The user opens the Streamlit application.
2. `app.py` loads `data/customer_churn.xlsx` through `model_utils.load_data`.
3. `prepare_data` cleans the target and records data-quality counts.
4. `train_model` performs a stratified 80/20 split and fits the preprocessing plus
   random forest pipeline. The fitted pipeline is cached per dataset version.
5. `evaluate_model` scores the held-out test set at the selected threshold and
   produces the confusion matrix and threshold trade-off table.
6. The user navigates to a page:
   - Dashboard and insights pages read the cleaned dataset.
   - Prediction page builds a one-row DataFrame and calls the fitted pipeline.
   - Evaluation page displays metrics, feature importance and model comparison.
   - Model card page documents intended use, limitations and traceability.
   - Dataset explorer page shows the cleaned data, data dictionary and CSV download.
7. `train_artifacts.py` reproduces the model and writes evidence files for the
   workbook.

## Deployment view

- **Container:** `python:3.11-slim`, dependencies from `requirements.txt`, app on
  port 8501, health check on `/_stcore/health`.
- **Configuration:** `CHURN_DATA_PATH`, `CHURN_ARTIFACT_DIR` and
  `CHURN_THRESHOLD` environment variables. Defaults work locally without
  configuration.
- **Persistent data:** the dataset is baked into the image for the academic demo;
  in production it would be mounted from object storage or a database.
- **Model artifact:** `artifacts/model.joblib` can be mounted or copied into the
  image so the app does not need to retrain on every start.
- **Scalability:** the current design is a single Streamlit process with an
  in-process model. For higher load, extract `model_utils` behind a FastAPI
  service, put the model in a shared artefact store and run multiple replicas
  behind a load balancer.
- **Secrets:** none are required by the prototype. Production secrets should come
  from environment variables or a managed secret store, never from source code.
- **Monitoring:** container health check, application logs and periodic
  re-evaluation of precision/recall on labelled data. Production use would also
  need drift detection and an audit trail of predictions.

## Why the analytics layer is separate

`app.py` contains presentation logic only. `model_utils.py` contains data
preparation, training, evaluation and prediction. This separation:

- allows `pytest` to test the model without a browser;
- lets `train_artifacts.py` reuse the same code;
- makes it easier to replace Streamlit with an API later;
- supports the maintainability requirement (NFR-02).
