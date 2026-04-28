import pathlib

import aws_cdk as cdk
from aws_cdk import aws_dynamodb as dynamodb, aws_iam as iam, aws_lambda as _lambda, aws_s3 as s3
from constructs import Construct

PROJECT_ROOT = str(pathlib.Path(__file__).resolve().parent.parent.parent.parent)
LAYER_ZIP = str(pathlib.Path(PROJECT_ROOT) / "layer" / "layer.zip")


class ComputeStack(cdk.Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        stage: str,
        table: dynamodb.Table,
        bucket: s3.Bucket,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        shared_env = {
            "ATTRITION_DYNAMODB_TABLE": table.table_name,
            "ATTRITION_MODEL_BUCKET": bucket.bucket_name,
            "ATTRITION_MODEL_KEY": "model/xgboost_attrition.joblib",
            "ATTRITION_STAGE": stage,
            "POWERTOOLS_SERVICE_NAME": "attrition-score",
        }

        deps_layer = _lambda.LayerVersion(
            self,
            "DepsLayer",
            layer_version_name=f"attrition-deps-{stage}",
            code=_lambda.Code.from_asset(LAYER_ZIP),
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_11],
            compatible_architectures=[_lambda.Architecture.ARM_64],
            description="Python dependencies for attrition scoring",
        )

        app_code = _lambda.Code.from_asset(
            PROJECT_ROOT,
            exclude=[
                "cdk.out",
                "cdk",
                ".git",
                ".venv",
                "tests",
                "layer",
                "model/*.joblib",
                "model/data",
                "scripts",
                "*.md",
                "*.toml",
                "Makefile",
                ".gitignore",
                ".claude",
            ],
        )

        self.api_handler = _lambda.Function(
            self,
            "ApiHandler",
            function_name=f"attrition-api-{stage}",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="api.main.handler",
            code=app_code,
            layers=[deps_layer],
            memory_size=512,
            timeout=cdk.Duration.seconds(30),
            environment=shared_env,
            architecture=_lambda.Architecture.ARM_64,
        )

        self.scorer_fn = _lambda.Function(
            self,
            "ScorerHandler",
            function_name=f"attrition-scorer-{stage}",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="pipeline.scorer.handler",
            code=app_code,
            layers=[deps_layer],
            memory_size=1024,
            timeout=cdk.Duration.minutes(10),
            environment={
                **shared_env,
                "DYNAMODB_TABLE": table.table_name,
                "MODEL_BUCKET": bucket.bucket_name,
                "MODEL_KEY": "model/xgboost_attrition.joblib",
                "MODEL_VERSION": "0.1.0",
            },
            architecture=_lambda.Architecture.ARM_64,
        )

        table.grant_read_write_data(self.api_handler)
        table.grant_read_write_data(self.scorer_fn)
        bucket.grant_read(self.api_handler)
        bucket.grant_read(self.scorer_fn)

        state_machine_arn = (
            f"arn:aws:states:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}"
            f":stateMachine:attrition-scoring-{stage}"
        )
        self.api_handler.add_environment(
            "ATTRITION_SCORING_STATE_MACHINE_ARN", state_machine_arn
        )
        self.api_handler.add_to_role_policy(
            iam.PolicyStatement(
                actions=["states:StartExecution"],
                resources=[state_machine_arn],
            )
        )
