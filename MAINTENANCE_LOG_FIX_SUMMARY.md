# Maintenance Log URL Fix Summary

## Problem
Maintenance logs were generating successfully but the `document_url` field was intermittently missing, causing the dashboard to show "Maintenance log generated but URL not available."

## Root Causes Identified

### 1. Missing Diagnosis Data
- **Issue**: When ComponentDiagnosisEngine Lambda returned no data for an aircraft, the MaintenanceLogCreator Lambda would return a 404 error before reaching the S3 upload step
- **Fix**: Modified `copilot_maintenance_log_creator_standalone.py` to generate a basic maintenance log even when diagnosis data is missing
- **Code Change**: Instead of returning 404, create empty diagnosis structure and continue with log generation

### 2. Silent S3 Upload Failures
- **Issue**: S3 upload errors were logged but not raised as exceptions, causing Lambda to return success without URL
- **Fix**: Added comprehensive logging and made S3 upload failures raise exceptions
- **Code Change**: `upload_maintenance_log_to_s3()` now raises exception on failure instead of returning None

### 3. API Gateway Lambda Logging
- **Issue**: No visibility into what data was being passed from MaintenanceLogCreator to the dashboard
- **Fix**: Added detailed logging in `dashboard_maintenance_log_api.py` to track document_url presence

## Files Modified

1. **copilot_maintenance_log_creator_standalone.py**
   - Handle missing diagnosis data gracefully
   - Enhanced S3 upload logging
   - Raise exceptions on S3 failures

2. **dashboard_maintenance_log_api.py**
   - Added logging for document_url presence
   - Better error visibility

## Deployment Steps for Clean Deployment

### Prerequisites
Ensure S3 bucket has public access configured:
```powershell
.\scripts\fix_s3_maintenance_logs_access.ps1
```

This script:
- Disables Block Public Access on S3 bucket
- Applies bucket policy for public read on `maintenance-logs/*` prefix
- Verifies access with HTTP 200 response

### Lambda Deployment
The `clean_deployment.py` script already includes Lambda redeployment, but if you need to redeploy manually:

```powershell
# Redeploy Maintenance Log Creator
powershell -File scripts/deploy_maintenance_log_creator.ps1

# Redeploy API Gateway Lambda
Compress-Archive -Path dashboard_maintenance_log_api.py -DestinationPath dashboard_maintenance_log_api.zip -Force
aws lambda update-function-code --function-name DashboardMaintenanceLogAPI --zip-file fileb://dashboard_maintenance_log_api.zip --region us-east-1
Remove-Item dashboard_maintenance_log_api.zip
```

## Testing

### Test Maintenance Log Generation
```powershell
# Test directly via Lambda
aws lambda invoke --function-name CopilotMaintenanceLogCreator --payload file://test-payload.json --region us-east-1 response.json

# Check logs
aws logs tail /aws/lambda/CopilotMaintenanceLogCreator --since 5m --region us-east-1
```

### Verify S3 Access
```powershell
# Check S3 public access settings
aws s3api get-public-access-block --bucket udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z --region ap-south-1

# Should return all false:
# BlockPublicAcls: false
# IgnorePublicAcls: false
# BlockPublicPolicy: false
# RestrictPublicBuckets: false
```

### Test from Dashboard
1. Start dashboard: `npm run dev` (in dashboard directory)
2. Navigate to http://localhost:3000
3. Click on any airport marker
4. Click "Generate Maintenance Log" for any aircraft
5. Verify:
   - Log generates successfully
   - URL opens in new tab
   - HTML maintenance log displays correctly

## Key Configuration

### S3 Bucket
- **Name**: `udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z`
- **Region**: `ap-south-1`
- **Prefix**: `maintenance-logs/`
- **Public Access**: Enabled for maintenance-logs/* prefix only

### Lambda Functions
- **CopilotMaintenanceLogCreator**: us-east-1, Python 3.11
- **DashboardMaintenanceLogAPI**: us-east-1, Python 3.11
- **ComponentDiagnosisEngine**: us-east-1, Python 3.11

### API Gateway
- **ID**: `4o9k9lhtw0`
- **Region**: us-east-1
- **Endpoint**: `/maintenance-log` (POST)

## Troubleshooting

### If URL is still missing:

1. **Check CloudWatch Logs**:
```powershell
aws logs tail /aws/lambda/CopilotMaintenanceLogCreator --since 10m --region us-east-1
```
Look for:
- "✓ Maintenance log uploaded successfully!"
- "HTTPS URL: https://..."
- Any error messages

2. **Check S3 Upload**:
```powershell
aws s3 ls s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/maintenance-logs/ --recursive --region ap-south-1
```

3. **Verify S3 Public Access**:
```powershell
# Test URL accessibility
$url = "https://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z.s3.ap-south-1.amazonaws.com/maintenance-logs/VT-XXX/2026/03/08/maintenance-log-TIMESTAMP.html"
Invoke-WebRequest -Uri $url -Method Head
```

4. **Check API Gateway Lambda**:
```powershell
aws logs tail /aws/lambda/DashboardMaintenanceLogAPI --since 5m --region us-east-1
```
Look for:
- "document_url present: True"
- "document_url value: https://..."

### Common Issues

**Issue**: "Maintenance log generated but URL not available"
- **Cause**: ComponentDiagnosisEngine returned no data
- **Solution**: Fixed in latest code - generates basic log even without diagnosis data

**Issue**: S3 upload succeeds but URL not accessible
- **Cause**: S3 public access not configured
- **Solution**: Run `.\scripts\fix_s3_maintenance_logs_access.ps1`

**Issue**: Lambda timeout
- **Cause**: ComponentDiagnosisEngine taking too long
- **Solution**: Increase Lambda timeout or optimize diagnosis logic

## Success Criteria

✅ Maintenance log generates for ALL aircraft (even without diagnosis data)
✅ document_url field is ALWAYS present in response
✅ S3 URLs are publicly accessible (HTTP 200)
✅ Dashboard opens maintenance log in new tab
✅ HTML maintenance log displays correctly with all sections

## Date Fixed
March 8, 2026

## Related Files
- `copilot_maintenance_log_creator_standalone.py`
- `dashboard_maintenance_log_api.py`
- `scripts/fix_s3_maintenance_logs_access.ps1`
- `scripts/deploy_maintenance_log_creator.ps1`
- `dashboard/src/components/AirportDetailModal.tsx`
