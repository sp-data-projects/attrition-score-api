#!/usr/bin/env python3
import os

import aws_cdk as cdk

from attrition_score.stacks.storage import StorageStack
from attrition_score.stacks.auth import AuthStack
from attrition_score.stacks.compute import ComputeStack
from attrition_score.stacks.api import ApiStack
from attrition_score.stacks.pipeline import PipelineStack

app = cdk.App()
stage = app.node.try_get_context("stage") or "dev"
env = cdk.Environment(
    account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
    region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
)

storage = StorageStack(app, f"attrition-storage-{stage}", env=env, stage=stage)
auth = AuthStack(app, f"attrition-auth-{stage}", env=env, stage=stage)
compute = ComputeStack(
    app,
    f"attrition-compute-{stage}",
    env=env,
    stage=stage,
    table=storage.table,
    bucket=storage.bucket,
)
api = ApiStack(
    app,
    f"attrition-api-{stage}",
    env=env,
    stage=stage,
    api_handler=compute.api_handler,
    user_pool=auth.user_pool,
)
pipeline = PipelineStack(
    app,
    f"attrition-pipeline-{stage}",
    env=env,
    stage=stage,
    scorer_fn=compute.scorer_fn,
)

app.synth()
