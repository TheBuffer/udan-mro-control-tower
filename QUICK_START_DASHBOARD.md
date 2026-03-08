# Quick Start Guide - UDAN MRO Dashboard

## Start the Dashboard

```powershell
cd dashboard
npm run dev
```

Then open: http://localhost:5173

## Features

### 1. Interactive Map
- **Airports**: Colored circles by tier (Tier 1 = Major, Tier 2 = Regional, Tier 3 = UDAN)
- **Aircraft**: Airplane symbols (✈️)
  - Green = Operational
  - Red = Needs Maintenance
- Click on airports or aircraft for details

### 2. Fleet Overview
- View all aircraft with real-time data
- Filter by risk level (Low/Medium/High)
- Filter by location
- See risk scores, cycles, RUL, degradation

### 3. AI Copilot Chat
- Ask questions about aircraft status
- Get maintenance recommendations
- Generate maintenance logs
- Dispatch advice

## Test Queries for AI Chat

```
What is the status of VT-TEST1?
Show me aircraft with high risk scores
Generate maintenance log for VT-TEST1
Which aircraft need maintenance?
What are the critical components for VT-TEST1?
```

## Test Aircraft

**VT-TEST1** - Good for testing:
- Location: VABB (Mumbai)
- Risk Score: 82.3 (High)
- ATA Code: 7230 (HPC critical issue)
- Status: Needs maintenance

## Troubleshooting

### Chat not responding?
Check Lambda logs:
```powershell
aws logs tail /aws/lambda/DashboardBedrockProxy --follow --region us-east-1
```

### No aircraft data?
Check API endpoint:
```powershell
Invoke-RestMethod -Uri "https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/aircraft"
```

### Map not loading?
1. Check browser console (F12)
2. Verify internet connection (map tiles from OpenStreetMap)
3. Check CORS errors

## API Endpoints

All endpoints: https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod

- `GET /aircraft` - All aircraft data
- `GET /fleet/overview` - Fleet statistics
- `POST /bedrock/chat` - AI chat

## Status
✅ All features working
✅ Real data from DynamoDB
✅ Bedrock AI integrated
✅ Ready to use
