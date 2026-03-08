# Aircraft-to-CMAPSS Engine Mapping Implementation

## Overview

Successfully implemented automatic CMAPSS engine data assignment for newly detected grounded aircraft in the `flight_data_ingestion.py` Lambda function.

## What Was Implemented

### 1. New Environment Variables
- `AIRCRAFT_ENGINE_MAPPING_TABLE`: DynamoDB table for storing aircraft-to-engine mappings
- `AIRCRAFT_HEALTH_TABLE`: DynamoDB table for storing aircraft health data
- `CMAPSS_DATA_PATH`: Path to CMAPSS dataset files (default: "CMAPSSData")

### 2. Core Functions Added

#### `check_aircraft_engine_mapping()`
- Checks if an aircraft already has a CMAPSS engine assigned
- Queries the AircraftEngineMapping DynamoDB table
- Returns existing mapping or None

#### `get_available_cmapss_engines()`
- Retrieves list of unassigned CMAPSS engine units
- Supports all 4 CMAPSS datasets (FD001-FD004)
- Tracks which engines are already assigned to aircraft

#### `assign_cmapss_engine_to_aircraft()`
- Randomly assigns an available CMAPSS engine unit to an aircraft
- Uses deterministic random selection based on ICAO24 for consistency
- Stores mapping in DynamoDB with metadata

#### `load_cmapss_engine_data()`
- Loads sensor readings for a specific CMAPSS engine unit
- Reads from train_FD001.txt (or other datasets)
- Returns all time-series readings for the engine

#### `initialize_aircraft_health_data()`
- Stores CMAPSS engine data to S3 (full time-series)
- Stores latest reading metadata to DynamoDB AircraftHealth table
- Marks data as synthetic and auto-assigned

#### `process_new_grounded_aircraft()`
- Main orchestration function
- Checks for existing mapping
- Assigns engine if new aircraft
- Loads and initializes health data
- Handles errors gracefully

### 3. Integration into Lambda Handler

Modified the `lambda_handler` to:
- Process each grounded aircraft (`on_ground=true`)
- Call `process_new_grounded_aircraft()` for each grounded aircraft
- Track count of newly processed aircraft
- Include metrics in response

## Workflow

```
OpenSky API → Detect Grounded Aircraft → Check Mapping
                                              ↓
                                         No Mapping?
                                              ↓
                                    Assign Random CMAPSS Engine
                                              ↓
                                    Load Engine Sensor Data
                                              ↓
                                    Store to S3 + DynamoDB
                                              ↓
                                    Ready for Predictions!
```

## Data Flow

1. **OpenSky Detection**: Lambda detects aircraft with `on_ground=true`
2. **Mapping Check**: Query AircraftEngineMapping table
3. **Engine Assignment**: If new, randomly select from available engines
4. **Data Loading**: Read CMAPSS train data for assigned engine
5. **Health Initialization**: Store full time-series to S3, latest reading to DynamoDB
6. **Downstream Ready**: XGBoost model can now run predictions on this aircraft

## DynamoDB Schema

### AircraftEngineMapping Table
```json
{
  "aircraft_registration": "VT-ABC",  // Partition key
  "icao24": "a12b34",
  "engine_unit_id": 42,
  "dataset": "FD001",
  "assigned_at": "2024-03-07T10:30:00Z",
  "data_source": "auto_assigned"
}
```

### AircraftHealth Table (Updated)
```json
{
  "aircraft_registration": "VT-ABC",  // Partition key
  "sensor_reading_timestamp": "2024-03-07T10:30:00Z",  // Sort key
  "time_cycles": 150,
  "remaining_useful_life": null,
  "degradation_score": 0.0,
  "sensor_readings": { ... },
  "operational_settings": { ... },
  "s3_data_location": "s3://bucket/path/to/data.json",
  "data_source": "nasa_cmapss_auto_assigned",
  "is_synthetic": true
}
```

## Key Features

### Idempotency
- Same aircraft always gets same engine (deterministic random based on ICAO24)
- Checks for existing mapping before assigning
- Safe to run multiple times

### Scalability
- Supports all 4 CMAPSS datasets (597 total engines)
- Tracks available engines to avoid conflicts
- Handles engine exhaustion gracefully

### Error Handling
- Graceful degradation if CMAPSS data unavailable
- Logs warnings but doesn't fail entire ingestion
- Continues processing other aircraft if one fails

### Data Provenance
- Clearly marks data as synthetic
- Tracks data source as "nasa_cmapss_auto_assigned"
- Maintains traceability for compliance

## Testing Recommendations

1. **Unit Tests**:
   - Test engine assignment logic
   - Test mapping persistence
   - Test data loading from CMAPSS files

2. **Integration Tests**:
   - Test full workflow from OpenSky detection to health data storage
   - Verify DynamoDB records created correctly
   - Verify S3 data stored correctly

3. **Edge Cases**:
   - All engines assigned (exhaustion scenario)
   - CMAPSS data files missing
   - DynamoDB table doesn't exist
   - Duplicate aircraft detection

## Next Steps

1. **Create DynamoDB Table**: Deploy AircraftEngineMapping table with proper schema
2. **Test Locally**: Run with sample OpenSky data
3. **Deploy**: Update Lambda environment variables
4. **Monitor**: Check CloudWatch logs for assignment activity
5. **Validate**: Verify XGBoost predictions work with auto-assigned data

## Benefits

- **Automated**: No manual mapping required
- **Consistent**: Same aircraft always gets same engine data
- **Scalable**: Supports hundreds of aircraft
- **Traceable**: Full audit trail of assignments
- **Demo-Ready**: Live dashboard can show real-time data immediately
