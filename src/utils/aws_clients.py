"""AWS service client factory functions."""

import os
from typing import Optional

import boto3
from botocore.config import Config


def get_aws_config() -> Config:
    """Get standard AWS client configuration."""
    return Config(
        region_name=os.getenv("AWS_REGION", "ap-south-1"),
        retries={"max_attempts": 3, "mode": "adaptive"},
    )


def get_endpoint_url() -> Optional[str]:
    """Get endpoint URL for LocalStack or other local testing."""
    return os.getenv("AWS_ENDPOINT_URL")


def get_dynamodb_client():
    """Get DynamoDB client with standard configuration."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("dynamodb", endpoint_url=endpoint_url, config=config)
    return boto3.client("dynamodb", config=config)


def get_dynamodb_resource():
    """Get DynamoDB resource with standard configuration."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.resource("dynamodb", endpoint_url=endpoint_url, config=config)
    return boto3.resource("dynamodb", config=config)


def get_s3_client():
    """Get S3 client with standard configuration."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("s3", endpoint_url=endpoint_url, config=config)
    return boto3.client("s3", config=config)


def get_sagemaker_client():
    """Get SageMaker client with standard configuration."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("sagemaker", endpoint_url=endpoint_url, config=config)
    return boto3.client("sagemaker", config=config)


def get_sagemaker_runtime_client():
    """Get SageMaker Runtime client for model inference."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("sagemaker-runtime", endpoint_url=endpoint_url, config=config)
    return boto3.client("sagemaker-runtime", config=config)


def get_eventbridge_client():
    """Get EventBridge client with standard configuration."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("events", endpoint_url=endpoint_url, config=config)
    return boto3.client("events", config=config)


def get_bedrock_client():
    """Get Bedrock client for AI copilot."""
    config = get_aws_config()
    return boto3.client("bedrock-runtime", config=config)


def get_opensearch_client():
    """Get OpenSearch client for vector store."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("opensearchserverless", endpoint_url=endpoint_url, config=config)
    return boto3.client("opensearchserverless", config=config)


def get_sns_client():
    """Get SNS client for notifications and alerts."""
    endpoint_url = get_endpoint_url()
    config = get_aws_config()
    
    if endpoint_url:
        return boto3.client("sns", endpoint_url=endpoint_url, config=config)
    return boto3.client("sns", config=config)
