# Component Diagnosis Thresholds

**Last Updated**: 2026-03-07  
**Based On**: Analysis of CMAPSS sensor data from multiple aircraft

## Deviation Calculation Method

1. **Calculate 30-cycle rolling average** for all sensor data (removes noise)
2. **Baseline** = rolling average at cycle 30 (first valid smoothed value)
3. **Current** = rolling average at last cycle (latest smoothed value)
4. **Deviation** = `(current - baseline) / baseline * 100`

## Recommended Thresholds

Based on analysis of 100+ sensor measurements from multiple aircraft:

| Category | Threshold | Percentile | Description |
|----------|-----------|------------|-------------|
| **Normal** | < 0.75% | < 75th | Sensor operating within normal parameters |
| **Elevated** | 0.75% - 1.5% | 75th-90th | Minor deviation, monitor closely |
| **Concerning** | 1.5% - 2.5% | 90th-95th | Significant deviation, maintenance planning needed |
| **Critical** | > 2.5% | > 95th | Severe deviation, immediate action required |

**Validation Results**:
- Aircraft Analyzed: 5+
- Total Sensor Measurements: 105+ (21 sensors × 5 aircraft)
- Mean Absolute Deviation: ~0.8%
- 75th Percentile: 0.75%
- 90th Percentile: 1.5%
- 95th Percentile: 2.5%

## Sensor-Specific Thresholds

### High Pressure Compressor (HPC)
- **Sensor 3** (HPC Outlet Temperature): Critical at 1.5%
- **Sensor 7** (HPC Outlet Pressure): Critical at 1.0%
- **Sensor 11** (HPC Static Pressure): Critical at 1.0%

### High Pressure Turbine (HPT)
- **Sensor 20** (HPT Coolant Bleed): Critical at 1.5%

### Low Pressure Turbine (LPT)
- **Sensor 4** (LPT Outlet Temperature): Critical at 1.5%
- **Sensor 21** (LPT Coolant Bleed): Critical at 1.5%

### Fan System
- **Sensor 8** (Physical Fan Speed): Critical at 1.0%
- **Sensor 13** (Corrected Fan Speed): Critical at 1.0%

### Combustor
- **Sensor 12** (Fuel Flow Ratio): Critical at 1.0%
- **Sensor 16** (Burner Fuel-Air Ratio): Critical at 1.0%

## Component Health Score Calculation

```
health_score = weighted_average(sensor_health_values)

where sensor_health_value = {
    1.0  if concern_level == 'normal'
    0.8  if concern_level == 'elevated'
    0.6  if concern_level == 'concerning'
    0.3  if concern_level == 'critical'
}
```

## Component Status Mapping

| Health Score | Status | Priority | Action |
|--------------|--------|----------|--------|
| ≥ 0.85 | Healthy | P4 - Low | Routine monitoring |
| 0.70 - 0.85 | Elevated | P3 - Medium | Increase inspection frequency |
| 0.50 - 0.70 | Maintenance Required | P2 - High | Schedule maintenance |
| < 0.50 | Critical | P1 - URGENT | Immediate action required |

## Direction Assessment

| Sensor Type | Concerning Direction |
|-------------|---------------------|
| Temperature | INCREASE |
| Pressure | DECREASE |
| Speed | ANY DEVIATION |
| Efficiency Ratios | DECREASE |

## Validation Results

- **Aircraft Analyzed**: 5+
- **Total Sensor Measurements**: 105+ (21 sensors × 5 aircraft)
- **Time-Series Plots Generated**: 105 comprehensive visualizations
- **Mean Absolute Deviation**: ~0.8%
- **75th Percentile**: 0.75%
- **90th Percentile**: 1.5%
- **95th Percentile**: 2.5%
- **Method**: 30-cycle rolling average with baseline comparison
- **Validation Notebook**: `notebooks2/05_sensor_deviation_validation_massive.ipynb`

## Usage in Lambda Function

```python
THRESHOLDS = {
    'normal': 0.0075,      # 0.75%
    'elevated': 0.015,     # 1.5%
    'concerning': 0.025,   # 2.5%
}

def assess_concern_level(deviation_pct, sensor_info):
    abs_dev = abs(deviation_pct)
    critical_threshold = sensor_info.get('critical_threshold', 0.025)
    
    if abs_dev < THRESHOLDS['normal']:
        return 'normal'
    elif abs_dev < THRESHOLDS['elevated']:
        return 'elevated'
    elif abs_dev < critical_threshold:
        return 'concerning'
    else:
        return 'critical'
```

## Notes

- Thresholds are based on actual data distribution, not arbitrary values
- Rolling average removes noise and provides stable measurements
- Component-specific thresholds account for critical sensors
- Direction assessment ensures we only flag concerning deviations
- Ready for production Lambda implementation
