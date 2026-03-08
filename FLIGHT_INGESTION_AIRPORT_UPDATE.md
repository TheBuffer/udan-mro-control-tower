# Flight Ingestion Lambda - Airport Metadata Integration

## Summary

Updated the flight ingestion Lambda to properly integrate with the real airport metadata from DynamoDB.

## Changes Made

### 1. Lambda Function (`src/lambdas/flight_data_ingestion.py`)

**Added environment variable constant:**
```python
AIRPORT_METADATA_TABLE = os.getenv("AIRPORT_METADATA_TABLE", "AirportMetadata")
```

**Updated lambda_handler to use the constant:**
```python
airport_database = load_airport_database(dynamodb, AIRPORT_METADATA_TABLE)
```

### 2. CDK Infrastructure (`src/infrastructure/stacks/compute_stack.py`)

**Added read permission for AirportMetadata table:**
```python
data_stack.airport_metadata_table.grant_read_data(lambda_role)
```

**Added environment variable to Lambda configuration:**
```python
environment={
    "FLIGHT_OPERATIONS_TABLE": data_stack.flight_operations_table.table_name,
    "UDAN_ROUTES_TABLE": data_stack.udan_routes_table.table_name,
    "AIRPORT_METADATA_TABLE": data_stack.airport_metadata_table.table_name,  # NEW
    "RAW_DATA_BUCKET": data_stack.raw_data_bucket.bucket_name,
    "EVENT_BUS_NAME": "default",
    "LOG_LEVEL": "INFO"
}
```

## How It Works

### Data Flow

1. **Lambda starts** → Reads `AIRPORT_METADATA_TABLE` environment variable
2. **Loads airport data** → Calls `load_airport_database(dynamodb, AIRPORT_METADATA_TABLE)`
3. **DynamoDB query** → Scans the AirportMetadata table for all airports
4. **Fallback** → If DynamoDB fails, uses `get_default_airport_database()` with hardcoded data
5. **Airport matching** → Uses `find_nearest_airport()` with Haversine distance calculation
6. **Enrichment** → Adds airport tier, MRO capabilities, and location data to flight operations

### Airport Database Schema

Each airport record contains:
```python
{
    "icao_code": "VIDP",           # Primary key
    "iata_code": "DEL",
    "name": "Indira Gandhi International Airport",
    "city": "Delhi",
    "state": "Delhi",
    "latitude": 28.5562,           # Used for geolocation
    "longitude": 77.1000,          # Used for geolocation
    "elevation_ft": 777,
    "airport_type": "large_airport",
    "tier": 1,                     # 1=Full MRO, 2=Limited MRO, 3=No MRO
    "has_mro_facility": True,
    "mro_capabilities": ["heavy_maintenance", "engine_overhaul", ...],
    "runway_count": 3,
    "is_international": True,
    "is_udan_airport": False
}
```

### Geolocation Logic

When a grounded aircraft is detected (`on_ground: true`):

1. **Extract coordinates** from OpenSky data (latitude, longitude)
2. **Calculate distances** to all airports using Haversine formula
3. **Find nearest** airport within 10km radius
4. **Identify tier** from airport metadata (Tier 1/2/3)
5. **Log details** including airport name, tier, and ICAO code

Example log output:
```
Aircraft VT-ABC (ICAO24: a12345) grounded at VIDP (Indira Gandhi International) - Tier 1
```

## Testing

### Unit Tests

The existing unit tests already mock the airport database:

```python
def test_find_nearest_airport(self):
    airport_database = {
        "VIDP": {"latitude": 28.5562, "longitude": 77.1000, "tier": 1},
        "VABM": {"latitude": 25.4401, "longitude": 81.7339, "tier": 3}
    }
    
    nearest = find_nearest_airport(28.5562, 77.1025, airport_database)
    assert nearest == "VIDP"
```

### Integration Testing

To test with real DynamoDB data:

1. **Populate the table:**
   ```bash
   python scripts/populate_airport_metadata.py --create-table
   ```

2. **Verify the data:**
   ```bash
   python scripts/populate_airport_metadata.py --verify-only
   ```

