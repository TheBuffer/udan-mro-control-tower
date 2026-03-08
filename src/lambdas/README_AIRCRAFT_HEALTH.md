# Aircraft Health Data Loader

## Overview

Lambda function that loads NASA C-MAPSS turbofan engine degradation data and maps it to aircraft health indicators for the UDAN MRO Control Tower system.

## What It Does

1. **Loads C-MAPSS Dataset**: Parses NASA turbofan engine sensor data
2. **Maps to Aircraft**: Converts engine units to aircraft registrations (VT-XXX)
3. **Calculates Health Indicators**: Computes degradation scores and RUL
4. **Stores to S3**: Saves full sensor history with versioning
5. **Stores to DynamoDB**: Saves latest health metadata for quick access

## NASA C-MAPSS Dataset

### About the Dataset

- **Source**: NASA Prognostics Data Repository
- **Content**: Turbofan engine run-to-failure simulation data
- **Sensors**: 21 sensor measurements per cycle
- **Purpose**: Predictive maintenance and RUL estimation

### Dataset Variants

| Dataset | Engines (Train/Test) | Conditions | Fault Modes |
|---------|---------------------|------------|-------------|
| FD001   | 100 / 100           | 1 (Sea Level) | 1 (HPC Degradation) |
| FD002   | 260 / 259           | 6 (Multiple) | 1 (HPC Degradation) |
| FD003   | 100 / 100           | 1 (Sea Level) | 2 (HPC + Fan) |
| FD004   | 248 / 249           | 6 (Multiple) | 2 (HPC + Fan) |

### Data Format

Each row contains 26 columns:
```
[unit_number] [time_cycles] [op_setting_1] [op_setting_2] [op_setting_3] [sensor_1] ... [sensor_21]
```

### Sensor Mapping

| Sensor | Description | Component |
|--------|-------------|-----------|
| sensor_1 | Total temperature at fan inlet (°R) | Fan |
| sensor_2 | Total temperature at LPC outlet (°R) | LPC |
| sensor_3 | Total temperature at HPC outlet (°R) | HPC |
| sensor_4 | Total temperature at LPT outlet (°R) | LPT |
| sensor_5 | Pressure at fan inlet (psia) | Fan |
| sensor_6 | Total pressure in bypass-duct (psia) | Nozzle |
| sensor_7 | Total pressure at HPC outlet (psia) | HPC |
| sensor_8 | Physical fan speed (rpm) | Fan |
| sensor_9 | Physical core speed (rpm) | Core |
| sensor_10 | Engine pressure ratio (P50/P2) | Engine |
| sensor_11 | Static pressure at HPC outlet (psia) | HPC |
| sensor_12 | Ratio of fuel flow to Ps30 (pps/psi) | Combustor |
| sensor_13 | Corrected fan speed (rpm) | Fan |
| sensor_14 | Corrected core speed (rpm) | Core |
| sensor_15 | Bypass Ratio | Nozzle |
| sensor_16 | Burner fuel-air ratio | Combustor |
| sensor_17 | Bleed Enthalpy | Bleed |
| sensor_18 | Demanded fan speed (rpm) | Fan |
| sensor_19 | Demanded corrected fan speed (rpm) | Fan |
| sensor_20 | HPT coolant bleed (lbm/s) | HPT |
| sensor_21 | LPT coolant bleed (lbm/s) | LPT |

## Usage

### Local Execution

```bash
# Load FD001 dataset (training data)
python scripts/load_aircraft_health_data.py --dataset FD001

# Load FD001 dataset (test data with RUL)
python scripts/load_aircraft_health_data.py --dataset FD001 --use-test-data

# Specify custom data directory
python scripts/load_aircraft_health_data.py --dataset FD002 --data-dir /path/to/CMAPSSData
```

### Lambda Invocation

