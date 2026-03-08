# Sensor Concern Assessment Criteria

## Overview

This document explains exactly how we determine if a sensor shows signs of concern in the component-level diagnosis system.

## The Problem We're Solving

When analyzing engine sensor data, we need clear, objective criteria to answer:
- Is this sensor reading normal or concerning?
- How concerning is it?
- What action should we take?

## Our Solution: Transparent, Threshold-Based Assessment

### Step 1: Establish Baseline

**Baseline = First Reading (Cycle 1)**
- Represents the engine in a relatively healthy state
- All future readings compared against this baseline
- Example: HPC Temperature baseline = 1587°R

### Step 2: Calculate Deviation

```
deviation_pct = |current_value - baseline_value| / baseline_value
```

**Example:**
- Baseline: 1587°R
- Current: 1605°R
- Deviation: (1605 - 1587) / 1587 = +1.13%

### Step 3: Assess Direction

Not all deviations are bad. Direction matters:

| Sensor Type | Concerning Direction | Safe Direction |
|-------------|---------------------|----------------|
| Temperature | INCREASE | Decrease |
| Pressure | DECREASE | Increase |
| Speed | ANY DEVIATION | None |
| Efficiency Ratios | DECREASE | Increase |

**Example:**
- HPC Temperature increased by 1.13%
- Temperature increase = concerning direction ✓

### Step 4: Apply Thresholds

| Deviation | Concern Level | Action |
|-----------|--------------|--------|
| < 5% | Normal | Routine monitoring |
| 5-10% | Elevated | Increase inspections |
| 10-20% | Concerning | Schedule maintenance |
| > 20% | Critical | Immediate action |

**Special Case:** If deviation is in the SAFE direction, always = Normal

**Example:**
- HPC Temperature: +1.13% in concerning direction
- 1.13% > 1% component-specific threshold
- Assessment: **Elevated**

### Step 5: Convert to Health Score

Each concern level maps to a health value:

```
Normal      → 1.0 (100% healthy)
Elevated    → 0.8 (80% healthy)
Concerning  → 0.6 (60% healthy)
Critical    → 0.3 (30% healthy)
```

### Step 6: Calculate Component Health

```
component_health = weighted_average(sensor_health_values)
```

**Example: HPC with 3 sensors**
- Sensor 3 (temp): 0.8 (elevated) × 40% weight = 0.32
- Sensor 7 (pressure): 0.6 (concerning) × 40% weight = 0.24
- Sensor 11 (static pressure): 1.0 (normal) × 20% weight = 0.20
- **HPC Health = 0.32 + 0.24 + 0.20 = 0.76 (Elevated)**

## Component-Specific Thresholds

Some components are more sensitive than others:

| Component | Critical Threshold | Reason |
|-----------|-------------------|--------|
| HPC Temperature (S3) | 1.5% | Tight tolerance for compressor efficiency |
| HPC Pressure (S7) | 1.5% | Critical for engine performance |
| Fan Speed (S8, S13) | 10% | More tolerance for speed variations |
| Coolant Bleed (S20, S21) | 15% | Higher variation acceptable |

## Real-World Examples

### Example 1: Normal Sensor

**Sensor**: Fan Inlet Temperature (S1)
- Baseline: 518.67°R
- Current: 518.82°R
- Deviation: +0.03% (increase)
- Direction: Increase (concerning for temperature)
- Assessment: **Normal** (0.03% < 5% threshold)
- Reason: "Deviation negligible despite concerning direction"

### Example 2: Elevated Sensor

**Sensor**: HPC Outlet Temperature (S3)
- Baseline: 1587°R
- Current: 1605°R
- Deviation: +1.13% (increase)
- Direction: Increase (concerning for temperature)
- Assessment: **Elevated** (1.13% > 1.5% component threshold)
- Reason: "Temperature increase indicates HPC degradation"

### Example 3: Critical Sensor

**Sensor**: HPC Outlet Pressure (S7)
- Baseline: 552 psia
- Current: 538 psia
- Deviation: -2.54% (decrease)
- Direction: Decrease (concerning for pressure)
- Assessment: **Critical** (2.54% > 1.5% component threshold)
- Reason: "Pressure drop exceeds critical threshold"

### Example 4: Safe Direction (Always Normal)

**Sensor**: HPC Outlet Pressure (S7)
- Baseline: 552 psia
- Current: 560 psia
- Deviation: +1.45% (increase)
- Direction: Increase (SAFE for pressure)
- Assessment: **Normal** (deviation in safe direction)
- Reason: "Pressure increase is beneficial"

## ATA Maintenance Code Integration

Each component is mapped to standard ATA (Air Transport Association) chapter codes:

| Component | ATA Code | Description |
|-----------|----------|-------------|
| Fan System | 72-21 | Engine - Fan/Low Pressure Compressor |
| LPC | 72-31 | Engine - Compressor Section |
| HPC | 72-32 | Engine - High Pressure Compressor |
| Combustor | 72-41 | Engine - Combustion Section |
| HPT | 72-51 | Engine - Turbine Section (HPT) |
| LPT | 72-52 | Engine - Turbine Section (LPT) |
| Nozzle | 72-61 | Engine - Exhaust Section |

**Benefits:**
- Standardized maintenance documentation
- Integration with existing MRO systems
- Clear communication with maintenance teams
- Regulatory compliance

## Output Format

The notebook provides detailed sensor analysis:

```
🔴 sensor_3: HPC Outlet Temperature
   Current: 1605.00 °R
   Baseline: 1587.00 °R
   Deviation: 1.1% (increase)
   Concern Level: ELEVATED
   Reason: Temperature increase indicates HPC degradation

🟠 sensor_7: HPC Outlet Pressure
   Current: 538.00 psia
   Baseline: 552.00 psia
   Deviation: 2.5% (decrease)
   Concern Level: CRITICAL
   Reason: Pressure drop exceeds critical threshold

🟢 sensor_11: HPC Static Pressure
   Current: 543.00 psia
   Baseline: 542.00 psia
   Deviation: 0.2% (increase)
   Concern Level: NORMAL
   Reason: Deviation in safe direction
```

## Why This Approach Works

1. **Transparent**: Clear thresholds, no black box
2. **Objective**: Same criteria applied consistently
3. **Actionable**: Each level has clear next steps
4. **Flexible**: Component-specific thresholds for accuracy
5. **Explainable**: Every assessment includes reasoning
6. **Industry-Standard**: Uses ATA codes for integration

## Validation

To validate these criteria:

1. **Historical Data**: Compare assessments to actual maintenance records
2. **Expert Review**: Have maintenance engineers review flagged sensors
3. **False Positive Rate**: Track unnecessary inspections (target < 10%)
4. **Missed Failures**: Track failures not detected (target < 5%)
5. **Continuous Improvement**: Adjust thresholds based on real-world results

## Next Steps

1. **Provide ATA Codes**: Share your specific ATA maintenance codes
2. **Customize Thresholds**: Adjust based on your fleet's characteristics
3. **Integrate with MRO**: Connect to existing maintenance systems
4. **Track Performance**: Monitor accuracy and adjust criteria

---

**Document Version**: 1.0
**Last Updated**: 2026-03-07
**Status**: Ready for Review
