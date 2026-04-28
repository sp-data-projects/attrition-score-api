import pandas as pd

FEATURE_COLUMNS = [
    "age",
    "daily_rate",
    "distance_from_home",
    "environment_satisfaction",
    "hourly_rate",
    "job_involvement",
    "job_level",
    "job_satisfaction",
    "monthly_income",
    "monthly_rate",
    "num_companies_worked",
    "over_time",
    "percent_salary_hike",
    "performance_rating",
    "relationship_satisfaction",
    "stock_option_level",
    "total_working_years",
    "training_times_last_year",
    "work_life_balance",
    "years_at_company",
    "years_in_current_role",
    "years_since_last_promotion",
    "years_with_curr_manager",
]


def build_feature_vector(employee: dict) -> pd.DataFrame:
    row = {}
    for col in FEATURE_COLUMNS:
        val = employee.get(col)
        if col == "over_time":
            row[col] = 1 if val in (True, "Yes", 1) else 0
        else:
            row[col] = float(val) if val is not None else 0.0
    return pd.DataFrame([row])


def risk_level(score: float) -> str:
    if score >= 0.75:
        return "critical"
    if score >= 0.50:
        return "high"
    if score >= 0.25:
        return "medium"
    return "low"
