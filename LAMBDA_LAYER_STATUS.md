# Lambda Layer Issue - Status and Resolution

## Current Status

The FlightDataIngestion Lambda function is failing with:
```
Unable to import module 'lambda_function': No module named 'pydantic_core._pydantic_core'
```

## Root Cause

**Python Version Mismatch**: The Lambda function is deployed with Python 3.12 runtime, but the layer was built for Python 3.11.

From `scripts/deploy_flight_ingestion.ps1` line 154:
```powershell
--runtime python3.12
```

The Docker layer build used Python 3.11:
```powershell
public.ecr.aws/lambda/python:3.11
```

## Resolution

### Option 1: Update Lambda to Python 3.11 (Recommended)

Update the deployment script to use Python 3.11:

```powershell
aws lambda update-function-configuration `
    --function-name FlightDataIngestion `
    --runtime python3.11 `
    --region us-east-1
```

Then test:
```powershell
aws lambda invoke --function-name FlightDataIngestion --region us-east-1 output.json
Get-Content output.json
```

### Option 2: Rebuild Layer for Python 3.12

Update `scripts/create_layer_docker.ps1` to use Python 3.12:

Change line 24 from:
```powershell
public.ecr.aws/lambda/python:3.11
```

To:
```powershell
public.ecr.aws/lambda/python:3.12
```

Then rebuild and deploy:
```powershell
./scripts/create_layer_docker.ps1
```

## Files Created

- `lambda_requirements.txt` - Dependencies for Lambda layer
- `scripts/create_flight_ingestion_layer.ps1` - Layer creation script (pip-based)
- `scripts/create_layer_docker.ps1` - Layer creation script (Docker-based, recommended)
- `scripts/create_flight_layer_from_venv.ps1` - Layer from local venv (alternative)

## Visualization Script

The visualization script `notebooks2/opensky_visualization.py` is ready and will work once the Lambda successfully populates the DynamoDB tables. It saves all images to `notebooks2/images/`.

## Next Steps

1. Fix the Python version mismatch (Option 1 recommended)
2. Test the Lambda function
3. Once Lambda runs successfully, it will create and populate the DynamoDB tables
4. Run the visualization script to generate charts
