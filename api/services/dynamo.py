from datetime import datetime
from typing import Any

import boto3
import structlog
from boto3.dynamodb.conditions import Key

from api.config import settings
from api.schemas import PaginatedScores, ScoreResponse

log = structlog.get_logger()

_table = None


def _get_table():
    global _table
    if _table is None:
        dynamodb = boto3.resource("dynamodb", region_name=settings.aws_region)
        _table = dynamodb.Table(settings.dynamodb_table)
    return _table


def _item_to_response(item: dict[str, Any]) -> ScoreResponse:
    return ScoreResponse(
        employee_id=item["employee_id"],
        employee_name=item.get("employee_name", ""),
        department=item.get("department", ""),
        job_role=item.get("job_role", ""),
        manager_id=item.get("manager_id", ""),
        score=float(item["score"]),
        risk_level=item["risk_level"],
        top_factors=item.get("top_factors", []),
        scored_at=datetime.fromisoformat(item["scored_at"]),
        model_version=item.get("model_version", "unknown"),
    )


def get_score(employee_id: str) -> ScoreResponse | None:
    table = _get_table()
    resp = table.get_item(Key={"pk": f"EMP#{employee_id}", "sk": "SCORE#latest"})
    item = resp.get("Item")
    if item is None:
        return None
    return _item_to_response(item)


def get_team_scores(manager_id: str) -> list[ScoreResponse]:
    table = _get_table()
    resp = table.query(
        IndexName="gsi1",
        KeyConditionExpression=Key("gsi1pk").eq(f"MGR#{manager_id}")
        & Key("gsi1sk").begins_with("SCORE#"),
    )
    return [_item_to_response(item) for item in resp.get("Items", [])]


def get_all_scores(
    limit: int = 50, next_token: str | None = None
) -> PaginatedScores:
    table = _get_table()
    kwargs: dict[str, Any] = {
        "IndexName": "gsi2",
        "KeyConditionExpression": Key("gsi2pk").eq("SCORES"),
        "ScanIndexForward": False,
        "Limit": limit,
    }
    if next_token:
        import json
        import base64

        kwargs["ExclusiveStartKey"] = json.loads(base64.b64decode(next_token))

    resp = table.query(**kwargs)
    items = [_item_to_response(item) for item in resp.get("Items", [])]

    encoded_token = None
    if "LastEvaluatedKey" in resp:
        import json
        import base64

        encoded_token = base64.b64encode(
            json.dumps(resp["LastEvaluatedKey"]).encode()
        ).decode()

    return PaginatedScores(items=items, count=len(items), next_token=encoded_token)


def get_department_scores(department: str) -> list[ScoreResponse]:
    table = _get_table()
    resp = table.query(
        IndexName="gsi3",
        KeyConditionExpression=Key("gsi3pk").eq(f"DEPT#{department}")
        & Key("gsi3sk").begins_with("SCORE#"),
    )
    return [_item_to_response(item) for item in resp.get("Items", [])]


def put_score(item: dict[str, Any]) -> None:
    table = _get_table()
    table.put_item(Item=item)
    log.info("score_written", employee_id=item.get("employee_id"))
