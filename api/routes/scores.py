import json
from typing import Annotated

import boto3
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.auth import CurrentUser, Role, get_current_user, require_hr
from api.config import settings
from api.schemas import PaginatedScores, RefreshResponse, ScoreResponse
from api.services.dynamo import get_all_scores, get_score, get_team_scores

log = structlog.get_logger()
router = APIRouter(prefix="/scores", tags=["scores"])


@router.get("", response_model=PaginatedScores)
def list_scores(
    _user: Annotated[CurrentUser, Depends(require_hr)],
    limit: int = Query(default=50, ge=1, le=200),
    next_token: str | None = Query(default=None),
) -> PaginatedScores:
    return get_all_scores(limit=limit, next_token=next_token)


@router.get("/{employee_id}", response_model=ScoreResponse)
def read_score(
    employee_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ScoreResponse:
    score = get_score(employee_id)
    if score is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Score not found")

    if user.role == Role.MANAGER and score.manager_id != user.employee_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your report")

    return score


@router.get("/team/{manager_id}", response_model=list[ScoreResponse])
def read_team_scores(
    manager_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[ScoreResponse]:
    if user.role == Role.MANAGER and user.employee_id != manager_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Can only view your own team"
        )

    return get_team_scores(manager_id)


@router.post("/refresh", response_model=RefreshResponse, status_code=status.HTTP_202_ACCEPTED)
def trigger_refresh(
    _user: Annotated[CurrentUser, Depends(require_hr)],
) -> RefreshResponse:
    sfn = boto3.client("stepfunctions", region_name=settings.aws_region)
    resp = sfn.start_execution(
        stateMachineArn=settings.scoring_state_machine_arn,
        input=json.dumps({"triggered_by": "api"}),
    )
    log.info("scoring_refresh_triggered", execution_arn=resp["executionArn"])
    return RefreshResponse(execution_arn=resp["executionArn"], status="RUNNING")
