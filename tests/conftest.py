"""Pytest configuration and shared fixtures."""

import os
import pytest
from moto import mock_aws


@pytest.fixture(scope="session")
def aws_credentials():
    """Mock AWS credentials for testing."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "ap-south-1"
    os.environ["AWS_REGION"] = "ap-south-1"


@pytest.fixture
def aws_mock(aws_credentials):
    """Mock all AWS services for testing."""
    with mock_aws():
        yield


# Legacy fixtures for backward compatibility
@pytest.fixture
def dynamodb_mock(aws_mock):
    """Mock DynamoDB for testing."""
    yield


@pytest.fixture
def s3_mock(aws_mock):
    """Mock S3 for testing."""
    yield


@pytest.fixture
def sagemaker_mock(aws_mock):
    """Mock SageMaker for testing."""
    yield
