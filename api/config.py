from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "ATTRITION_"}

    aws_region: str = "us-east-1"
    dynamodb_table: str = "attrition-scores"
    model_bucket: str = "attrition-model-artifacts"
    model_key: str = "model/xgboost_attrition.joblib"
    cognito_user_pool_id: str = ""
    cognito_region: str = "us-east-1"
    scoring_state_machine_arn: str = ""
    log_level: str = "INFO"
    stage: str = "dev"


settings = Settings()
