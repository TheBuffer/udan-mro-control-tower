"""Compute layer CDK stack - Lambda functions and Step Functions."""

from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_events as events,
    aws_events_targets as targets,
    aws_ecr as ecr,
)
from constructs import Construct


class ComputeStack(Stack):
    """Stack for compute resources (Lambda, Step Functions)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        data_stack,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.data_stack = data_stack
        
        # Create IAM role for Lambda functions
        lambda_role = iam.Role(
            self,
            "LambdaExecutionRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ]
        )
        
        # Grant permissions to access DynamoDB tables
        data_stack.flight_operations_table.grant_read_write_data(lambda_role)
        data_stack.udan_routes_table.grant_read_data(lambda_role)
        data_stack.airport_metadata_table.grant_read_data(lambda_role)
        data_stack.aircraft_health_table.grant_read_data(lambda_role)
        data_stack.risk_scores_table.grant_read_write_data(lambda_role)
        data_stack.predictions_table.grant_read_write_data(lambda_role)
        
        # Grant permissions to access S3 buckets
        data_stack.raw_data_bucket.grant_read_write(lambda_role)
        
        # Grant permissions to publish to EventBridge
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=["events:PutEvents"],
                resources=["*"]
            )
        )
        
        # Use public Lambda layers for XGBoost and data science packages
        # AWS Data Science layer (pandas, numpy, scipy, scikit-learn)
        aws_data_science_layer = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "AWSDataScienceLayer",
            "arn:aws:lambda:ap-south-1:336392948345:layer:AWSSDKPandas-Python311:12"
        )
        
        # Klayers XGBoost layer
        xgboost_layer = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "XGBoostLayer",
            "arn:aws:lambda:ap-south-1:770693421928:layer:Klayers-p311-xgboost:8"
        )
        
        # Flight Data Ingestion Lambda
        self.flight_ingestion_lambda = lambda_.Function(
            self,
            "FlightDataIngestionFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="src.lambdas.flight_data_ingestion.lambda_handler",
            code=lambda_.Code.from_asset(
                "../..",
                bundling={
                    "image": lambda_.Runtime.PYTHON_3_11.bundling_image,
                    "command": [
                        "bash", "-c",
                        "pip install -r requirements.txt -t /asset-output && cp -r src /asset-output/"
                    ],
                }
            ),
            role=lambda_role,
            timeout=Duration.seconds(300),
            memory_size=512,
            environment={
                "FLIGHT_OPERATIONS_TABLE": data_stack.flight_operations_table.table_name,
                "UDAN_ROUTES_TABLE": data_stack.udan_routes_table.table_name,
                "AIRPORT_METADATA_TABLE": data_stack.airport_metadata_table.table_name,
                "RAW_DATA_BUCKET": data_stack.raw_data_bucket.bucket_name,
                "EVENT_BUS_NAME": "default",
                "LOG_LEVEL": "INFO"
            },
            description="Ingests flight operations data from public APIs"
        )
        
        # EventBridge rule to trigger Lambda every 15 minutes
        ingestion_schedule = events.Rule(
            self,
            "FlightIngestionSchedule",
            schedule=events.Schedule.rate(Duration.minutes(15)),
            description="Trigger flight data ingestion every 15 minutes"
        )
        
        ingestion_schedule.add_target(
            targets.LambdaFunction(self.flight_ingestion_lambda)
        )
        
        # Predictive Maintenance Inference Lambda (Container Image)
        self.predictive_maintenance_lambda = lambda_.DockerImageFunction(
            self,
            "PredictiveMaintenanceFunction",
            code=lambda_.DockerImageCode.from_ecr(
                repository=ecr.Repository.from_repository_name(
                    self,
                    "PredictiveMaintenanceRepo",
                    "predictive-maintenance"
                ),
                tag_or_digest="latest"
            ),
            role=lambda_role,
            timeout=Duration.seconds(900),  # 15 minutes for model loading and inference
            memory_size=3008,  # High memory for XGBoost model
            environment={
                "MODEL_BUCKET": data_stack.raw_data_bucket.bucket_name,
                "MODEL_KEY": "models/20260307_023838/xgboost_model.json",
                "NORMALIZATION_STATS_KEY": "training-data/20260307_014123/normalization_stats.json",
                "PREDICTIONS_TABLE": data_stack.predictions_table.table_name,
                "AIRCRAFT_HEALTH_TABLE": data_stack.aircraft_health_table.table_name,
                "CONFIDENCE_THRESHOLD": "0.70",
                "LOG_LEVEL": "INFO"
            },
            description="Generates predictive maintenance forecasts using XGBoost model"
        )
        
        # Additional Lambda functions will be added in subsequent tasks
        # - Maintenance log processor
        # - Risk scoring engine
        # - Copilot tool functions
        # - etc.
