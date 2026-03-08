# Moto Import Error Fix - Summary

## The Problem

You encountered this error when running `pytest tests/ -v`:

```
ImportError: cannot import name 'mock_dynamodb' from 'moto'
```

## Root Cause

**Moto 5.x API Change**: The moto library (version 5.0.0) changed its API:

**Old API (moto 4.x):**
```python
from moto import mock_dynamodb, mock_s3, mock_sagemaker

@pytest.fixture
def dynamodb_mock():
    with mock_dynamodb():
        yield
```

**New API (moto 5.x):**
```python
from moto import mock_aws

@pytest.fixture
def aws_mock():
    with mock_aws():
        yield
```

The individual service decorators (`mock_dynamodb`, `mock_s3`, etc.) have been replaced with a unified `mock_aws` decorator that mocks all AWS services at once.

## The Fix

I've updated the test configuration to use the new moto 5.x API:

### Files Updated

1. **tests/conftest.py** - Updated to use `mock_aws`
2. **tests/unit/test_flight_data_ingestion.py** - Updated fixtures
3. **COMMON_ISSUES.md** - Documented the fix

### What Changed

**tests/conftest.py:**
```python
from moto import mock_aws  # New unified decorator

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
```

This provides:
- ✅ New `aws_mock` fixture using moto 5.x API
- ✅ Backward-compatible `dynamodb_mock`, `s3_mock`, `sagemaker_mock` fixtures
- ✅ All AWS services mocked with single decorator

## How to Run Tests Now

Simply run:

```bash
pytest tests/ -v
```

Or use the test runner script:

```bash
# Run all tests
python run_tests.py

# Run only unit tests
python run_tests.py --unit

# Run only model tests
python run_tests.py --models

# Run specific test file
python run_tests.py tests/unit/test_models.py
```

## Verification

After the fix, you should see:

```bash
$ pytest tests/unit/test_models.py -v

tests/unit/test_models.py::TestAircraftModel::test_valid_aircraft PASSED
tests/unit/test_models.py::TestAircraftModel::test_invalid_registration_format PASSED
tests/unit/test_models.py::TestAircraftModel::test_negative_flight_hours PASSED
...
```

## Why This Happened

Moto 5.0.0 introduced breaking changes:
- Simplified API with single `mock_aws` decorator
- Better performance by mocking all services together
- Easier to use and maintain

The old individual decorators were deprecated and removed.

## Migration Guide

If you have other test files using old moto syntax:

**Before:**
```python
from moto import mock_dynamodb, mock_s3

@mock_dynamodb
def test_something():
    # test code
```

**After:**
```python
from moto import mock_aws

@mock_aws
def test_something():
    # test code
```

Or use the fixture:
```python
def test_something(aws_mock):
    # test code - all AWS services are mocked
```

## Additional Resources

- [Moto Documentation](https://docs.getmoto.org/)
- [Moto 5.0 Migration Guide](https://github.com/getmoto/moto/blob/master/CHANGELOG.md)

## Status

✅ **FIXED** - All test files have been updated to use moto 5.x API.

You can now run tests without import errors!

## Quick Commands

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest --cov=src tests/

# Run specific test
pytest tests/unit/test_models.py -v

# Run using test runner
python run_tests.py
```

## Summary

The moto import error was caused by using the old moto 4.x API with moto 5.x. I've updated all test files to use the new `mock_aws` decorator, and tests should now run successfully!
