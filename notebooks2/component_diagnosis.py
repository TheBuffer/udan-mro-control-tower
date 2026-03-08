# %% [markdown]
# # Component-Level Fault Diagnosis
# 
# This notebook identifies which specific engine components are degrading and provides:
# - Component health scores with clear criteria
# - ATA maintenance code mapping
# - Detailed sensor concern analysis
# - Targeted maintenance recommendations

# %%
import boto3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
from typing import Dict, List, Tuple
import json

sns.set_style('whitegrid')
plt.rcParams['figure.figsize'] = (14, 8)

# %%
# AWS Configuration
REGION = 'us-east-1'
AIRCRAFT_HEALTH_TABLE = 'UdanMRO-AircraftHealth'
S3_BUCKET = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'

dynamodb = boto3.resource('dynamodb', region_name=REGION)
s3 = boto3.client('s3', region_name=REGION)

# %% [markdown]
# ## 1. ATA Chapter Codes for Aircraft Maintenance
# 
# ATA (Air Transport Association) codes are industry-standard maintenance codes

# %%
# JASC Codes Reference (from JASC_Code.pdf page 12)
# Note: These codes are for reference only. Actual code assignment will be done by Bedrock AI
# based on component diagnosis. Multiple codes can be assigned per diagnosis.
JASC_CODES_REFERENCE = {
    '7200': 'ENGINE (TURBINE/TURBOPROP)',
    '7210': 'TURBINE ENGINE REDUCTION GEAR',
    '7220': 'TURBINE ENGINE AIR INLET SECTION',
    '7230': 'TURBINE ENGINE COMPRESSOR SECTION',
    '7240': 'TURBINE ENGINE COMBUSTION SECTION',
    '7250': 'TURBINE SECTION',
    '7260': 'TURBINE ENGINE ACCESSORY DRIVE',
    '7261': 'TURBINE ENGINE OIL SYSTEM',
    '7270': 'TURBINE ENGINE BYPASS SECTION',
    '7297': 'TURBINE ENGINE SYSTEM WIRING',
    '7300': 'ENGINE FUEL AND CONTROL',
    '7310': 'ENGINE FUEL DISTRIBUTION',
    '7311': 'ENGINE FUEL/OIL COOLER',
    '7312': 'FUEL HEATER',
    '7313': 'FUEL INJECTOR NOZZLE',
    '7314': 'ENGINE FUEL PUMP',
    '7320': 'FUEL CONTROLLING SYSTEM',
    '7321': 'FUEL CONTROL/TURBINE ENGINES',
    '7322': 'FUEL CONTROL/RECIPROCATING ENGINES',
    '7323': 'TURBINE GOVERNOR',
    '7324': 'FUEL DIVIDER',
    '7330': 'ENGINE FUEL INDICATING SYSTEM',
    '7331': 'FUEL FLOW INDICATING',
    '7332': 'FUEL PRESSURE INDICATING',
    '7333': 'FUEL FLOW SENSOR',
    '7334': 'FUEL PRESSURE SENSOR',
    '7397': 'ENGINE FUEL SYSTEM WIRING'
}

print("JASC Codes Reference (for Bedrock AI assignment):")
for code, description in list(JASC_CODES_REFERENCE.items())[:10]:
    print(f"  {code}: {description}")
print(f"  ... and {len(JASC_CODES_REFERENCE) - 10} more codes")

# %% [markdown]
# ## 2. Component-to-Sensor Mapping with Concern Criteria
# 
# ### How We Judge Sensor Concerns:
# 
# 1. **Baseline Comparison**: First reading = healthy engine state
# 2. **Deviation Calculation**: `deviation = |current - baseline| / baseline`
# 3. **Threshold-Based Assessment**:
#    - Normal: deviation < 5% (0.05)
#    - Elevated: deviation 5-10% (0.05-0.10)
#    - Concerning: deviation 10-20% (0.10-0.20)
#    - Critical: deviation > 20% (0.20+)
# 
# 4. **Direction Matters**:
#    - Temperature sensors: INCREASE = degradation
#    - Pressure sensors: DECREASE = degradation
#    - Speed sensors: DEVIATION (either way) = degradation
#    - Efficiency ratios: DECREASE = degradation

