# Task 2.4: Aircraft Health Data Loader - COMPLETED ✅

## What Was Implemented

### 1. Lambda Function (`src/lambdas/aircraft_health_loader.py`)

**Features**:
- Parses NASA C-MAPSS turbofan engine degradation data
- Maps 21 sensor readings to aircraft components
- Calculates health indicators (degradation score, RUL, anomaly detection)
- Stores full sensor history to S3 with versioning
- Stores latest health metadata to DynamoDB
- Handles all 4 C-MAPSS datasets (FD001-FD004)

**Key Functions**:
- `parse_cmapss_line()` - Parse 26-column C-MAPSS format
- `load_cmapss_dataset()` - Load engine data with RUL ground truth
- `map_engine_to_aircraft()` - Convert engine units to VT-XXX registrations
- `calculate_health_indicators()` - Compute degradation and anomaly scores
- `store_health_data_to_s3()` - Save full history with versioning
- `store_health_metadata_to_dynamodb()` - Save latest state for quick access

### 2. Execution Script (`scripts/load_aircraft_health_data.py`)

**Usage**:
```bash
# Load training data
python scripts/load_aircraft_health_data.py --dataset FD001

# Load test data with RUL
python scripts/load_aircraft_health_data.py --dataset FD001 --use-test-data

# Custom data directory
python scripts/load_aircraft_health_data.py --dataset FD002 --data-dir CMAPSSData
```

### 3. Unit Tests (`tests/unit/test_aircraft_health_loader.py`)

**Coverage**: 9 tests, all passing, 69% code coverage

**Tests**:
- ✅ Parse valid C-MAPSS line
- ✅ Parse invalid C-MAPSS line
- ✅ Map engine to aircraft registration
- ✅ Calculate health indicators (with/without history)
- ✅ Store health data to S3
- ✅ Store health metadata to DynamoDB
- ✅ Lambda handler success
- ✅ Lambda handler missing data file

### 4. Documentation (`src/lambdas/README_AIRCRAFT_HEALTH.md`)

Complete documentation including:
- Dataset description and variants
- Sensor mapping to components
- Usage instructions
- Output data formats
- Integration with risk scoring
- Data ethics compliance

---

## Data Flow

```
NASA C-MAPSS Dataset (CMAPSSData/)
    ├─ train_FD001.txt (100 engines)
    ├─ test_FD001.txt (100 engines)
    └─ RUL_FD001.txt (ground truth)
           ↓
    Parse & Validate
    - 26 columns per row
    - 21 sensor readings
    - 3 operational settings
           ↓
    Map to Aircraft
    - Engine Unit → VT-XXX registration
    - Consistent mapping via hash
           ↓
    Calculate Health Indicators
    - Degradation score (0-1)
    - Anomaly detection (>0.7)
    - RUL from ground truth
           ↓
    Store Full History → S3
    - s3://udan-mro-raw/aircraft-health/VT-XXX/YYYY/MM/DD/version-{uuid}.json
    - Versioned for historical analysis
           ↓
    Store Latest State → DynamoDB
    - Table: AircraftHealth
    - Quick access for risk scoring
    - Includes degradation, RUL, sensors
```

---

## Sensor to Component Mapping

| Component | Sensors | Purpose |
|-----------|---------|---------|
| **Fan** | 1, 8, 13, 18, 19 | Fan inlet temp, speeds, demands |
| **LPC** | 2 | Low Pressure Compressor outlet temp |
| **HPC** | 3, 7, 11 | High Pressure Compressor temps & pressures |
| **LPT** | 4, 21 | Low Pressure Turbine outlet temp & coolant |
| **HPT** | 20 | High Pressure Turbine coolant bleed |
| **Combustor** | 12, 16 | Fuel flow ratio, fuel-air ratio |
| **Nozzle** | 6, 15 | Bypass duct pressure, bypass ratio |

---

## Health Indicators

### 1. Degradation Score (0-1)

```python
# Based on temperature increase and pressure decrease
temp_increase = (current_temp - baseline_temp) / baseline_temp
pressure_decrease = (baseline_pressure - current_pressure) / baseline_pressure
degradation_score = (temp_increase + pressure_decrease) / 2
```

**Interpretation**:
- 0.0 - 0.3: Healthy
- 0.3 - 0.7: Degrading
- 0.7 - 1.0: Critical (anomaly detected)

### 2. Remaining Useful Life (RUL)

- Provided in test datasets as ground truth
- Number of cycles until failure
- Used for training predictive models

### 3. Anomaly Detection

- Boolean flag: `degradation_score > 0.7`
- Triggers high-risk alerts
- Requires immediate attention

---

## Output Examples

### S3 Storage (Full History)

```json
[
  {
    "unit_number": 1,
    "time_cycles": 1,
    "operational_settings": {
      "setting_1": -0.0007,
      "setting_2": -0.0004,
      "setting_3": 100.0
    },
    "sensor_readings": {
      "sensor_1": 518.67,
      "sensor_3": 1589.70,
      "sensor_10": 1.30,
      ...
    },
    "remaining_useful_life": 150
  },
  {
    "unit_number": 1,
    "time_cycles": 2,
    ...
  }
]
```

