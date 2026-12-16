# Forecast experiment · 2026-12-14
Synthetic seed 42, January 1 through June 29, 2026. Python 3.12, scikit-learn 1.10.0. Reproduce with OMP_NUM_THREADS=1 .venv/bin/python -c 'from analytics_core import sample,forecast; print(forecast(sample()))'. Last 30 days produced $112,768 across 1,387 orders and 919 buyers.

Select lowest MAE over June 2–15. Evaluate June 16–29 with expanding one-step predictions. Only past sales are available at each step. The prior implementation had already inspected these dates, so this is a development comparison. Seek a fresh external test set.

|Method|Validation WAPE|Evaluation MAE USD|RMSE USD|Evaluation WAPE|
|---|---:|---:|---:|---:|
|Previous day|26.46%|974.93|1235.07|26.15%|
|Weekly|26.08%|817.29|1330.92|21.92%|
|Three-week median|18.93%|617.57|935.67|16.57%|
|Huber trend and weekly cycle|20.96%|682.17|1024.95|18.30%|

The median resists single unusual weekdays. It projected $3,556. WAPE fell 5.35 percentage points. WAPE is total absolute error divided by total actual sales, undefined when actual sales sum to zero. It is not classification accuracy.

Churn uses 60 days of recency, frequency and spend to predict no purchase in the next 60. Training cutoff March 1, validation cutoff April 30. Positive share 19.02%. Logistic AP 0.2054, ROC AUC 0.5123, Brier 0.1588, precision@50 0.20. Forest AP 0.1875, ROC AUC 0.4813, Brier 0.1626, precision@50 0.16. Both F1 scores were zero. Require AP above prevalence, ROC AUC at least 0.60 and positive F1. Both withheld. Random buyer sampling gives little persistent behavioral signal. Seek real consented longitudinal labels before further tuning.

Rolling median absolute deviation flagged June 5 and missed June 20. One of two injected events detected. Too small a sample for a reliability claim.

## 2026-12-16 · Analytics and Power BI

analytics_core.forecast saves the 14 predictions after validation. Compare sum of absolute errors divided by sum of actuals with the stored score. The synthetic demo retained 16.57% WAPE. This feature exposes errors and leaves model selection unchanged. Future sales performance is unknown.

## 2026-12-16 · Retention and on-device analyst

Compare churn(sample(repeat_buyers=False)) with churn(sample()). The original random identities still fail. The new simulation uses an independent seeded buyer draw with 55% of orders going to 220 regular shoppers and the remainder to 3,000 occasional shoppers. Last 30 days now include 765 buyers. Sales and the forecast WAPE are unchanged. Select the simpler model within one standard error of the best training AP. Logistic evaluation on 1,054 buyers produced AP 0.6418, ROC AUC 0.6922 and precision@50 0.66 vs prevalence 0.5294. The synthetic CSV gave precision@50 0.52 vs 0.3776. These are development checks on synthetic cohorts. Validate on fresh consented orders before operational use.