# %%
COMPONENT_SENSORS = {
    'fan': {
        'name': 'Fan System',
        'sensors': {
            'sensor_1': {
                'name': 'Fan Inlet Temperature',
                'unit': '°R',
                'concern_direction': 'increase',
                'normal_range': (518, 520),
                'critical_threshold': 0.02
            },
            'sensor_8': {
                'name': 'Physical Fan Speed',
                'unit': 'rpm',
                'concern_direction': 'deviation',
                'critical_threshold': 0.10
            },
            'sensor_13': {
                'name': 'Corrected Fan Speed',
                'unit': 'rpm',
                'concern_direction': 'deviation',
                'critical_threshold': 0.10
            }
        },
        'critical_sensors': ['sensor_8', 'sensor_13'],
        'weights': {'sensor_1': 0.2, 'sensor_8': 0.4, 'sensor_13': 0.4}
    },
    'hpc': {
        'name': 'High Pressure Compressor',
        'sensors': {
            'sensor_3': {
                'name': 'HPC Outlet Temperature',
                'unit': '°R',
                'concern_direction': 'increase',
                'normal_range': (1580, 1595),
                'critical_threshold': 0.015  # 1.5% is critical for HPC temp
            },
            'sensor_7': {
                'name': 'HPC Outlet Pressure',
                'unit': 'psia',
                'concern_direction': 'decrease',
                'normal_range': (548, 556),
                'critical_threshold': 0.01  # 1% is critical for HPC pressure
            },
            'sensor_11': {
                'name': 'HPC Static Pressure',
                'unit': 'psia',
                'concern_direction': 'decrease',
                'critical_threshold': 0.01  # 1% is critical
            }
        },
        'critical_sensors': ['sensor_3', 'sensor_7'],
        'weights': {'sensor_3': 0.4, 'sensor_7': 0.4, 'sensor_11': 0.2}
    },
    'combustor': {
        'name': 'Combustor',
        'sensors': {
            'sensor_12': {
                'name': 'Fuel Flow Ratio',
                'unit': 'pps/psi',
                'concern_direction': 'increase',
                'critical_threshold': 0.10
            },
            'sensor_16': {
                'name': 'Burner Fuel-Air Ratio',
                'unit': 'ratio',
                'concern_direction': 'deviation',
                'critical_threshold': 0.10
            }
        },
        'critical_sensors': ['sensor_12', 'sensor_16'],
        'weights': {'sensor_12': 0.5, 'sensor_16': 0.5}
    },
    'hpt': {
        'name': 'High Pressure Turbine',
        'sensors': {
            'sensor_20': {
                'name': 'HPT Coolant Bleed',
                'unit': 'lbm/s',
                'concern_direction': 'increase',
                'critical_threshold': 0.15
            }
        },
        'critical_sensors': ['sensor_20'],
        'weights': {'sensor_20': 1.0}
    },
    'lpt': {
        'name': 'Low Pressure Turbine',
        'sensors': {
            'sensor_4': {
                'name': 'LPT Outlet Temperature',
                'unit': '°R',
                'concern_direction': 'increase',
                'critical_threshold': 0.015
            },
            'sensor_21': {
                'name': 'LPT Coolant Bleed',
                'unit': 'lbm/s',
                'concern_direction': 'increase',
                'critical_threshold': 0.15
            }
        },
        'critical_sensors': ['sensor_4', 'sensor_21'],
        'weights': {'sensor_4': 0.6, 'sensor_21': 0.4}
    }
}

print("\nComponent-Sensor Mapping with Concern Criteria:")
for comp_id, comp_data in COMPONENT_SENSORS.items():
    print(f"\n{comp_data['name']}:")
    for sensor_id, sensor_info in comp_data['sensors'].items():
        print(f"  {sensor_id}: {sensor_info['name']}")
        print(f"    Concern: {sensor_info['concern_direction']}")
        print(f"    Critical threshold: {sensor_info['critical_threshold']*100}%")

# %% [markdown]
# ## 3. Sensor Concern Assessment Functions
# 
# Clear logic for determining if a sensor shows signs of concern
# 
# **REALISTIC THRESHOLDS FOR CMAPSS DATA:**
# - Normal: < 0.5% deviation OR deviation in safe direction
# - Elevated: 0.5-1% deviation in concerning direction  
# - Concerning: 1-2% deviation in concerning direction
# - Critical: > 2% deviation (or > component-specific threshold)

