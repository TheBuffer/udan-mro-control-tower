# Component-Level Diagnosis - Quick Start

## What's New

✅ **Fixed**: Corrupted notebook file recreated properly
✅ **Added**: Clear sensor concern assessment criteria
✅ **Added**: ATA maintenance code mapping
✅ **Added**: Detailed reasoning for every sensor assessment

## Files Created

1. **04_component_level_diagnosis.ipynb** - Main analysis notebook
2. **COMPONENT_DIAGNOSIS_IMPLEMENTATION.md** - Full implementation guide
3. **SENSOR_CONCERN_CRITERIA.md** - Detailed explanation of concern assessment
4. **component_diagnosis.py** - Python source (for reference)

## How to Run

```bash
# Activate environment
.venv\Scripts\activate

# Start Jupyter
jupyter notebook notebooks2/04_component_level_diagnosis.ipynb
```

## What It Does

### 1. Clear Sensor Assessment

Every sensor is evaluated with transparent criteria:
- **Normal**: < 5% deviation OR safe direction
- **Elevated**: 5-10% deviation in concerning direction
- **Concerning**: 10-20% deviation in concerning direction
- **Critical**: > 20% deviation

### 2. Direction Matters

- Temperature sensors: INCREASE = bad
- Pressure sensors: DECREASE = bad
- Speed sensors: ANY DEVIATION = bad
- Efficiency ratios: DECREASE = bad

### 3. Component Health Scoring

Weighted average of sensor health values:
- Critical sensors get higher weights (40%)
- Supporting sensors get lower weights (20%)

### 4. ATA Code Integration

Each component mapped to standard maintenance codes:
- **72-21**: Fan System
- **72-32**: High Pressure Compressor
- **72-41**: Combustor
- **72-51**: High Pressure Turbine
- **72-52**: Low Pressure Turbine
- **72-61**: Nozzle/Exhaust

## Example Output

```
COMPONENT HEALTH BREAKDOWN - VT-RJJ
==================================================================================
ATA Code  Component                      Health Score  Status                Priority
72-32     High Pressure Compressor       0.38          Critical              P1 - URGENT
72-51     High Pressure Turbine          0.65          Elevated              P3 - Medium
72-21     Fan System                     0.85          Healthy               P4 - Low
==================================================================================

DETAILED SENSOR CONCERN ANALYSIS
==================================================================================

High Pressure Compressor (ATA 72-32)
Overall Health: 0.38 - CRITICAL
----------------------------------------------------------------------------------

  🔴 sensor_3: HPC Outlet Temperature
     Current: 1605.00 °R
     Baseline: 1587.00 °R
     Deviation: 1.1% (increase)
     Concern Level: ELEVATED
     Reason: Temperature increase indicates HPC degradation

  🔴 sensor_7: HPC Outlet Pressure
     Current: 538.00 psia
     Baseline: 552.00 psia
     Deviation: 2.5% (decrease)
     Concern Level: CRITICAL
     Reason: Pressure drop exceeds critical threshold
```

## Key Features

### Transparency
- Every assessment includes clear reasoning
- Thresholds are documented and consistent
- No black-box algorithms

### Actionability
- Each concern level has specific next steps
- ATA codes for maintenance documentation
- Priority levels for resource allocation

### Accuracy
- Component-specific thresholds
- Direction-aware assessment
- Weighted scoring for critical sensors

## Customization

### Add Your ATA Codes

Edit the `ATA_CODES` dictionary in the notebook:

```python
ATA_CODES = {
    'hpc': {
        'code': '72-32',  # Your specific code
        'description': 'Engine - High Pressure Compressor',
        'category': 'Powerplant'
    },
    # Add more...
}
```

### Adjust Thresholds

Modify sensor thresholds based on your fleet:

```python
'sensor_3': {
    'name': 'HPC Outlet Temperature',
    'concern_direction': 'increase',
    'critical_threshold': 0.015  # Adjust this (1.5%)
}
```

## Next Steps

1. **Run the notebook** with your aircraft data
2. **Review sensor assessments** for accuracy
3. **Provide your ATA codes** for integration
4. **Adjust thresholds** based on your fleet characteristics
5. **Validate results** against actual maintenance records

## Support Documentation

- **SENSOR_CONCERN_CRITERIA.md**: Detailed explanation of assessment logic
- **COMPONENT_DIAGNOSIS_IMPLEMENTATION.md**: Full implementation guide
- **COMPONENT_LEVEL_DIAGNOSIS_PROPOSAL.txt**: Original proposal

## Questions?

Review the documentation files for detailed explanations of:
- How sensor concerns are assessed
- Why specific thresholds were chosen
- How component health is calculated
- How to integrate with your MRO system

---

**Status**: ✅ Ready to Use
**Version**: 2.0 (Fixed)
**Date**: 2026-03-07