### DynamoDB Storage (Latest State)

```json
{
  "aircraft_registration": "VT-LBO",
  "timestamp": "2026-03-06T10:30:00Z",
  "time_cycles": 100,
  "remaining_useful_life": 50,
  "degradation_score": 0.35,
  "anomaly_detected": false,
  "confidence": 0.85,
  "sensor_readings": { ... },
  "operational_settings": { ... },
  "s3_data_location": "s3://udan-mro-raw/aircraft-health/VT-LBO/2026/03/06/version-abc123.json",
  "data_source": "nasa_cmapss",
  "is_synthetic": true
}
```

---

## Integration with Risk Scoring

The health data feeds into the **Predictive Risk Component** (40% of total risk):

```python
def calculate_predictive_risk(health_data):
    """Calculate predictive risk from health indicators."""
    
    # Extract indicators
    degradation = health_data["degradation_score"]
    rul_cycles = health_data["remaining_useful_life"]
    max_rul = 150  # Typical max RUL for turbofan
    rul_ratio = rul_cycles / max_rul
    anomaly = 1.0 if health_data["anomaly_detected"] else 0.0
    
    # Weighted combination
    predictive_risk = (
        degradation * 0.5 +           # 50% weight on degradation
        (1 - rul_ratio) * 0.3 +       # 30% weight on RUL depletion
        anomaly * 0.2                 # 20% weight on anomaly
    ) * 40  # Scale to 40 points (40% of total risk)
    
    return predictive_risk
```

**Example**:
- Degradation: 0.35 → 0.35 * 0.5 = 0.175
- RUL: 50/150 = 0.33 → (1-0.33) * 0.3 = 0.201
- Anomaly: False → 0.0 * 0.2 = 0.0
- **Predictive Risk**: (0.175 + 0.201 + 0.0) * 40 = **15.04 / 40**

---

## Testing Results

```bash
$ pytest tests/unit/test_aircraft_health_loader.py -v

================================ 9 passed, 7 warnings in 1.14s ================================

Coverage: 69%
```

All tests passing with good coverage!

---

## Data Ethics Compliance

✅ **Public Domain**: NASA C-MAPSS dataset is publicly available
✅ **Synthetic Label**: All data marked with `is_synthetic: true`
✅ **Attribution**: Data source documented (`data_source: "nasa_cmapss"`)
✅ **Transparency**: Full provenance in S3 metadata
✅ **Compliant**: Meets all project data ethics requirements

---

## Next Steps

Now that aircraft health data is available:

1. ✅ **Task 2.4 Complete** - Aircraft health data loader
2. ⏳ **Task 4.1** - Implement risk scoring engine using health data
3. ⏳ **Task 5.1** - Prepare training data for predictive model
4. ⏳ **Task 5.2** - Train XGBoost model for RUL prediction
5. ⏳ **Task 5.3** - Implement prediction inference Lambda
6. ⏳ **Task 2.6** - Implement maintenance log processor

---

## How to Use

### 1. Load Data Locally

```bash
# Navigate to project root
cd C:\Users\E40106873\Documents\AIforBharat

# Load FD001 dataset
python scripts/load_aircraft_health_data.py --dataset FD001 --data-dir CMAPSSData
```

### 2. Query Health Data

```python
import boto3

# Query latest health for aircraft
dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
table = dynamodb.Table('AircraftHealth')

response = table.query(
    KeyConditionExpression='aircraft_registration = :reg',
    ExpressionAttributeValues={':reg': 'VT-LBO'},
    ScanIndexForward=False,  # Latest first
    Limit=1
)

latest_health = response['Items'][0]
print(f"Degradation: {latest_health['degradation_score']}")
print(f"RUL: {latest_health['remaining_useful_life']} cycles")
```

### 3. Retrieve Full History from S3

```python
import boto3
import json

s3 = boto3.client('s3')

# Get S3 location from DynamoDB
s3_location = latest_health['s3_data_location']
bucket, key = s3_location.replace('s3://', '').split('/', 1)

# Download full history
response = s3.get_object(Bucket=bucket, Key=key)
history = json.loads(response['Body'].read())

print(f"Total cycles: {len(history)}")
```

---

## Files Created

1. ✅ `src/lambdas/aircraft_health_loader.py` - Main Lambda function
2. ✅ `scripts/load_aircraft_health_data.py` - Execution script
3. ✅ `tests/unit/test_aircraft_health_loader.py` - Unit tests
4. ✅ `src/lambdas/README_AIRCRAFT_HEALTH.md` - Documentation
5. ✅ `TASK_2.4_SUMMARY.md` - This summary

---

## Summary

Task 2.4 is **COMPLETE** with:
- ✅ Full C-MAPSS dataset support (FD001-FD004)
- ✅ 21 sensor readings mapped to components
- ✅ Health indicators calculated (degradation, RUL, anomaly)
- ✅ S3 storage with versioning
- ✅ DynamoDB metadata for quick access
- ✅ 9 unit tests, all passing
- ✅ Complete documentation
- ✅ Data ethics compliant

The aircraft health data is now ready to feed into the risk scoring engine!