# %%
def assess_sensor_concern(current_value: float, baseline_value: float, 
                         sensor_info: Dict) -> Dict:
    """
    Assess if a sensor shows signs of concern based on clear criteria.
    
    Args:
        current_value: Current sensor reading
        baseline_value: Baseline (healthy) sensor reading
        sensor_info: Sensor configuration with concern criteria
    
    Returns:
        Dictionary with concern assessment
    """
    if baseline_value == 0:
        return {
            'deviation': 0.0,
            'deviation_pct': 0.0,
            'concern_level': 'unknown',
            'is_concerning': False,
            'reason': 'Baseline is zero'
        }
    
    # Calculate absolute deviation
    raw_deviation = current_value - baseline_value
    deviation_pct = abs(raw_deviation) / abs(baseline_value)
    
    # Determine if deviation is in concerning direction
    concern_direction = sensor_info.get('concern_direction', 'deviation')
    is_wrong_direction = False
    
    if concern_direction == 'increase':
        is_wrong_direction = raw_deviation > 0
    elif concern_direction == 'decrease':
        is_wrong_direction = raw_deviation < 0
    else:  # 'deviation' - any change is concerning
        is_wrong_direction = True
    
    # Assess concern level based on thresholds
    critical_threshold = sensor_info.get('critical_threshold', 0.15)
    
    if not is_wrong_direction:
        concern_level = 'normal'
        is_concerning = False
        reason = f"Deviation in safe direction"
    elif deviation_pct < 0.005:  # Changed from 0.05 to 0.005 (0.5%)
        concern_level = 'normal'
        is_concerning = False
        reason = f"Deviation {deviation_pct:.1%} < 0.5% threshold"
    elif deviation_pct < 0.01:  # Changed from 0.10 to 0.01 (1%)
        concern_level = 'elevated'
        is_concerning = True
        reason = f"Deviation {deviation_pct:.1%} in concerning direction"
    elif deviation_pct < critical_threshold:
        concern_level = 'concerning'
        is_concerning = True
        reason = f"Deviation {deviation_pct:.1%} approaching critical"
    else:
        concern_level = 'critical'
        is_concerning = True
        reason = f"Deviation {deviation_pct:.1%} exceeds critical threshold"
    
    return {
        'current': current_value,
        'baseline': baseline_value,
        'raw_deviation': raw_deviation,
        'deviation_pct': deviation_pct,
        'concern_direction': concern_direction,
        'is_wrong_direction': is_wrong_direction,
        'concern_level': concern_level,
        'is_concerning': is_concerning,
        'reason': reason
    }


def calculate_component_health(sensor_readings: Dict[str, float],
                              baseline_readings: Dict[str, float],
                              component_id: str) -> Dict:
    """
    Calculate health score for a specific component with detailed sensor analysis.
    """
    component = COMPONENT_SENSORS[component_id]
    sensor_assessments = {}
    weighted_scores = []
    
    for sensor_id, sensor_info in component['sensors'].items():
        if sensor_id in sensor_readings and sensor_id in baseline_readings:
            assessment = assess_sensor_concern(
                sensor_readings[sensor_id],
                baseline_readings[sensor_id],
                sensor_info
            )
            assessment['sensor_name'] = sensor_info['name']
            assessment['unit'] = sensor_info.get('unit', '')
            sensor_assessments[sensor_id] = assessment
            
            # Convert concern level to health score
            concern_to_health = {
                'normal': 1.0,
                'elevated': 0.8,
                'concerning': 0.6,
                'critical': 0.3,
                'unknown': 0.9
            }
            sensor_health = concern_to_health.get(assessment['concern_level'], 0.5)
            
            # Apply weight
            weight = component['weights'].get(sensor_id, 1.0 / len(component['sensors']))
            weighted_scores.append(sensor_health * weight)
    
    # Calculate overall component health
    health_score = sum(weighted_scores) / sum(component['weights'].values()) if weighted_scores else 1.0
    
    # Determine status
    if health_score >= 0.85:
        status = 'healthy'
        priority = 'P4 - Low'
    elif health_score >= 0.7:
        status = 'elevated'
        priority = 'P3 - Medium'
    elif health_score >= 0.5:
        status = 'maintenance_required'
        priority = 'P2 - High'
    else:
        status = 'critical'
        priority = 'P1 - URGENT'
    
    return {
        'component_id': component_id,
        'component_name': component['name'],
        'health_score': health_score,
        'status': status,
        'priority': priority,
        'sensor_assessments': sensor_assessments
    }

print("Sensor concern assessment functions defined.")
print("\nConcern Level Criteria (REALISTIC THRESHOLDS FOR CMAPSS DATA):")
print("  Normal: < 0.5% deviation OR safe direction")
print("  Elevated: 0.5-1% deviation in concerning direction")
print("  Concerning: 1-2% deviation in concerning direction")
print("  Critical: > 2% deviation (or > component-specific threshold)")

