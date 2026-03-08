# Dashboard Maintenance Log CORS Issue - CONTINUE HERE

## 🚨 URGENT PROBLEM
Dashboard on CloudFront shows **"Failed to fetch"** error when generating maintenance logs. This is a **CORS (Cross-Origin Resource Sharing)** issue.

## ✅ What's Working
- Backend API works perfectly (tested via Lambda - successfully generated log for VT-EPU)
- Dashboard works locally with `npm run dev` (uses proxy, no CORS)
- 186 aircraft in AircraftHealth table
- 39 predictions in DegradationPredictions table
- Lambda already returns CORS headers
- Dashboard rebuilt with correct production API URL
- CloudFront cache invalidated

## ❌ Root Cause
**API Gateway `/maintenance-log` endpoint missing OPTIONS method for CORS preflight.**

When browser makes cross-origin POST request:
1. Browser first sends OPTIONS request (CORS preflight)
2. API Gateway returns error because OPTIONS method doesn't exist
3. Browser blocks the actual POST request
4. User sees "Failed to fetch"

## 🔧 Solution Required
Configure CORS on API Gateway `/maintenance-log` endpoint:

1. **Add OPTIONS method** to `/maintenance-log` resource
2. **Configure mock integration** for OPTIONS (returns 200 immediately)
3. **Add CORS response headers**:
   - `Access-Control-Allow-Origin: *`
   - `Access-Control-Allow-Methods: POST, OPTIONS`
   - `Access-Control-Allow-Headers: Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token`
4. **Redeploy API Gateway** to prod stage

## 📝 Previous Attempt
Tried `scripts/fix_maintenance_log_cors.ps1` but had JSON formatting errors in PowerShell. Script partially deployed but OPTIONS configuration failed.

## 🎯 Next Steps
**Option 1: Fix via AWS Console (Fastest)**
1. Open API Gateway console: https://console.aws.amazon.com/apigateway
2. Select API: `4o9k9lhtw0`
3. Find `/maintenance-log` resource
4. Click "Actions" → "Enable CORS"
5. Configure:
   - Methods: POST, OPTIONS
   - Headers: Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token
   - Origin: *
6. Deploy to "prod" stage

**Option 2: Fix via CLI (Proper way)**
Create corrected PowerShell script with proper JSON escaping for AWS CLI commands.

## 📊 AWS Resources
- **API Gateway ID**: 4o9k9lhtw0
- **Region**: us-east-1
- **Stage**: prod
- **Endpoint**: https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod
- **CloudFront**: E25Q4J0I739WLL
- **Dashboard URL**: https://dae77jnaco4z7.cloudfront.net

## 🧪 Test Commands
```powershell
# Test Lambda directly (works)
aws lambda invoke --function-name DashboardMaintenanceLogAPI --region us-east-1 --cli-binary-format raw-in-base64-out --payload file://test_payload.json response.json

# Test via API Gateway (after CORS fix)
curl -X POST https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/maintenance-log -H "Content-Type: application/json" -d '{"aircraft_registration":"VT-EPU"}'

# Test OPTIONS (should return 200 with CORS headers)
curl -X OPTIONS https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/maintenance-log -H "Origin: https://dae77jnaco4z7.cloudfront.net"
```

## 📁 Key Files
- `dashboard_maintenance_log_api.py` - Lambda handler (already has CORS headers)
- `copilot_maintenance_log_creator_standalone.py` - Creates maintenance logs
- `dashboard/.env.production` - API Gateway URL config
- `scripts/fix_maintenance_log_cors.ps1` - CORS fix script (needs correction)
- `test_payload.json` - Test payload: `{"aircraft_registration": "VT-EPU"}`

## 💡 Why This Happened
The `/maintenance-log` endpoint was added to API Gateway but CORS was never configured. Local dev worked because Vite proxy doesn't trigger CORS. CloudFront deployment exposed the issue because browser enforces CORS for cross-origin requests.

## ⚡ Quick Win
Use AWS Console "Enable CORS" button - it's literally 2 clicks and will fix the issue immediately. Then redeploy to prod stage.

---
**STATUS**: Waiting for CORS configuration on API Gateway
**PRIORITY**: HIGH - Dashboard is deployed but maintenance log feature is broken
**IMPACT**: Users can see aircraft but cannot generate maintenance logs
