# Dashboard API Deployment Summary

## Deployed Components

### Lambda Functions

1. **DashboardFleetAPI**
   - Function: `DashboardFleetAPI`
   - Handler: `dashboard_fleet_api.lambda_handler`
   - Runtime: Python 3.11
   - Purpose: Returns all aircraft with their current health data
   - Endpoint: GET /aircraft

2. **DashboardFleetOverviewAPI**
   - Function: `DashboardFleetOverviewAPI`
   - Handler: `dashboard_fleet_overview_api.lambda_handler`
   - Runtime: Python 3.11
   - Purpose: Returns fleet overview with summary statistics
   - Endpoint: GET /fleet/overview

### API Gateway

- **API ID**: 4o9k9lhtw0
- **Base URL**: https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod
- **Region**: us-east-1
- **Stage**: prod

### Endpoints

1. **GET /aircraft**
   - URL: https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/aircraft
   - Returns: Array of aircraft with health data
   - Response format:
     ```json
     [
       {
         "registration": "VT-ABC",
         "current_airport": "VABB",
         "total_cycles": 5000,
         "degradation_score": 75.5,
         "rul_cycles": 45,
         "risk_score": 82.3,
         "last_updated": "2026-03-07T10:30:00Z"
       }
     ]
     ```

2. **GET /fleet/overview**
   - URL: https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/fleet/overview
   - Returns: Fleet summary with statistics
   - Response format:
     ```json
     {
       "total_aircraft": 12,
       "high_risk_count": 3,
       "maintenance_due_count": 5,
       "aircraft": [...]
     }
     ```

## Dashboard Configuration

The dashboard is configured to use the deployed API:

**File**: `dashboard/.env`
```env
VITE_API_BASE_URL=https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod
VITE_USE_MOCK_DATA=false
```

## Running the Dashboard

```bash
cd dashboard
npm install
npm run dev
```

The dashboard will now fetch real data from your DynamoDB tables via the API Gateway.

## Features Implemented

✅ Fleet data API (GET /aircraft)
✅ Fleet overview API (GET /fleet/overview)
✅ API Gateway with CORS support
✅ Lambda proxy integration
✅ Dashboard configured to use real API
✅ Two-column layout: map on left, AI chat on right
✅ Fleet overview with filtering
✅ Aircraft markers on map color-coded by risk score

## Data Source

The API reads from the `UdanMRO-AircraftHealth` DynamoDB table in us-east-1 region.

## Testing

Test the endpoints:
```bash
# Test aircraft endpoint
curl https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/aircraft

# Test fleet overview endpoint
curl https://4o9k9lhtw0.execute-api.us-east-1.amazonaws.com/prod/fleet/overview
```

## Deployment Scripts

- `scripts/deploy_dashboard_api.ps1` - Deploys Lambda functions
- `scripts/create_dashboard_api_gateway.ps1` - Creates API Gateway and integrates with Lambdas

## Next Steps

1. Run the dashboard: `cd dashboard && npm run dev`
2. View the fleet data with aircraft markers on the map
3. Use the AI Copilot chat (configure Bedrock Agent ID in .env)
4. Filter aircraft by risk level and location
