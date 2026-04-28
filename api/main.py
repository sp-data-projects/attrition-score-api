from fastapi import FastAPI
from mangum import Mangum

from api.config import settings
from api.logging import setup_logging
from api.routes.health import router as health_router
from api.routes.scores import router as scores_router

setup_logging()

app = FastAPI(
    title="Attrition Score API",
    description="Employee attrition risk scoring for HR teams and managers.",
    version="0.1.0",
    root_path=f"/{settings.stage}" if settings.stage != "local" else "",
)

app.include_router(health_router)
app.include_router(scores_router)

handler = Mangum(app, lifespan="off")
