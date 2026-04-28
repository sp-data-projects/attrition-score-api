from datetime import datetime

from pydantic import BaseModel, Field


class AttritionScore(BaseModel):
    employee_id: str
    score: float = Field(ge=0.0, le=1.0)
    risk_level: str = Field(pattern="^(low|medium|high|critical)$")
    top_factors: list[str]
    scored_at: datetime
    model_version: str


class ScoreResponse(BaseModel):
    employee_id: str
    employee_name: str
    department: str
    job_role: str
    manager_id: str
    score: float
    risk_level: str
    top_factors: list[str]
    scored_at: datetime
    model_version: str


class PaginatedScores(BaseModel):
    items: list[ScoreResponse]
    count: int
    next_token: str | None = None


class RefreshResponse(BaseModel):
    execution_arn: str
    status: str


class HealthResponse(BaseModel):
    status: str
    version: str
    stage: str
