# Setup Instructions

## Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- AWS CLI (optional, for deployment)
- Node.js 18+ (for AWS CDK)

## Installation Steps

### 1. Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

**Standard Installation:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**If you encounter dependency conflicts:**
```bash
# Option 1: Use flexible versions
pip install -r requirements-flexible.txt

# Option 2: Use minimal requirements
pip install -r requirements-minimal.txt

# Option 3: Install core packages only
pip install boto3 pydantic pytest hypothesis moto requests
```

This will install:
- boto3 (AWS SDK)
- pydantic (Data validation)
- pytest (Testing framework)
- hypothesis (Property-based testing)
- moto (AWS service mocking)
- requests (HTTP client)
- aws-cdk-lib (Infrastructure as code)

### 3. Verify Installation

```bash
python -c "import boto3; import pydantic; print('✓ Dependencies installed successfully')"
```

### 4. Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/unit/test_models.py -v

# Run with coverage
pytest --cov=src tests/
```

### 5. Test Flight Ingestion Locally

```bash
python scripts/test_flight_ingestion.py
```

### 6. Validate Project Setup

```bash
python validate_setup.py
```

## Expected Output After Setup

```
============================================================
UDAN MRO Control Tower - Project Setup Validation
============================================================

Checking: Project Structure
------------------------------------------------------------
✅ All required files and directories exist

Checking: Module Imports
------------------------------------------------------------
✅ All data models can be imported
✅ Utility modules can be imported

Checking: Model Validation
------------------------------------------------------------
✅ Data models can be instantiated and validated

============================================================
✅ All validation checks passed!
============================================================
```

## Troubleshooting

### Issue: "No module named 'boto3'"

**Solution:** Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: "No module named 'pydantic'"

**Solution:** Ensure virtual environment is activated
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

# Then install
pip install -r requirements.txt
```

### Issue: "ImportError: No module named 'src'"

**Solution:** Run scripts from project root directory
```bash
# Make sure you're in the project root
cd /path/to/AIforBharat

# Then run
python scripts/test_flight_ingestion.py
```

### Issue: AWS credentials not configured

**Solution:** Configure AWS CLI (only needed for deployment)
```bash
aws configure
```

Or set environment variables:
```bash
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_DEFAULT_REGION=ap-south-1
```

## Development Workflow

### 1. Activate Virtual Environment
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. Make Code Changes
Edit files in `src/` directory

### 3. Run Tests
```bash
pytest tests/ -v
```

### 4. Check Code Quality (Optional)
```bash
# Install dev tools
pip install black flake8 mypy

# Format code
black src/ tests/

# Check style
flake8 src/ tests/

# Type checking
mypy src/
```

### 5. Deploy to AWS (When Ready)
```bash
cd src/infrastructure
cdk deploy
```

## Quick Start Commands

```bash
# Complete setup (Windows)
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python validate_setup.py

# Complete setup (Linux/Mac)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python validate_setup.py

# Run tests
pytest tests/ -v

# Test flight ingestion
python scripts/test_flight_ingestion.py
```

## Next Steps

After successful setup:

1. ✅ Dependencies installed
2. ✅ Tests passing
3. ✅ Project structure validated
4. 🔄 Continue with Task 2.2 (Property tests)
5. 🔄 Deploy infrastructure to AWS
6. 🔄 Test end-to-end workflows

## AWS Deployment (Optional)

### Install AWS CDK
```bash
npm install -g aws-cdk
```

### Bootstrap CDK (First time only)
```bash
cdk bootstrap aws://ACCOUNT-ID/REGION
```

### Deploy Infrastructure
```bash
cd src/infrastructure
cdk deploy --all
```

### Verify Deployment
```bash
aws lambda list-functions --query 'Functions[?contains(FunctionName, `FlightDataIngestion`)].FunctionName'
```

## Support

If you encounter issues:

1. Check that Python 3.11+ is installed: `python --version`
2. Verify virtual environment is activated (you should see `(venv)` in prompt)
3. Ensure you're in the project root directory
4. Try reinstalling dependencies: `pip install -r requirements.txt --force-reinstall`

## Summary

The boto3 error you saw is **expected** and **normal** for a fresh project. Simply follow the installation steps above to resolve it:

```bash
# Quick fix
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

After this, all imports will work correctly!
