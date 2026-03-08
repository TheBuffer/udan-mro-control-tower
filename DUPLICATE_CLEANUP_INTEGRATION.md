# Duplicate Health Record Cleanup Integration

## Overview
Integrated automatic duplicate health record cleanup into the Flight Data Ingestion Lambda. The cleanup runs automatically whenever OpenSky data is ingested and new aircraft health records are created.

## Changes Made

### 1. New Function: `cleanup_duplicate_health_records()`
**Location**: `src/lambdas/flight_data_ingestion.py` (Line ~1119)

**Purpose**: Automatically clean up duplicate health records before writing new data.

**Logic**:
- Query all records for an aircraft from DynamoDB
- If duplicates exist, compare `current_airport` field
- **Same airport**: Delete newer record (aircraft hasn't moved, older data still valid)
- **Different airport**: Delete older record (aircraft has moved to new location)

**Parameters**:
- `aircraft_registration`: Aircraft registration (VT-XXX)
- `current_airport`: Current airport ICAO code
- `dynamodb_resource`: Boto3 DynamoDB resource
- `health_table_name`: AircraftHealth table name

### 2. Updated Function: `initialize_aircraft_health_data()`
**Changes**:
- Added `current_airport` parameter (optional)
- Calls `cleanup_duplicate_health_records()` before writing new data
- Includes `current_airport` in DynamoDB item

**New Behavior**:
1. Clean up any duplicate records first
2. Store full time-series data to S3
3. Store metadata to DynamoDB with `current_airport` field
4. Ensures `s3_data_location` is always populated

### 3. Updated Function: `process_new_grounded_aircraft()`
**Changes**:
- Added `current_airport` parameter
- Passes `current_airport` to `initialize_aircraft_health_data()`

### 4. Updated Function: `lambda_handler()`
**Changes**:
- Passes `aircraft.current_airport` to `process_new_grounded_aircraft()`

## DynamoDB Schema Update

### AircraftHealth Table
**New Field**: `current_airport` (String, optional)
- Stores the ICAO code of the airport where the aircraft is currently located
- Used by cleanup logic to determine if aircraft has moved

**Existing Fields**:
- `aircraft_registration` (Partition Key)
- `sensor_reading_timestamp` (Sort Key)
- `s3_data_location` (String) - Always populated now
- `sensor_readings` (Map)
- `operational_settings` (Map)
- `time_cycles` (Number)
- `data_source` (String)
- `is_synthetic` (Boolean)

## Cleanup Logic Flow

```
1. OpenSky data ingested
   ↓
2. New grounded aircraft detected
   ↓
3. cleanup_duplicate_health_records() called
   ↓
4. Query all records for aircraft
   ↓
5. If duplicates found:
   - Compare current_airport fields
   - Same airport? → Delete newer record
   - Different airport? → Delete older record
   ↓
6. Write new health record with:
   - Full sensor data to S3
   - Metadata to DynamoDB
   - s3_data_location populated
   - current_airport included
```

## Benefits

1. **Automatic Cleanup**: No manual scripts needed
2. **Smart Logic**: Preserves correct record based on aircraft movement
3. **Data Integrity**: Ensures only one record per aircraft
4. **S3 Location**: Always populated for degradation predictions
5. **Airport Tracking**: Maintains current location for dispatch decisions

## Testing

### Deploy Updated Lambda
```powershell
.\scripts\deploy_flight_ingestion.ps1
```

### Test Manually
```powershell
aws lambda invoke `
  --function-name FlightDataIngestion `
  --region us-east-1 `
  output.json
```

### Verify No Duplicates
```powershell
# Query DynamoDB for an aircraft
aws dynamodb query `
  --table-name UdanMRO-AircraftHealth `
  --key-condition-expression "aircraft_registration = :reg" `
  --expression-attribute-values '{":reg":{"S":"VT-HKC"}}' `
  --region us-east-1
```

Should return only 1 record per aircraft.

## Next Steps

1. Deploy the updated Lambda function
2. Test with existing grounded aircraft (VT-FXP, VT-HKC, VT-SYW)
3. Verify cleanup logic works correctly
4. Monitor CloudWatch logs for cleanup messages
5. Run degradation prediction Lambda to verify S3 locations work

## Related Files

- `src/lambdas/flight_data_ingestion.py` - Main Lambda with cleanup logic
- `scripts/deploy_flight_ingestion.ps1` - Deployment script
- `scripts/cleanup_duplicate_records.ps1` - Old manual cleanup (no longer needed)
- `scripts/populate_health_s3_locations_fast.ps1` - Old manual S3 population (no longer needed)