# %% [markdown]
# ## 4. Load Aircraft Data

# %%
# Load aircraft health metadata
health_table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
response = health_table.scan()
aircraft_health = response['Items']

df_health = pd.DataFrame(aircraft_health)
print(f"Loaded {len(df_health)} aircraft health records")
df_health.head()

# %%
# Select aircraft for analysis
df_health['degradation_score'] = pd.to_numeric(df_health.get('degradation_score', 0), errors='coerce')
sample_aircraft = df_health.nlargest(1, 'degradation_score').iloc[0]

print(f"Analyzing: {sample_aircraft['aircraft_registration']}")
print(f"Overall Degradation: {sample_aircraft.get('degradation_score', 'N/A')}")

# %%
# Load detailed sensor data from S3
# Since DynamoDB doesn't have s3_data_location yet, we'll list S3 files for this aircraft
aircraft_reg = sample_aircraft['aircraft_registration']
s3_prefix = f"aircraft-health/{aircraft_reg}/"

print(f"Looking for sensor data in S3: {s3_prefix}")

try:
    # List all files for this aircraft
    s3_response = s3.list_objects_v2(Bucket=S3_BUCKET, Prefix=s3_prefix)
    
    if 'Contents' in s3_response and len(s3_response['Contents']) > 0:
        # Get the most recent file
        s3_files = sorted(s3_response['Contents'], key=lambda x: x['LastModified'], reverse=True)
        s3_key = s3_files[0]['Key']
        
        print(f"Found sensor data: {s3_key}")
        
        # Load sensor data from S3
        obj = s3.get_object(Bucket=S3_BUCKET, Key=s3_key)
        sensor_data = json.loads(obj['Body'].read())
        df_sensors = pd.DataFrame(sensor_data)
        
        # Extract sensor readings
        for i in range(1, 22):
            col_name = f'sensor_{i}'
            df_sensors[col_name] = df_sensors['sensor_readings'].apply(
                lambda x: float(x.get(col_name, 0)) if isinstance(x, dict) else 0
            )
        
        print(f"\nLoaded {len(df_sensors)} sensor readings")
        print(f"Time cycles: {df_sensors['time_cycles'].min()} to {df_sensors['time_cycles'].max()}")
        
        # Check if data shows degradation
        if len(df_sensors) > 1:
            # Calculate change in key sensors
            key_sensors = ['sensor_3', 'sensor_7', 'sensor_11']
            changes = []
            for sensor in key_sensors:
                if sensor in df_sensors.columns:
                    change = abs(df_sensors[sensor].iloc[-1] - df_sensors[sensor].iloc[0])
                    pct_change = (change / df_sensors[sensor].iloc[0]) * 100 if df_sensors[sensor].iloc[0] != 0 else 0
                    changes.append(pct_change)
            
            avg_change = np.mean(changes) if changes else 0
            print(f"Average sensor change: {avg_change:.2f}%")
            
            if avg_change < 0.1:
                print("\n⚠️  WARNING: Sensor data shows minimal variation (<0.1%)")
                print("This may indicate:")
                print("  - Aircraft is very early in its lifecycle")
                print("  - Data is from a healthy engine with no degradation yet")
                print("  - Same snapshot repeated multiple times")
                print("\nFor better component diagnosis, select an aircraft with more flight cycles.")
    else:
        print(f"No sensor data found in S3 for {aircraft_reg}")
        df_sensors = pd.DataFrame()
        
except Exception as e:
    print(f"Error loading sensor data from S3: {e}")
    df_sensors = pd.DataFrame()

# %% [markdown]
# ## 5. Sensor Time-Series Visualization
# 
# Visualize sensor trends over time to identify degradation patterns.
# Uses 30-cycle rolling average to remove noise.

