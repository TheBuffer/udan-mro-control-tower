"""Data layer CDK stack - DynamoDB tables and S3 buckets."""

from aws_cdk import (
    Stack,
    RemovalPolicy,
    Duration,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
)
from constructs import Construct


class DataStack(Stack):
    """Stack for data storage resources."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # DynamoDB Tables
        
        # FlightOperations table
        self.flight_operations_table = dynamodb.Table(
            self,
            "FlightOperationsTable",
            partition_key=dynamodb.Attribute(
                name="aircraft_registration",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
            time_to_live_attribute="ttl"
        )
        
        # Add GSI for querying by aircraft type
        self.flight_operations_table.add_global_secondary_index(
            index_name="aircraft-type-index",
            partition_key=dynamodb.Attribute(
                name="aircraft_type",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.STRING
            )
        )
        
        # MaintenanceLogs table
        self.maintenance_logs_table = dynamodb.Table(
            self,
            "MaintenanceLogsTable",
            partition_key=dynamodb.Attribute(
                name="aircraft_registration",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="event_timestamp",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN
        )
        
        # Add GSI for querying by ATA chapter
        self.maintenance_logs_table.add_global_secondary_index(
            index_name="ata-chapter-index",
            partition_key=dynamodb.Attribute(
                name="ata_chapter",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="event_timestamp",
                type=dynamodb.AttributeType.STRING
            )
        )
        
        # AircraftHealth table
        self.aircraft_health_table = dynamodb.Table(
            self,
            "AircraftHealthTable",
            partition_key=dynamodb.Attribute(
                name="aircraft_registration",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="sensor_reading_timestamp",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
            time_to_live_attribute="ttl"
        )
        
        # RiskScores table
        self.risk_scores_table = dynamodb.Table(
            self,
            "RiskScoresTable",
            partition_key=dynamodb.Attribute(
                name="aircraft_registration",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN
        )
        
        # Add GSI for querying by risk level
        self.risk_scores_table.add_global_secondary_index(
            index_name="risk-level-index",
            partition_key=dynamodb.Attribute(
                name="risk_level",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="risk_score",
                type=dynamodb.AttributeType.NUMBER
            )
        )
        
        # AirportMetadata table
        self.airport_metadata_table = dynamodb.Table(
            self,
            "AirportMetadataTable",
            partition_key=dynamodb.Attribute(
                name="airport_code",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.RETAIN
        )
        
        # UDANRoutes table
        self.udan_routes_table = dynamodb.Table(
            self,
            "UDANRoutesTable",
            partition_key=dynamodb.Attribute(
                name="route_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.RETAIN
        )
        
        # DecisionTraces table for audit logging
        self.decision_traces_table = dynamodb.Table(
            self,
            "DecisionTracesTable",
            partition_key=dynamodb.Attribute(
                name="trace_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN
        )
        
        # Add GSI for querying by user and timestamp
        self.decision_traces_table.add_global_secondary_index(
            index_name="user-timestamp-index",
            partition_key=dynamodb.Attribute(
                name="user_id",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.STRING
            )
        )
        
        # PredictiveMaintenancePredictions table
        self.predictions_table = dynamodb.Table(
            self,
            "PredictionsTable",
            partition_key=dynamodb.Attribute(
                name="aircraft_registration",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="prediction_timestamp",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
            time_to_live_attribute="ttl"
        )
        
        # Add GSI for querying low confidence predictions
        self.predictions_table.add_global_secondary_index(
            index_name="low-confidence-index",
            partition_key=dynamodb.Attribute(
                name="low_confidence_flag",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="prediction_timestamp",
                type=dynamodb.AttributeType.STRING
            )
        )
        
        # S3 Buckets
        
        # Raw data lake bucket
        self.raw_data_bucket = s3.Bucket(
            self,
            "RawDataBucket",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.RETAIN,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="archive-old-data",
                    enabled=True,
                    transitions=[
                        s3.Transition(
                            storage_class=s3.StorageClass.GLACIER,
                            transition_after=Duration.days(90)
                        )
                    ],
                    expiration=Duration.days(730)  # 2 years
                )
            ]
        )
        
        # Maintenance knowledge base bucket
        self.knowledge_bucket = s3.Bucket(
            self,
            "KnowledgeBucket",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.RETAIN
        )
        
        # Audit logs bucket (immutable)
        self.audit_logs_bucket = s3.Bucket(
            self,
            "AuditLogsBucket",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.RETAIN,
            object_lock_enabled=True  # Immutability
        )
        
        # Reports bucket
        self.reports_bucket = s3.Bucket(
            self,
            "ReportsBucket",
            versioned=False,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="delete-old-reports",
                    enabled=True,
                    expiration=Duration.days(30)
                )
            ]
        )
