"""Shared utilities for UDAN MRO Control Tower."""

from .aws_clients import (
    get_dynamodb_client,
    get_dynamodb_resource,
    get_s3_client,
    get_sagemaker_client,
    get_eventbridge_client,
    get_sns_client,
)
from .logging_config import get_logger

__all__ = [
    "get_dynamodb_client",
    "get_dynamodb_resource",
    "get_s3_client",
    "get_sagemaker_client",
    "get_eventbridge_client",
    "get_sns_client",
    "get_logger",
]
