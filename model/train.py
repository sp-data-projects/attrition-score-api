"""
Train an XGBoost classifier on the IBM HR Analytics Employee Attrition dataset.
Outputs a joblib artifact to model/xgboost_attrition.joblib.

Usage:
    python -m model.train
    python -m model.train --upload-s3 attrition-model-artifacts
"""

import argparse
import json
from pathlib import Path

import boto3
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

from pipeline.features import FEATURE_COLUMNS

MODEL_DIR = Path(__file__).parent
ARTIFACT_PATH = MODEL_DIR / "xgboost_attrition.joblib"
METRICS_PATH = MODEL_DIR / "metrics.json"
IMPORTANCES_PATH = MODEL_DIR / "feature_importances.csv"

CATEGORICAL_COLS = [
    "BusinessTravel",
    "Department",
    "EducationField",
    "Gender",
    "JobRole",
    "MaritalStatus",
    "OverTime",
]

COLUMN_RENAME = {
    "Age": "age",
    "DailyRate": "daily_rate",
    "DistanceFromHome": "distance_from_home",
    "EnvironmentSatisfaction": "environment_satisfaction",
    "HourlyRate": "hourly_rate",
    "JobInvolvement": "job_involvement",
    "JobLevel": "job_level",
    "JobSatisfaction": "job_satisfaction",
    "MonthlyIncome": "monthly_income",
    "MonthlyRate": "monthly_rate",
    "NumCompaniesWorked": "num_companies_worked",
    "OverTime": "over_time",
    "PercentSalaryHike": "percent_salary_hike",
    "PerformanceRating": "performance_rating",
    "RelationshipSatisfaction": "relationship_satisfaction",
    "StockOptionLevel": "stock_option_level",
    "TotalWorkingYears": "total_working_years",
    "TrainingTimesLastYear": "training_times_last_year",
    "WorkLifeBalance": "work_life_balance",
    "YearsAtCompany": "years_at_company",
    "YearsInCurrentRole": "years_in_current_role",
    "YearsSinceLastPromotion": "years_since_last_promotion",
    "YearsWithCurrManager": "years_with_curr_manager",
}


def load_dataset() -> pd.DataFrame:
    try:
        import kagglehub

        path = kagglehub.dataset_download("pavansubhasht/ibm-hr-analytics-attrition-dataset")
        csv_path = Path(path) / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
        return pd.read_csv(csv_path)
    except Exception:
        url = (
            "https://raw.githubusercontent.com/IBM/employee-attrition-aif360"
            "/master/data/emp_attrition.csv"
        )
        return pd.read_csv(url)


def prepare_data(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    target = (df["Attrition"] == "Yes").astype(int)
    le = LabelEncoder()
    for col in CATEGORICAL_COLS:
        if col in df.columns:
            df[col] = le.fit_transform(df[col])
    df = df.rename(columns=COLUMN_RENAME)
    features = df[FEATURE_COLUMNS].copy()
    return features, target


def train(upload_bucket: str | None = None) -> None:
    print("Loading dataset...")
    raw = load_dataset()
    print(f"Dataset shape: {raw.shape}")

    X, y = prepare_data(raw)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    attrition_ratio = (y_train == 0).sum() / (y_train == 1).sum()
    model = XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        scale_pos_weight=attrition_ratio,
        eval_metric="logloss",
        random_state=42,
    )

    print("Training model...")
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_proba)

    print(f"\nROC AUC: {auc:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["Stayed", "Left"]))

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
    print(f"Cross-val AUC: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

    metrics = {
        "roc_auc": round(auc, 4),
        "cv_auc_mean": round(float(cv_scores.mean()), 4),
        "cv_auc_std": round(float(cv_scores.std()), 4),
        "n_train": len(X_train),
        "n_test": len(X_test),
        "features": FEATURE_COLUMNS,
    }

    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ARTIFACT_PATH)
    print(f"\nModel saved to {ARTIFACT_PATH}")

    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    print(f"Metrics saved to {METRICS_PATH}")

    importances_df = pd.DataFrame(
        {"feature": FEATURE_COLUMNS, "importance": model.feature_importances_}
    ).sort_values("importance", ascending=False)
    importances_df.to_csv(IMPORTANCES_PATH, index=False)
    print(f"Feature importances saved to {IMPORTANCES_PATH}")

    if upload_bucket:
        s3 = boto3.client("s3")
        s3.upload_file(str(ARTIFACT_PATH), upload_bucket, "model/xgboost_attrition.joblib")
        s3.upload_file(str(METRICS_PATH), upload_bucket, "model/metrics.json")
        print(f"Artifacts uploaded to s3://{upload_bucket}/model/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--upload-s3", type=str, default=None, help="S3 bucket for model upload")
    args = parser.parse_args()
    train(upload_bucket=args.upload_s3)
