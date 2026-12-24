# Model card · Predicting first recorded exits

**Decision.** Retain the historical rate as a benchmark. Neither fitted model reliably predicts individual outcomes. The data are synthetic, generated through random event sampling, and do not support personnel decisions.

## Prediction setup

At each quarter end, start with the numeric activity population of 3,000 IDs defined by the generator. Exclude IDs that already have a recorded exit. Label an eligible observation 1 when its first recorded exit of any type falls in the next calendar quarter. This is an event-log exercise. Employment eligibility, voluntary departures alone and roster status are different concepts.

The [pipeline](../run_pipeline.py) builds 15 predictors. For leave starts, training registrations, promotions, performance reviews and salary changes it counts events in the prior 30, 90 and 180 days. Windows exclude the lower boundary and include the cutoff. ID is an index only. No demographic, pay amount, future outcome or employee master field is a predictor.

## Evaluation

Training snapshots begin June 30, 2024. The first test uses the two completed outcome quarters from 2024 to predict Q1 2025. The training set expands quarterly, always using labels observable by the new cutoff. Individuals may recur in training and testing while eligible. Scores therefore describe time-based performance on this panel, not generalization to a new employer.

| Method | Mean ROC-AUC | Mean Brier error | Mean average precision |
|---|---:|---:|---:|
| Historical training prevalence | 0.5000 | 0.029444 | 0.0304 |
| Standardized logistic regression | 0.4964 | 0.029491 | 0.0334 |
| Histogram gradient boosting | 0.5125 | 0.029516 | 0.0326 |

Each quarter has equal weight. AUC tests ranking, with 0.50 indicating chance. Average precision summarizes the precision–recall curve. Brier error averages squared probability errors and is better when lower. Positive Brier skill means improvement over historical prevalence. [Quarterly skill](../reports/sql/08.csv) · [Full results](../data/mart/validation.csv)

Both fitted models beat the baseline on Brier error only in Q3. In Q4, 84 of 2,430 eligible IDs exited. The models expected approximately 72. Four quarters give limited evidence, and repeated IDs and generator seeds can induce artificial correlations. A small AUC difference does not establish useful signal.

## Before considering real use

Require a validated employment history with hire, exit and rehire episodes, stable keys and timestamped features. Establish a business purpose and review privacy and fairness with responsible stakeholders. Evaluate on future periods, compare calibrated aggregate forecasts and check stability across sites. Do not use this demonstration to rank people, determine pay or make employment decisions.
