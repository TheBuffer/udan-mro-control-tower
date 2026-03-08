# Common Issues and Solutions

## Issue: Moto Import Error - "cannot import name 'mock_dynamodb'"

### Symptoms
```
ImportError: cannot import name 'mock_dynamodb' from 'moto'
```

### Cause
Moto 5.x changed the decorator API. The old decorators like `mock_dynamodb`, `mock_s3`, etc. have been replaced with a unified `mock_aws` decorator.

### Solution
This has been fixed in `tests/conftest.py`. If you still see this error, make sure you have the latest version of the test files.

**The fix uses:**
```python
from moto import mock_aws  # New unified decorator

@pytest.fixture
def aws_mock(aws_credentials):
    """Mock all AWS services for testing."""
    with mock_aws():
        yield
```

**Instead of the old syntax:**
```python
from moto import mock_dynamodb, mock_s3, mock_sagemaker  # Old, deprecated
```

---

## Issue: Dependency Conflict with pytest and pytest-asyncio

### Symptoms
```
ERROR: Cannot install -r requirements.txt (line 11) and pytest==8.0.0 
because these package versions have conflicting dependencies.
The conflict is caused by:
    The user requested pytest==8.0.0
    pytest-asyncio 0.23.4 depends on pytest<8 and >=7.0.0
```

### Solution

This has been fixed in the requirements.txt file. If you still see this error:

**Option 1: Use the fixed requirements.txt**
```bash
pip install -r requirements.txt
```

**Option 2: Use flexible version requirements**
```bash
pip install -r requirements-flexible.txt
```

**Option 3: Install without version constraints**
```bash
pip install boto3 pydantic pytest hypothesis moto requests aws-cdk-lib
```

---

## Issue: "No module named 'boto3'" or "No module named 'pydantic'"

### Why This Happens

This is a **normal and expected error** for a fresh project. It occurs because:

1. The project dependencies (boto3, pydantic, etc.) are not installed yet
2. Python can't find the required packages in your environment
3. You need to install the dependencies listed in `requirements.txt`

### Solution

**Step 1: Create and activate virtual environment**

Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

Linux/Mac:
```bash
python3 -m venv venv
source venv/bin/activate
```

**Step 2: Install dependencies**
```bash
pip install -r requirements.txt
```

**Step 3: Verify installation**
```bash
python validate_setup.py
```

### Quick Fix (One Command)

Windows:
```bash
setup.bat
```

Linux/Mac:
```bash
bash setup.sh
```

### What Gets Installed

When you run `pip install -r requirements.txt`, the following packages are installed:

- **boto3** (1.34.51) - AWS SDK for Python
- **pydantic** (2.6.1) - Data validation using Python type hints
- **pytest** (8.0.0) - Testing framework
- **hypothesis** (6.98.3) - Property-based testing
- **moto** (5.0.0) - Mock AWS services for testing
- **requests** (2.31.0) - HTTP library
- **aws-cdk-lib** (2.125.0) - AWS Cloud Development Kit

### Verification

After installation, verify everything works:

```bash
# Test imports
python -c "import boto3; import pydantic; print('✓ Success!')"

# Run validation
python validate_setup.py

# Run tests
pytest tests/unit/test_models.py -v
```

---

## Issue: Virtual Environment Not Activated

### Symptoms
- Dependencies installed but still getting import errors
- `pip list` shows no packages installed
- Prompt doesn't show `(venv)` prefix

### Solution

Make sure virtual environment is activated:

Windows:
```bash
venv\Scripts\activate
```

Linux/Mac:
```bash
source venv/bin/activate
```

You should see `(venv)` at the beginning of your command prompt.

---

## Issue: "Python is not recognized" (Windows)

### Solution

Add Python to your PATH:

1. Find Python installation directory (usually `C:\Python311\` or `C:\Users\YourName\AppData\Local\Programs\Python\Python311\`)
2. Add to PATH:
   - Open System Properties → Environment Variables
   - Edit PATH variable
   - Add Python directory and Scripts subdirectory
3. Restart terminal

Or reinstall Python and check "Add Python to PATH" during installation.

---

## Issue: AWS Credentials Not Configured

### Symptoms
- `NoCredentialsError` when running AWS operations
- `Unable to locate credentials`

### Solution

**Option 1: AWS CLI**
```bash
aws configure
```

**Option 2: Environment Variables**
```bash
# Windows
set AWS_ACCESS_KEY_ID=your_key
set AWS_SECRET_ACCESS_KEY=your_secret
set AWS_DEFAULT_REGION=ap-south-1

# Linux/Mac
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_DEFAULT_REGION=ap-south-1
```

**Note:** AWS credentials are only needed for actual deployment, not for local testing with moto.

---

## Issue: Tests Failing with "No module named 'src'"

### Solution

Run tests from the project root directory:

```bash
# Make sure you're in the right directory
cd /path/to/AIforBharat

# Then run tests
pytest tests/ -v
```

---

## Issue: CDK Command Not Found

### Solution

Install AWS CDK globally:

```bash
npm install -g aws-cdk
```

Verify installation:
```bash
cdk --version
```

---

## Issue: Permission Denied (Linux/Mac)

### Solution

Make scripts executable:

```bash
chmod +x setup.sh
chmod +x scripts/test_flight_ingestion.py
```

---

## Issue: Slow Dependency Installation

### Solution

Use a faster mirror or upgrade pip:

```bash
# Upgrade pip
pip install --upgrade pip

# Use faster mirror (optional)
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

---

## Issue: Import Errors After Installation

### Checklist

1. ✅ Virtual environment activated? (Check for `(venv)` in prompt)
2. ✅ Dependencies installed? Run `pip list | grep boto3`
3. ✅ In correct directory? Run `pwd` or `cd` to check
4. ✅ Python version correct? Run `python --version` (should be 3.11+)

### Nuclear Option (Fresh Start)

If nothing works, start fresh:

```bash
# Remove virtual environment
rm -rf venv  # Linux/Mac
rmdir /s venv  # Windows

# Remove Python cache
find . -type d -name __pycache__ -exec rm -rf {} +  # Linux/Mac
del /s /q __pycache__  # Windows

# Start over
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

---

## Getting Help

If you're still stuck:

1. Check Python version: `python --version` (must be 3.11+)
2. Check pip version: `pip --version`
3. List installed packages: `pip list`
4. Check virtual environment: `which python` (Linux/Mac) or `where python` (Windows)
5. Review error messages carefully - they usually indicate what's missing

## Summary

**The boto3 error is normal and expected!** It simply means dependencies aren't installed yet. Running `setup.bat` (Windows) or `bash setup.sh` (Linux/Mac) will fix it automatically.

```bash
# Windows - One command to fix everything
setup.bat

# Linux/Mac - One command to fix everything
bash setup.sh
```

After this, all imports will work correctly and you can proceed with development!