```python
import boto3

lambda_client = boto3.client('lambda')

response = lambda_client.invoke(
    FunctionName='aircraft-health-loader',
    InvocationType='RequestResponse',
    Payload=json.dumps({
        "dataset": "FD001",
        "data_file": "/tmp/test_FD001.txt",
        "rul_file": "/tmp/RUL_FD001.txt"
    })
)
```

## Output Data

### S3 Storage

**Location**: `s3://udan-mro-raw/aircraft-health/{aircraft_registration}/{YYYY}/{MM}/{DD}/version-{uuid}.json`

**Content**: Full sensor history for the aircraft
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
      "sensor_2": 641.82,
      ...
      "sensor_21": 23.4190
    },
    "remaining_useful_life": 150
  },
  ...
]
```

### DynamoDB Storage

**Table**: `AircraftHealth`
**Primary Key**: `aircraft_registration` (HASH), `timestamp` (RANGE)

**Item Structure**:
```json
{
  "aircraft_registration": "VT-LBO",
  "timestamp": "2026-03-06T10:30:00Z",
  "time_cycles": 100,
  "remaining_useful_life": 50,
  "degradation_score": 0.35,
  "anomaly_detected": false,
  "confidence": 0.85,
  "sensor_readings": {
    "sensor_1": 518.67,
    ...
  },
  "operational_settings": {
    "setting_1": -0.0007,
    ...
  },
  "s3_data_location": "s3://bucket/key",
  "data_source": "nasa_cmapss",
  "is_synthetic": true
}
```

## Health Indicators

### Degradation Score (0-1)

Calculated based on:
- **Temperature increase**: Higher HPC outlet temperature indicates degradation
- **Pressure ratio decrease**: Lower engine pressure ratio indicates degradation

```python
degradation_score = (temp_increase + pressure_decrease) / 2
```

### Anomaly Detection

Flags aircraft with degradation_score > 0.7 as having detected anomalies.

### Remaining Useful Life (RUL)

- Provided in test datasets as ground truth
- Represents number of cycles until failure
- Used for training predictive maintenance models

## Integration with Risk Scoring

The health data feeds into the risk scoring engine:

```python
# Predictive Risk Component (40% of total risk)
predictive_risk = (
    degradation_score * 0.5 +           # 50% weight
    (1 - rul_ratio) * 0.3 +             # 30% weight
    anomaly_detected * 0.2              # 20% weight
) * 40
```

## Component Mapping

Sensors are grouped by aircraft component for targeted analysis:

```python
COMPONENT_SENSORS = {
    "fan": ["sensor_1", "sensor_8", "sensor_13", "sensor_18", "sensor_19"],
    "lpc": ["sensor_2"],
    "hpc": ["sensor_3", "sensor_7", "sensor_11"],
    "lpt": ["sensor_4", "sensor_21"],
    "hpt": ["sensor_20"],
    "combustor": ["sensor_12", "sensor_16"],
    "nozzle": ["sensor_6", "sensor_15"]
}
```

## Testing

```bash
# Run unit tests
pytest tests/unit/test_aircraft_health_loader.py -v

# Test with coverage
pytest tests/unit/test_aircraft_health_loader.py --cov=src.lambdas.aircraft_health_loader
```

## Data Ethics

- ✅ **Public Domain**: NASA C-MAPSS dataset is publicly available
- ✅ **Synthetic**: All data is clearly labeled as synthetic (`is_synthetic: true`)
- ✅ **Attribution**: Data source documented in all outputs
- ✅ **Compliant**: Meets project data ethics requirements

## Next Steps

1. ✅ Aircraft health data loader implemented
2. ⏳ Train XGBoost model for RUL prediction (Task 5.2)
3. ⏳ Implement predictive maintenance inference (Task 5.3)
4. ⏳ Integrate with risk scoring engine (Task 4.1)
5. ⏳ Create maintenance log processor (Task 2.6)

## References

- NASA C-MAPSS Dataset: https://data.nasa.gov/Aerospace/CMAPSS-Jet-Engine-Simulated-Data/ff5v-kuh6
- Paper: Saxena et al., "Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation", PHM08