3. **Run the Lambda locally:**
   ```bash
   # Set environment variables
   export AIRPORT_METADATA_TABLE=AirportMetadata
   export AWS_REGION=ap-south-1
   
   # Invoke Lambda
   python -c "from src.lambdas.flight_data_ingestion import lambda_handler; lambda_handler({}, None)"
   ```

4. **Check CloudWatch logs** for airport identification messages

## Benefits

### 1. Real Airport Data
- Uses actual coordinates from OurAirports.com
- Accurate tier classification based on known MRO facilities
- Real-time updates possible through DynamoDB

### 2. Scalability
- Easy to add new airports without code changes
- Centralized airport data management
- Supports multiple Lambda functions accessing same data

### 3. Flexibility
- Fallback to hardcoded data if DynamoDB unavailable
- Environment variable allows different tables per environment (dev/staging/prod)
- Can update airport data without redeploying Lambda

### 4. Risk Scoring Integration
- Airport tier directly influences contextual risk score
- Tier 3 airports (no MRO) → Higher risk
- Tier 1 airports (full MRO) → Lower risk

## Next Steps

### Immediate
- ✅ Lambda updated to use real airport data
- ✅ CDK infrastructure configured with permissions
- ✅ Environment variable added

### Future Enhancements
1. **Add more airports** - Expand from 21 to 100+ Indian airports
2. **Real-time updates** - API to update airport metadata dynamically
3. **Airport status** - Track temporary MRO facility closures
4. **Weather integration** - Add weather conditions to airport metadata
5. **Spares inventory** - Track actual spares availability at each airport

## Deployment

When deploying with CDK:

```bash
# Synthesize CloudFormation template
cdk synth

# Deploy data stack first (creates AirportMetadata table)
cdk deploy DataStack

# Populate airport data
python scripts/populate_airport_metadata.py --create-table --region ap-south-1

# Deploy compute stack (creates Lambda with environment variable)
cdk deploy ComputeStack

# Verify Lambda has correct environment variable
aws lambda get-function-configuration --function-name FlightDataIngestionFunction \
  --query 'Environment.Variables.AIRPORT_METADATA_TABLE'
```

## Troubleshooting

### Lambda can't read from DynamoDB

**Symptom:** Logs show "Failed to load airport database" and falls back to default data

**Solution:**
1. Check IAM permissions: `data_stack.airport_metadata_table.grant_read_data(lambda_role)`
2. Verify table exists: `aws dynamodb describe-table --table-name AirportMetadata`
3. Check environment variable: `aws lambda get-function-configuration --function-name FlightDataIngestionFunction`

### No airports found near aircraft

**Symptom:** Logs show "Aircraft on ground but no nearby airport found"

**Possible causes:**
1. Aircraft coordinates outside India bounding box
2. No airports within 10km radius (increase `max_distance_km`)
3. Airport coordinates incorrect in database

**Solution:**
1. Verify aircraft coordinates are valid
2. Check airport coordinates in DynamoDB
3. Increase search radius if needed

### Fallback data being used instead of DynamoDB

**Symptom:** Logs show "Loaded X airports" but using hardcoded data

**Solution:**
1. Check DynamoDB table is populated: `python scripts/populate_airport_metadata.py --verify-only`
2. Verify Lambda has read permissions
3. Check CloudWatch logs for DynamoDB errors

## Data Ethics Compliance

All airport data used complies with the project's data ethics requirements:

- **Source:** OurAirports.com (public domain)
- **Tier Classification:** Based on publicly available MRO facility information
- **No Proprietary Data:** No airline-specific or DGCA-restricted information
- **Transparency:** Complete data provenance documented

## References

- [OurAirports.com](https://ourairports.com/data/) - Public domain airport data
- [UDAN Scheme](https://www.civilaviation.gov.in/en/udan) - Regional connectivity information
- [Airport Metadata Summary](AIRPORT_METADATA_SUMMARY.md) - Complete airport list
- [Airport Tier Reference](AIRPORT_TIER_REFERENCE.md) - Tier classification details
