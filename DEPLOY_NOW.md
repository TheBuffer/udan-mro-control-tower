# Deploy Predictive Maintenance Model - Step by Step

## ✅ Prerequisites Verified
- Model exists in S3: ✓
- Normalization stats exist: ✓
- CDK installed: ✓

## 🚀 Deploy Now (3 Commands)

### Step 1: Deploy Data Stack (DynamoDB Tables & S3)
```bash
cd src/infrastructure
cdk deploy UdanMroDataStack --require-approval never
```

**This creates**:
- DynamoDB tables (FlightOperations, AircraftHealth, RiskScores, Predictions, etc.)
- S3 buckets (RawData, Knowledge, AuditLogs, Reports)

**Time**: ~3-5 minutes

---

### Step 2: Deploy Compute Stack (Lambda Functions)
```bash
cdk deploy UdanMroComputeStack --require-approval never
```

**This creates**:
- Flight Data Ingestion Lambda
- **Predictive Maintenance Lambda** ← Our new function!
- IAM roles and permissions
- EventBridge schedules

**Time**: ~3-5 minutes

---

### Step 3: Test the Lambda
```bash
cd ../..
python scripts/test_predictive_model_local.py --aircraft VT-FXP VT-SYW VT-HKC
```

**This will**:
- Load model from S3
- Fetch aircraft health data
- Generate predictions
- Display results

---

## 🎯 Expected Output

After Step 2, you should see:
```
✅ UdanMroComputeStack

Outputs:
UdanMroComputeStack.PredictiveMaintenanceFunctionName = UdanMroComputeStack-PredictiveMaintenanceFunction...

Stack ARN:
arn:aws:cloudformation:ap-south-1:...
```

After Step 3, you should see:
```
✓ Prediction generated
  Degradation Score: 0.456
  RUL Estimate: 87 cycles
  Total Cycles: 160
```

---

## 🔍 Verify Deployment

### Check Lambda exists:
```bash
aws lambda list-functions --query "Functions[?contains(FunctionName, 'PredictiveMaintenance')].FunctionName"
```

### Invoke Lambda directly:
```bash
aws lambda invoke \
  --function-name UdanMroComputeStack-PredictiveMaintenanceFunction... \
  --payload '{"aircraft_registration": "VT-FXP"}' \
  response.json

cat response.json
```

---

## ⚠️ If Deployment Fails

### Check CDK Bootstrap:
```bash
cdk bootstrap aws://ACCOUNT-ID/ap-south-1
```

### Check AWS Credentials:
```bash
aws sts get-caller-identity
```

### View CloudFormation Events:
```bash
aws cloudformation describe-stack-events \
  --stack-name UdanMroComputeStack \
  --max-items 10
```

---

## 📊 Monitor After Deployment

### View Lambda Logs:
```bash
aws logs tail /aws/lambda/UdanMroComputeStack-PredictiveMaintenanceFunction --follow
```

### Check DynamoDB Tables:
```bash
aws dynamodb list-tables | grep -E "(Predictions|AircraftHealth)"
```

---

## 🎉 Success Checklist

- [ ] DataStack deployed successfully
- [ ] ComputeStack deployed successfully  
- [ ] Lambda function visible in AWS Console
- [ ] Test script runs without errors
- [ ] Predictions generated for test aircraft

---

**Ready? Start with Step 1!**

```bash
cd src/infrastructure
cdk deploy UdanMroDataStack --require-approval never
```
