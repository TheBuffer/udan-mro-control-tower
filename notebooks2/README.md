# OpenSky Flight Tracking Notebooks

This folder contains Jupyter notebooks for visualizing real-time flight data from the OpenSky Network and CMAPSS engine assignments.

## Notebooks

### 01_opensky_flight_tracking.ipynb
Visualizes:
- Real-time flight operations from OpenSky Network
- Grounded aircraft detection and locations
- Aircraft-to-CMAPSS engine mappings
- Aircraft health data initialization
- Geographic distribution of grounded aircraft

## Prerequisites

1. **AWS Credentials**: Ensure your AWS credentials are configured
   ```powershell
   aws configure
   ```

2. **Python Dependencies**: Install required packages
   ```powershell
   pip install boto3 pandas matplotlib seaborn jupyter
   ```

3. **Deployed Lambda**: The flight ingestion Lambda must be deployed and running
   ```powershell
   .\scripts\deploy_flight_ingestion.ps1
   ```

4. **DynamoDB Tables**: Ensure these tables exist:
   - FlightOperations
   - AircraftEngineMapping
   - AircraftHealth
   - AirportMetadata

## Usage

1. Start Jupyter:
   ```powershell
   jupyter notebook notebooks2/
   ```

2. Open `01_opensky_flight_tracking.ipynb`

3. Run all cells to:
   - Fetch data from DynamoDB
   - Generate visualizations
   - Export data to CSV

## Data Flow

```
OpenSky API → Lambda (every 15 min) → DynamoDB → Notebook → Visualizations
```

## Visualizations Included

1. **Flight Status Distribution** - Pie chart of grounded vs airborne
2. **Top Airports** - Bar chart of grounded aircraft by airport
3. **Assignment Timeline** - Line chart of CMAPSS assignments over time
4. **Dataset Distribution** - Bar chart of aircraft by CMAPSS dataset
5. **Max RUL Distribution** - Histogram of maximum RUL values
6. **Time Cycles Distribution** - Histogram of current operational cycles
7. **Geographic Map** - Scatter plot of grounded aircraft locations
8. **Summary Table** - Combined view of all aircraft data

## Exported Files

The notebook exports three CSV files:
- `flight_operations_export.csv` - All flight operations
- `aircraft_engine_mappings_export.csv` - Aircraft-to-engine mappings
- `aircraft_health_export.csv` - Aircraft health data

## Troubleshooting

**No data showing up?**
- Check if Lambda has run: `aws lambda invoke --function-name FlightDataIngestion output.json`
- View Lambda logs: `aws logs tail /aws/lambda/FlightDataIngestion --follow`
- Verify DynamoDB tables have data: Check AWS Console

**Permission errors?**
- Ensure your AWS credentials have read access to DynamoDB tables
- Check IAM policies for your user/role

**Empty visualizations?**
- Wait 15 minutes for the first Lambda execution
- Or manually trigger: `aws lambda invoke --function-name FlightDataIngestion output.json`

## Next Steps

After visualizing the data:
1. Run predictive maintenance inference on aircraft with health data
2. Calculate risk scores for grounded aircraft
3. Generate dispatch recommendations
