import aws_cdk as cdk
from aws_cdk import (
    aws_apigateway as apigw,
    aws_cognito as cognito,
    aws_lambda as _lambda,
)
from constructs import Construct


class ApiStack(cdk.Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        stage: str,
        api_handler: _lambda.Function,
        user_pool: cognito.UserPool,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        authorizer = apigw.CognitoUserPoolsAuthorizer(
            self,
            "CognitoAuthorizer",
            cognito_user_pools=[user_pool],
            authorizer_name=f"attrition-authorizer-{stage}",
        )

        self.api = apigw.LambdaRestApi(
            self,
            "AttritionApi",
            rest_api_name=f"attrition-api-{stage}",
            handler=api_handler,
            proxy=False,
            deploy_options=apigw.StageOptions(
                stage_name=stage,
                throttling_rate_limit=100,
                throttling_burst_limit=50,
            ),
        )

        health = self.api.root.add_resource("health")
        health.add_method(
            "GET",
            apigw.LambdaIntegration(api_handler),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        scores = self.api.root.add_resource("scores")
        scores.add_method(
            "GET",
            apigw.LambdaIntegration(api_handler),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )
        scores.add_method(
            "POST",
            apigw.LambdaIntegration(api_handler),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        score_by_id = scores.add_resource("{employee_id}")
        score_by_id.add_method(
            "GET",
            apigw.LambdaIntegration(api_handler),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        team = scores.add_resource("team")
        team_by_mgr = team.add_resource("{manager_id}")
        team_by_mgr.add_method(
            "GET",
            apigw.LambdaIntegration(api_handler),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        refresh = scores.add_resource("refresh")
        refresh.add_method(
            "POST",
            apigw.LambdaIntegration(api_handler),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        cdk.CfnOutput(self, "ApiUrl", value=self.api.url)
