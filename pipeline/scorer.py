"""
Lambda handler for batch scoring.
Invoked by Step Functions or EventBridge schedule.
Loads the XGBoost model from S3, reads employee records from DynamoDB,
scores each employee, and writes results back to DynamoDB.
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import boto3
import joblib
import structlog

from pipeline.features import FEATURE_COLUMNS, build_feature_vector, risk_level

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)
log = structlog.get_logger()


def _load_model(bucket: str, key: str) -> Any:
    s3 = boto3.client("s3")
    with tempfile.NamedTemporaryFile(suffix=".joblib") as tmp:
        s3.download_file(bucket, key, tmp.name)
        return joblib.load(tmp.name)


def _scan_employees(table_name: str) -> list[dict]:
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(table_name)
    items = []
    kwargs: dict[str, Any] = {
        "FilterExpression": "begins_with(pk, :prefix)",
        "ExpressionAttributeValues": {":prefix": "EMP#"},
    }
    while True:
        resp = table.scan(**kwargs)
        for item in resp.get("Items", []):
            if item.get("sk") == "PROFILE":
                items.append(item)
        if "LastEvaluatedKey" not in resp:
            break
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    return items


def _top_factors(model: Any, features: dict, n: int = 3) -> list[str]:
    if not hasattr(model, "feature_importances_"):
        return []
    importances = model.feature_importances_
    indexed = sorted(enumerate(importances), key=lambda x: x[1], reverse=True)
    columns = FEATURE_COLUMNS
    return [columns[i] for i, _ in indexed[:n] if i < len(columns)]


def _write_score(table_name: str, employee: dict, score: float, model_version: str) -> None:
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(table_name)
    employee_id = employee["employee_id"]
    manager_id = employee.get("manager_id", "UNKNOWN")
    department = employee.get("department", "UNKNOWN")
    now = datetime.now(timezone.utc).isoformat()

    item = {
        "pk": f"EMP#{employee_id}",
        "sk": "SCORE#latest",
        "gsi1pk": f"MGR#{manager_id}",
        "gsi1sk": f"SCORE#{employee_id}",
        "gsi2pk": "SCORES",
        "gsi2sk": f"SCORE#{now}#{employee_id}",
        "gsi3pk": f"DEPT#{department}",
        "gsi3sk": f"SCORE#{employee_id}",
        "employee_id": employee_id,
        "employee_name": employee.get("employee_name", ""),
        "department": department,
        "job_role": employee.get("job_role", ""),
        "manager_id": manager_id,
        "score": Decimal(str(round(score, 4))),
        "risk_level": risk_level(score),
        "top_factors": _top_factors(None, {}, 3),
        "scored_at": now,
        "model_version": model_version,
    }
    table.put_item(Item=item)


def handler(event: dict, context: Any) -> dict:
    table_name = os.environ.get("DYNAMODB_TABLE", "attrition-scores")
    model_bucket = os.environ.get("MODEL_BUCKET", "attrition-model-artifacts")
    model_key = os.environ.get("MODEL_KEY", "model/xgboost_attrition.joblib")
    model_version = os.environ.get("MODEL_VERSION", "0.1.0")

    log.info("scoring_started", table=table_name, model_key=model_key)

    model = _load_model(model_bucket, model_key)
    employees = _scan_employees(table_name)
    log.info("employees_loaded", count=len(employees))

    scored = 0
    errors = 0
    for emp in employees:
        try:
            features_df = build_feature_vector(emp)
            proba = model.predict_proba(features_df)[0][1]
            _write_score(table_name, emp, float(proba), model_version)
            scored += 1
        except Exception:
            log.exception("scoring_failed", employee_id=emp.get("employee_id"))
            errors += 1

    log.info("scoring_completed", scored=scored, errors=errors)
    return {"scored": scored, "errors": errors}
