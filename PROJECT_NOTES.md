# Workbook evidence notes (fill with your own observations)

Use these as a planning checklist, not as a substitute for documenting work you actually performed.

## Suggested functional requirements

- FR-01: The system shall display total, churned and retained customer counts.
- FR-02: The system shall calculate and display observed churn rate.
- FR-03: The system shall compare churn rate across available customer segments.
- FR-04: The system shall accept customer attributes and display a churn-risk estimate.
- FR-05: The system shall display model evaluation metrics and a confusion matrix.
- FR-06: The system shall display the dataset and missing-value counts.

## Suggested non-functional requirements

- NFR-01 Usability: dashboard labels and outputs should be understandable.
- NFR-02 Maintainability: data preparation and model functions are separated into `model_utils.py`.
- NFR-03 Reproducibility: fixed random seed and stratified split are used.
- NFR-04 Portability: dependencies are listed and a Dockerfile is provided.

## Testing ideas

Run these tests and record the actual result in your workbook:
1. Dashboard opens and shows KPI counts.
2. Segment selector produces a segment table/chart.
3. Prediction form returns a probability and classification.
4. Model Evaluation shows all four metrics and a confusion matrix.
5. Dataset Explorer shows rows and missing values.
6. CSV download produces a readable CSV file.
7. Unknown categorical input is handled by the model pipeline.

## Findings

Do not write model accuracy or feature effects here until you have run the application and reviewed the output. Add evidence such as screenshots, metrics, or observed segment rates.
