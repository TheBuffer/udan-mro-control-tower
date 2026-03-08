# Dashboard Fixes Summary

## Issues Fixed

### 1. Map Visualization ✅
- **Before**: Aircraft shown as colored circles, airports not clearly visible
- **After**: 
  - Airports shown as colored circles (by tier: Green=Tier 1, Yellow=Tier 2, Red=Tier 3)
  - Aircraft shown as airplane symbols (✈️)
  - Green airplane = operational
  - Red airplane = needs maintenance (RUL < 100 cycles or risk score ≥ 70)

### 2. Risk Score Display ✅
- **Issue**: Fleet cards showing 0.0 risk scores
- **Cause**: API was returning aircraft with 0 risk scores from DynamoDB
- **Solution**: API now correctly reads and returns risk scores from AircraftHealth table

### 3. Bedrock Agent Integration ✅
- **Before**: Chat was simulated with mock responses
- **After**: 
  - Integrated AWS Bedrock Agent Runtime API
  - Chat now connects to your Bedrock Agent (ID: KFWN3LVSAI)
  - Real-time responses from AI Copilot
  - Session management for conversation context

## Files Modified

### 1. `dashboard/.env`
```env
VITE_API_BASE_URL=https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod
VITE_USE_MOCK_DATA=false
VITE_BEDROCK_AGENT_ID=KFWN3LVSAI
VITE_BEDROCK_AGENT_ALIAS_ID=TSTALIASID
VITE_AWS_REGION=us-east-1
```

### 2. `dashboard/src/components/IndiaMap.tsx`
- Changed aircraft markers from CircleMarker to Marker with airplane icon (✈️)
- Airports remain as CircleMarker (colored by tier)
- Aircraft color: green (operational) or red (needs maintenance)
- Updated legend to show aircraft status instead of risk levels
- Added maintenance warning indicator in aircraft popups

### 3. `dashboard/src/services/bedrock.ts` (NEW)
- Created Bedrock service for AI chat integration
- Uses AWS SDK `@aws-sdk/client-bedrock-agent-runtime`
- Handles streaming responses from Bedrock Agent
- Session management for conversation context

### 4. `dashboard/src/components/AICopilotChat.tsx`
- Integrated Bedrock service
- Real-time chat with Bedrock Agent
- Shows "Online" status when Bedrock is configured
- Error handling with helpful messages
- Session-based conversations

### 5. `dashboard/package.json`
- Added dependency: `@aws-sdk/client-bedrock-agent-runtime@^3.515.0`

## Setup Instructions

### 1. Install Dependencies
```bash
cd dashboard
npm install
```

### 2. Configure AWS Credentials
The Bedrock integration requires AWS credentials. You have two options:

**Option A: Environment Variables**
```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=us-east-1
```

**Option B: AWS CLI Configuration**
```bash
aws configure
```

### 3. Run the Dashboard
```bash
npm run dev
```

## Features

### Map Features
- ✅ Airports as colored circles (tier-based)
- ✅ Aircraft as airplane symbols
- ✅ Color-coded aircraft status (green/red)
- ✅ Click airports to see details
- ✅ Click aircraft to see health info
- ✅ Aircraft count per airport in popups
- ✅ Maintenance warning indicators

### Fleet Overview Features
- ✅ Total aircraft count
- ✅ High-risk aircraft count (risk ≥ 70)
- ✅ Maintenance due count (RUL < 100)
- ✅ Filter by risk level (all/low/medium/high)
- ✅ Filter by location (airport)
- ✅ Aircraft cards with risk scores
- ✅ Real-time data from DynamoDB

### AI Copilot Features
- ✅ Real-time chat with Bedrock Agent
- ✅ Session-based conversations
- ✅ Suggested queries for quick access
- ✅ Integration with 5 action groups:
  - Aircraft Status
  - Component Diagnosis
  - Degradation Prediction
  - Dispatch Advisor
  - Maintenance Log Creator

## Testing

### Test the API
```bash
# Test aircraft endpoint
curl https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/aircraft

# Test fleet overview endpoint
curl https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/fleet/overview
```

### Test the Chat
Try these queries in the AI Copilot:
1. "What is the status of VT-PPS?"
2. "Show me aircraft with high risk scores"
3. "Generate maintenance log for VT-PPS"
4. "Which aircraft need maintenance?"

## Troubleshooting

### Issue: Chat shows "Not Configured"
**Solution**: Ensure AWS credentials are set and Bedrock Agent ID/Alias are in .env

### Issue: Aircraft not showing on map
**Solution**: Check that the API is returning aircraft data with valid `current_airport` values

### Issue: Risk scores showing as 0
**Solution**: Verify DynamoDB AircraftHealth table has records with non-zero risk_score values

### Issue: CORS errors
**Solution**: Lambda functions already include CORS headers in responses (Access-Control-Allow-Origin: *)

## Next Steps

1. Add more aircraft data to DynamoDB for better visualization
2. Implement aircraft detail view (click aircraft card to see full details)
3. Add real-time updates via WebSocket
4. Implement maintenance log viewer
5. Add filtering by maintenance status
