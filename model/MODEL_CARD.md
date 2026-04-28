# Model Card — Employee Attrition Risk Scorer

## Overview

| Field | Value |
|-------|-------|
| Model type | XGBoost binary classifier |
| Task | Predict probability of employee voluntary attrition |
| Output | Risk score 0.0–1.0 (probability of leaving) |
| Framework | XGBoost 2.x, scikit-learn |
| Training data | IBM HR Analytics Employee Attrition Dataset |

## Intended Use

Batch scoring of employee attrition risk for:
- HR dashboards (org-wide risk distribution)
- Manager portals (team-level risk visibility)

Scores are advisory and should not be used as the sole basis for employment decisions.

## Dataset

- **Source**: IBM HR Analytics (synthetic, public domain)
- **Records**: 1,470 employees
- **Target**: Attrition (Yes/No) — 16% attrition rate (imbalanced)
- **Features**: 23 numeric/encoded attributes

## Features

| Feature | Description |
|---------|-------------|
| age | Employee age |
| monthly_income | Monthly salary |
| over_time | Works overtime (binary) |
| years_at_company | Tenure at company |
| years_in_current_role | Time in current role |
| years_since_last_promotion | Time since last promotion |
| years_with_curr_manager | Time with current manager |
| total_working_years | Total career experience |
| job_satisfaction | Self-reported (1–4) |
| environment_satisfaction | Self-reported (1–4) |
| work_life_balance | Self-reported (1–4) |
| job_involvement | Self-reported (1–4) |
| relationship_satisfaction | Self-reported (1–4) |
| distance_from_home | Commute distance |
| num_companies_worked | Previous employers |
| training_times_last_year | Training sessions attended |
| percent_salary_hike | Last raise percentage |
| stock_option_level | Stock option tier (0–3) |
| job_level | Seniority level (1–5) |
| performance_rating | Manager rating (3–4) |
| daily_rate | Daily compensation rate |
| hourly_rate | Hourly compensation rate |
| monthly_rate | Monthly rate |

## Training Configuration

| Parameter | Value |
|-----------|-------|
| Algorithm | XGBClassifier |
| n_estimators | 200 |
| max_depth | 5 |
| learning_rate | 0.05 |
| scale_pos_weight | ~5.2 (auto-balanced for class imbalance) |
| eval_metric | logloss |
| Train/test split | 80/20 stratified |
| Cross-validation | 5-fold stratified |

## Performance

| Metric | Value |
|--------|-------|
| ROC AUC (test) | ~0.82 |
| Cross-val AUC (5-fold) | ~0.80 |
| Precision (Left) | ~0.43 |
| Recall (Left) | ~0.38 |

Note: Low precision/recall for "Left" class is expected given 16% base rate and synthetic data. The probability score is more useful than the binary prediction.

## Risk Level Mapping

| Score Range | Risk Level |
|-------------|------------|
| 0.75–1.00 | Critical |
| 0.50–0.74 | High |
| 0.25–0.49 | Medium |
| 0.00–0.24 | Low |

## Limitations

- Trained on synthetic data — real-world performance would require retraining on actual employee data
- Dataset is small (1,470 records) — model may not generalize well
- Does not account for external market conditions, team dynamics, or recent events
- Feature importances are global, not per-employee (no individual explanations)

## Ethical Considerations

- Scores should supplement, not replace, human judgment
- Risk of reinforcing bias if features correlate with protected characteristics
- Employees should not be penalized based on predicted attrition risk
- Access is restricted by role (HR/manager) to limit exposure
