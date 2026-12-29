# Notes on the Supplied Competitor Files

The project brief refers to a "Competitor Alpha Data Set" and a "Competitor Beta
Dataset". After opening both files, their actual contents are:

| File | Actual content | How it is used in this project |
|---|---|---|
| `Competitor Alpha Data Set for Student.xlsx` | A single sheet named **Data Dictionary** with 15 field definitions | Used to verify field meanings. The same dictionary is shown on the Dataset Explorer page (`DATA_DICTIONARY` in `model_utils.py`). |
| `Competitor Beta Dataset for Students.xlsx` | Three blank templates: **Requirements** (5 rows), **Test Cases** (10 rows) and **Model Evaluation** (4 metrics) | Used as the structure for `docs/requirements_traceability.md` and `docs/test_plan.md`. |
| `Client Data Set for Student Project Workbook.xlsx` | 2,200 rows × 15 columns of anonymised customer data | The modelling dataset. It is identical to `data/customer_churn.xlsx`. |

## Important academic note

Neither competitor file contains actual competitor customers, prices, market
share or benchmark metrics. They contain a data dictionary and blank templates.
Therefore this project does **not** invent competitor comparisons or benchmark
numbers. Any statement about competitors would be unsupported by the supplied
data and would violate the guideline to avoid unsupported claims.

If the workbook question asks for competitor analysis, the defensible answer is:

- the supplied competitor files are reference artefacts (dictionary and
  templates), not comparative market data;
- the analysis therefore focuses on the client dataset;
- a real competitor benchmark would require a separate, documented data source.
