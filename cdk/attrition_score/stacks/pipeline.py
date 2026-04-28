import aws_cdk as cdk
from aws_cdk import (
    aws_events as events,
    aws_events_targets as targets,
    aws_lambda as _lambda,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
)
from constructs import Construct


class PipelineStack(cdk.Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        stage: str,
        scorer_fn: _lambda.Function,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        score_task = tasks.LambdaInvoke(
            self,
            "ScoreEmployees",
            lambda_function=scorer_fn,
            output_path="$.Payload",
            retry_on_service_exceptions=True,
        )

        check_errors = sfn.Choice(self, "HasErrors")
        success = sfn.Succeed(self, "ScoringComplete")
        partial = sfn.Succeed(self, "ScoringPartial")

        definition = score_task.next(
            check_errors.when(
                sfn.Condition.number_greater_than("$.errors", 0), partial
            ).otherwise(success)
        )

        self.state_machine = sfn.StateMachine(
            self,
            "ScoringPipeline",
            state_machine_name=f"attrition-scoring-{stage}",
            definition_body=sfn.DefinitionBody.from_chainable(definition),
            timeout=cdk.Duration.minutes(15),
        )

        events.Rule(
            self,
            "DailyScoring",
            rule_name=f"attrition-daily-scoring-{stage}",
            schedule=events.Schedule.cron(hour="6", minute="0"),
            targets=[targets.SfnStateMachine(self.state_machine)],
        )

        cdk.CfnOutput(
            self, "StateMachineArn", value=self.state_machine.state_machine_arn
        )
