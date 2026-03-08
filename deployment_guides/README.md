# Deployment Guides

This folder contains comprehensive deployment guides for all components of the UDAN MRO Control Tower system.

## Available Guides

### 1. OpenSky Flight Data Ingestion
**File:** `OPENSKY_DEPLOYMENT_GUIDE.md`

Deploys automated flight data ingestion from OpenSky Network with:
- Lambda function for data fetching
- EventBridge scheduled rule (every 15 minutes)
- Automatic CMAPSS engine assignment
- DynamoDB storage for flight operations, mappings, and health data

**Quick Start:**
```powershell
.\scripts\deploy_flight_ingestion.ps1
.\scripts\test_flight_ingestion.ps1
```

**What it does:**
- Fetches real-time flight data from OpenSky API
- Detects grounded aircraft in India region
- Assigns CMAPSS engine data to new aircraft
- Stores data to DynamoDB and S3

---

### 2. Predictive Maintenance Model
**File:** `PREDICTIVE_MODEL_DEPLOYMENT_GUIDE.md`

Deploys XGBoost predictive maintenance model with:
- Lambda function for inference
- Model loading from S3
- Degradation score prediction
- RUL (Remaining Useful Life) calculation

**Quick Start:**
```powershell
.\scripts\deploy_predictive_model.py
.\scripts\test_predictive_inference.py
```

**What it does:**
- Loads trained XGBoost model from S3
- Predicts degradation scores (0.0-1.0)
- Calculates RUL from degradation
- Provides confidence intervals
- Caches predictions in DynamoDB

---

## Deployment Order

For a complete system deployment, follow this order:

1. **Infrastructure Setup** (Prerequisites)
   - Create DynamoDB tables
   - Create S3 buckets
   - Upload CMAPSS data
   - Configure AWS credentials

2. **Flight Data Ingestion** → `OPENSKY_DEPLOYMENT_GUIDE.md`
   - Deploy Lambda + EventBridge
   - Verify data ingestion
   - Check DynamoDB tables

3. **Predictive Maintenance** → `PREDICTIVE_MODEL_DEPLOYMENT_GUIDE.md`
   - Train XGBoost model (if not done)
   - Deploy inference Lambda
   - Test predictions

4. **Risk Scoring Engine** (Coming soon)
   - Deploy risk calculation Lambda
   - Configure scoring weights
   - Set up alerting

5. **Bedrock AI Copilot** (Coming soon)
   - Deploy copilot tool Lambdas
   - Configure Bedrock Agent
   - Link knowledge base

6. **Dashboard API** (Coming soon)
   - Deploy API Gateway
   - Create Lambda handlers
   - Set up WebSocket API

## Common Prerequisites

All deployments require:

1. **AWS CLI** configured with credentials
   ```powershell
   aws configure
   ```

2. **Python 3.12** with required packages
   ```powershell
   pip install boto3 pandas numpy xgboost
   ```

3. **DynamoDB Tables:**
   - FlightOperations
   - AircraftEngineMapping
   - AircraftHealth
   - AirportMetadata
   - UDANRoutes
   - RiskScores
   - PredictiveMaintenancePredictions

4. **S3 Buckets:**
   - Raw data bucket (for flight ops, health data)
   - Model bucket (for XGBoost models)

5. **IAM Permissions:**
   - Lambda execution role
   - DynamoDB read/write
   - S3 read/write
   - EventBridge invoke

## Testing

Each deployment guide includes testing instructions. General testing approach:

1. **Unit Test:** Test Lambda function directly
   ```powershell
   aws lambda invoke --function-name <FunctionName> output.json
   ```

2. **Integration Test:** Verify data flow end-to-end
   ```powershell
   .\scripts\test_<component>.ps1
   ```

3. **Visualization:** Use Jupyter notebooks to visualize results
   ```powershell
   jupyter notebook notebooks2/
   ```

## Monitoring

Monitor all deployed components:

**CloudWatch Logs:**
```powershell
aws logs tail /aws/lambda/<FunctionName> --follow --region us-east-1
```

**DynamoDB Metrics:**
- Check read/write capacity
- Monitor throttling events
- Review item counts

**Lambda Metrics:**
- Invocation count
- Error rate
- Duration
- Concurrent executions

## Cost Optimization

Tips for reducing AWS costs:

1. **Lambda:**
   - Use appropriate memory size (512 MB default)
   - Set reasonable timeout (300s default)
   - Enable Lambda container reuse

2. **DynamoDB:**
   - Use on-demand pricing for variable workloads
   - Enable auto-scaling for provisioned capacity
   - Set appropriate TTL for temporary data

3. **S3:**
   - Use lifecycle policies to archive old data
   - Enable intelligent tiering
   - Compress large files

4. **EventBridge:**
   - Adjust schedule frequency as needed
   - Disable rules when not in use

## Troubleshooting

Common issues across deployments:

**Permission Errors:**
- Verify IAM role has necessary policies
- Check resource-based policies (Lambda, S3)
- Ensure cross-service permissions are configured

**Timeout Errors:**
- Increase Lambda timeout
- Optimize code for performance
- Use batch operations for DynamoDB

**Data Not Appearing:**
- Check Lambda logs for errors
- Verify DynamoDB table names match environment variables
- Ensure S3 bucket paths are correct

**API Rate Limiting:**
- OpenSky API: Respect rate limits (anonymous: 100 req/day)
- Consider caching responses
- Implement exponential backoff

## Support

For deployment issues:

1. Check the specific deployment guide
2. Review CloudWatch logs
3. Verify prerequisites are met
4. Test components individually
5. Check AWS service status

## Future Guides

Coming soon:

- Risk Scoring Engine Deployment
- Bedrock AI Copilot Deployment
- Dashboard API Deployment
- Frontend Deployment (React + CloudFront)
- Complete System Integration Guide
- Production Deployment Checklist
- Disaster Recovery Guide
- Security Hardening Guide

## Contributing

When adding new deployment guides:

1. Follow the existing format
2. Include prerequisites section
3. Provide step-by-step instructions
4. Add testing procedures
5. Include troubleshooting tips
6. Update this README with the new guide