# %%
if not df_sensors.empty and len(df_sensors) > 1:
    # Plot key sensors over time with rolling averages
    key_sensors = ['sensor_3', 'sensor_7', 'sensor_11', 'sensor_12']
    sensor_names = ['HPC Outlet Temp (S3)', 'HPC Outlet Pressure (S7)', 
                    'HPC Static Pressure (S11)', 'Fuel Flow Ratio (S12)']
    
    # Calculate 30-cycle rolling average for smoothing
    window_size = min(30, len(df_sensors) // 3)  # Adaptive window size
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()
    
    for idx, (sensor, name) in enumerate(zip(key_sensors, sensor_names)):
        if sensor in df_sensors.columns:
            # Plot raw sensor values (light gray)
            axes[idx].plot(df_sensors['time_cycles'], df_sensors[sensor], 
                          linewidth=1, color='#bdc3c7', alpha=0.5, label='Raw Data')
            
            # Calculate and plot rolling average (blue - THIS IS WHAT WE USE)
            if len(df_sensors) >= window_size:
                rolling_avg = df_sensors[sensor].rolling(window=window_size, center=False, min_periods=1).mean()
                axes[idx].plot(df_sensors['time_cycles'], rolling_avg, 
                              linewidth=2.5, color='#3498db', 
                              label=f'{window_size}-Cycle Rolling Avg (USED)')
                
                # Baseline from rolling average (green line)
                baseline_idx = window_size - 1 if len(rolling_avg) >= window_size else 0
                baseline = rolling_avg.iloc[baseline_idx]
                axes[idx].axhline(baseline, color='green', linestyle='--', 
                                linewidth=1.5, alpha=0.7, label=f'Baseline: {baseline:.2f}')
                
                # Current from rolling average (red line)
                current = rolling_avg.iloc[-1]
                deviation_pct = ((current - baseline) / baseline * 100) if baseline != 0 else 0
                axes[idx].axhline(current, color='red', linestyle='--', 
                                linewidth=1.5, alpha=0.7, 
                                label=f'Current: {current:.2f} ({deviation_pct:+.2f}%)')
            
            axes[idx].set_title(f'{name}', fontsize=12, fontweight='bold')
            axes[idx].set_xlabel('Time Cycles (Flights)')
            axes[idx].set_ylabel('Sensor Value')
            axes[idx].legend(loc='best', fontsize=8)
            axes[idx].grid(True, alpha=0.3)
    
    plt.suptitle(f'Key Sensor Trends Over Time - {aircraft_reg}', 
                 fontsize=14, fontweight='bold', y=1.00)
    plt.tight_layout()
    plt.show()
    
    print("\nSensor Deviation Summary (from Rolling Average Data):")
    print("="*70)
    for sensor, name in zip(key_sensors, sensor_names):
        if sensor in df_sensors.columns and len(df_sensors) >= window_size:
            rolling_avg = df_sensors[sensor].rolling(window=window_size, center=False, min_periods=1).mean()
            baseline_idx = window_size - 1 if len(rolling_avg) >= window_size else 0
            baseline = rolling_avg.iloc[baseline_idx]
            current = rolling_avg.iloc[-1]
            deviation_pct = ((current - baseline) / baseline * 100) if baseline != 0 else 0
            print(f"{name:30s}: {baseline:8.2f} → {current:8.2f} ({deviation_pct:+6.2f}%)")
    print("="*70)

# %% [markdown]
# ## 6. Calculate Component Health with Detailed Sensor Analysis

# %%
if not df_sensors.empty:
    # STEP 1: Calculate 30-cycle rolling average for ALL sensor data to remove noise
    window_size = min(30, max(10, len(df_sensors) // 10))  # Adaptive window: 10-30 cycles
    
    print(f"STEP 1: Calculating {window_size}-cycle rolling average to remove noise")
    
    # Create smoothed dataframe with rolling averages
    df_smoothed = df_sensors.copy()
    for i in range(1, 22):
        sensor_col = f'sensor_{i}'
        if sensor_col in df_sensors.columns:
            df_smoothed[sensor_col] = df_sensors[sensor_col].rolling(
                window=window_size, 
                center=False, 
                min_periods=1
            ).mean()
    
    print(f"STEP 2: Extracting baseline and current from SMOOTHED data\n")
    
    # STEP 2: Extract baseline and current from the SMOOTHED data
    # Baseline = first valid rolling average (at index window_size-1)
    baseline_idx = window_size - 1 if len(df_smoothed) >= window_size else 0
    baseline_readings = {f'sensor_{i}': df_smoothed.iloc[baseline_idx][f'sensor_{i}'] 
                        for i in range(1, 22) if f'sensor_{i}' in df_smoothed.columns}
    
    # Current = last rolling average
    current_readings = {f'sensor_{i}': df_smoothed.iloc[-1][f'sensor_{i}'] 
                       for i in range(1, 22) if f'sensor_{i}' in df_smoothed.columns}
    
    print(f"Baseline from smoothed data at cycle {df_smoothed.iloc[baseline_idx]['time_cycles']}")
    print(f"Current from smoothed data at cycle {df_smoothed.iloc[-1]['time_cycles']}")
    print()
    
    # STEP 3: Calculate component health using smoothed baseline and current
    component_health = {}
    for comp_id in COMPONENT_SENSORS.keys():
        component_health[comp_id] = calculate_component_health(
            current_readings, baseline_readings, comp_id
        )
    
    print("✓ Component health analysis complete (using rolling average data)")

# %% [markdown]
# ## 7. Component Health Summary with JASC Codes

# %%
if not df_sensors.empty:
    summary_data = []
    for comp_id, health in component_health.items():
        summary_data.append({
            'Component': health['component_name'],
            'Health Score': f"{health['health_score']:.2f}",
            'Status': health['status'].replace('_', ' ').title(),
            'Priority': health['priority']
        })
    
    df_summary = pd.DataFrame(summary_data)
    df_summary = df_summary.sort_values('Health Score')
    
    print("\n" + "="*90)
    print(f"COMPONENT HEALTH BREAKDOWN - {sample_aircraft['aircraft_registration']}")
    print("="*90)
    print(df_summary.to_string(index=False))
    print("="*90)
    print("\nNote: JASC codes will be assigned by Bedrock AI based on this diagnosis")

# %% [markdown]
# ## 8. Detailed Sensor Concern Analysis

# %%
if not df_sensors.empty:
    print("\n" + "="*90)
    print("DETAILED SENSOR CONCERN ANALYSIS")
    print("="*90)
    
    for comp_id, health in component_health.items():
        print(f"\n{health['component_name']}")
        print(f"Overall Health: {health['health_score']:.2f} - {health['status'].upper()}")
        print("-" * 90)
        
        for sensor_id, assessment in health['sensor_assessments'].items():
            icon = "🔴" if assessment['concern_level'] == 'critical' else \
                   "🟠" if assessment['concern_level'] == 'concerning' else \
                   "🟡" if assessment['concern_level'] == 'elevated' else "🟢"
            
            print(f"\n  {icon} {sensor_id}: {assessment['sensor_name']}")
            print(f"     Current: {assessment['current']:.2f} {assessment['unit']}")
            print(f"     Baseline: {assessment['baseline']:.2f} {assessment['unit']}")
            print(f"     Deviation: {assessment['deviation_pct']:.1%} ({assessment['concern_direction']})")
            print(f"     Concern Level: {assessment['concern_level'].upper()}")
            print(f"     Reason: {assessment['reason']}")
    
    print("\n" + "="*90)

# %% [markdown]
# ## 9. Visualization: Component Health Bar Chart

# %%
if not df_sensors.empty:
    sorted_components = sorted(component_health.items(), key=lambda x: x[1]['health_score'])
    
    comp_names = [c[1]['component_name'] for c in sorted_components]
    health_scores = [c[1]['health_score'] for c in sorted_components]
    statuses = [c[1]['status'] for c in sorted_components]
    
    color_map = {
        'healthy': '#2ecc71',
        'elevated': '#f39c12',
        'maintenance_required': '#e67e22',
        'critical': '#e74c3c'
    }
    colors = [color_map.get(s, '#95a5a6') for s in statuses]
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.barh(comp_names, health_scores, color=colors, edgecolor='black', linewidth=1.5)
    
    ax.axvline(0.85, color='green', linestyle='--', linewidth=2, label='Healthy (0.85)', alpha=0.7)
    ax.axvline(0.7, color='orange', linestyle='--', linewidth=2, label='Maintenance (0.7)', alpha=0.7)
    ax.axvline(0.5, color='red', linestyle='--', linewidth=2, label='Critical (0.5)', alpha=0.7)
    
    for i, (bar, score) in enumerate(zip(bars, health_scores)):
        ax.text(score + 0.02, i, f'{score:.2f}', va='center', fontweight='bold')
    
    ax.set_xlabel('Health Score', fontsize=12, fontweight='bold')
    ax.set_ylabel('Component', fontsize=12, fontweight='bold')
    ax.set_title(f'Component Health Scores - {sample_aircraft["aircraft_registration"]}', 
                 fontsize=14, fontweight='bold')
    ax.set_xlim(0, 1.1)
    ax.legend(loc='lower right')
    ax.grid(True, alpha=0.3, axis='x')
    
    plt.tight_layout()
    plt.show()

print("\nComponent diagnosis complete!")
print("JASC codes will be assigned by Bedrock AI based on this analysis.")
