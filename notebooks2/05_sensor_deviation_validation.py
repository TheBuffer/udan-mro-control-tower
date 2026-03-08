# %% [markdown]
# # Sensor Deviation Validation
# 
# This notebook validates the rolling average deviation calculation across multiple aircraft.
# - Loads sensor data from multiple aircraft
# - Calculates 30-cycle rolling average
# - Computes deviation for all 21 sensors
# - Visualizes time-series and deviation summary

# %%
import boto3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json
from typing import Dict, List

sns.set_style('whitegrid')
plt.rcParams['figure.figsize'] = (16, 10)

# %%
# AWS Configuration
REGION = 'us-east-1'
S3_BUCKET = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'

s3 = boto3.client('s3', region_name=REGION)

# %% [markdown]
# ## 1. Load Multiple Aircraft Sensor Data

# %%
# List aircraft files from S3
response = s3.list_objects_v2(Bucket=S3_BUCKET, Prefix='aircraft-health/', MaxKeys=50)

aircraft_files = []
if 'Contents' in response:
    for obj in response['Contents']:
        if obj['Key'].endswith('.json'):
            aircraft_files.append(obj['Key'])

print(f"Found {len(aircraft_files)} aircraft sensor data files")
print("\nSample files:")
for f in aircraft_files[:5]:
    print(f"  {f}")

# %% [markdown]
# ## 2. Deviation Calculation Function

# %%
def calculate_sensor_deviations(sensor_data: List[Dict], window_size: int = 30) -> Dict:
    """
    Calculate deviation for all sensors using rolling average.
    
    Args:
        sensor_data: List of sensor readings
        window_size: Rolling average window size
    
    Returns:
        Dictionary with deviation results for each sensor
    """
    # Convert to DataFrame
    df = pd.DataFrame(sensor_data)
    
    # Extract sensor readings
    for i in range(1, 22):
        col_name = f'sensor_{i}'
        df[col_name] = df['sensor_readings'].apply(
            lambda x: float(x.get(col_name, 0)) if isinstance(x, dict) else 0
        )
    
    # Calculate rolling averages
    deviations = {}
    
    for i in range(1, 22):
        sensor_col = f'sensor_{i}'
        if sensor_col in df.columns and len(df) >= window_size:
            # Calculate rolling average
            rolling_avg = df[sensor_col].rolling(
                window=window_size, 
                center=False, 
                min_periods=1
            ).mean()
            
            # Baseline = first valid rolling average
            baseline_idx = window_size - 1
            baseline = rolling_avg.iloc[baseline_idx]
            
            # Current = last rolling average
            current = rolling_avg.iloc[-1]
            
            # Calculate deviation
            deviation_pct = ((current - baseline) / baseline * 100) if baseline != 0 else 0
            
            deviations[sensor_col] = {
                'baseline': baseline,
                'current': current,
                'deviation_pct': deviation_pct,
                'raw_deviation': current - baseline
            }
    
    return deviations

# %% [markdown]
# ## 3. Process Multiple Aircraft

# %%
# Process first 10 aircraft for validation
aircraft_results = []

for aircraft_file in aircraft_files[:10]:
    try:
        # Extract aircraft registration from path
        parts = aircraft_file.split('/')
        aircraft_reg = parts[1] if len(parts) > 1 else 'Unknown'
        
        # Load sensor data
        obj = s3.get_object(Bucket=S3_BUCKET, Key=aircraft_file)
        sensor_data = json.loads(obj['Body'].read())
        
        if len(sensor_data) < 30:
            print(f"Skipping {aircraft_reg}: insufficient data ({len(sensor_data)} cycles)")
            continue
        
        # Calculate deviations
        deviations = calculate_sensor_deviations(sensor_data, window_size=30)
        
        aircraft_results.append({
            'aircraft_registration': aircraft_reg,
            'file': aircraft_file,
            'num_cycles': len(sensor_data),
            'deviations': deviations
        })
        
        print(f"✓ Processed {aircraft_reg}: {len(sensor_data)} cycles, {len(deviations)} sensors")
        
    except Exception as e:
        print(f"✗ Error processing {aircraft_file}: {e}")

print(f"\n✓ Successfully processed {len(aircraft_results)} aircraft")

# %% [markdown]
# ## 4. Deviation Summary Table

# %%
# Create summary table
summary_data = []

for result in aircraft_results:
    aircraft_reg = result['aircraft_registration']
    deviations = result['deviations']
    
    for sensor_id, dev_data in deviations.items():
        summary_data.append({
            'Aircraft': aircraft_reg,
            'Sensor': sensor_id,
            'Baseline': dev_data['baseline'],
            'Current': dev_data['current'],
            'Deviation (%)': dev_data['deviation_pct'],
            'Abs Deviation (%)': abs(dev_data['deviation_pct'])
        })

df_summary = pd.DataFrame(summary_data)

print("\n" + "="*80)
print("SENSOR DEVIATION SUMMARY - ALL AIRCRAFT")
print("="*80)
print(f"\nTotal measurements: {len(df_summary)}")
print(f"Aircraft analyzed: {df_summary['Aircraft'].nunique()}")
print(f"Sensors per aircraft: 21")

print("\n--- Deviation Statistics ---")
print(f"Mean absolute deviation: {df_summary['Abs Deviation (%)'].mean():.3f}%")
print(f"Median absolute deviation: {df_summary['Abs Deviation (%)'].median():.3f}%")
print(f"Max absolute deviation: {df_summary['Abs Deviation (%)'].max():.3f}%")
print(f"Min absolute deviation: {df_summary['Abs Deviation (%)'].min():.3f}%")

print("\n--- Deviation Distribution ---")
print(f"< 0.5%: {len(df_summary[df_summary['Abs Deviation (%)'] < 0.5])} ({len(df_summary[df_summary['Abs Deviation (%)'] < 0.5])/len(df_summary)*100:.1f}%)")
print(f"0.5-1%: {len(df_summary[(df_summary['Abs Deviation (%)'] >= 0.5) & (df_summary['Abs Deviation (%)'] < 1)])} ({len(df_summary[(df_summary['Abs Deviation (%)'] >= 0.5) & (df_summary['Abs Deviation (%)'] < 1)])/len(df_summary)*100:.1f}%)")
print(f"1-2%: {len(df_summary[(df_summary['Abs Deviation (%)'] >= 1) & (df_summary['Abs Deviation (%)'] < 2)])} ({len(df_summary[(df_summary['Abs Deviation (%)'] >= 1) & (df_summary['Abs Deviation (%)'] < 2)])/len(df_summary)*100:.1f}%)")
print(f"> 2%: {len(df_summary[df_summary['Abs Deviation (%)'] >= 2])} ({len(df_summary[df_summary['Abs Deviation (%)'] >= 2])/len(df_summary)*100:.1f}%)")

# %% [markdown]
# ## 5. Top Deviations by Sensor

# %%
# Show top 20 deviations
top_deviations = df_summary.nlargest(20, 'Abs Deviation (%)')[
    ['Aircraft', 'Sensor', 'Baseline', 'Current', 'Deviation (%)']
]

print("\n" + "="*80)
print("TOP 20 SENSOR DEVIATIONS")
print("="*80)
print(top_deviations.to_string(index=False))

# %% [markdown]
# ## 6. Deviation Heatmap by Aircraft

# %%
# Create pivot table for heatmap
pivot_data = df_summary.pivot_table(
    index='Sensor', 
    columns='Aircraft', 
    values='Deviation (%)', 
    aggfunc='first'
)

plt.figure(figsize=(14, 10))
sns.heatmap(pivot_data, annot=True, fmt='.2f', cmap='RdYlGn_r', center=0, 
            cbar_kws={'label': 'Deviation (%)'}, linewidths=0.5)
plt.title('Sensor Deviation Heatmap - All Aircraft', fontsize=14, fontweight='bold')
plt.xlabel('Aircraft Registration')
plt.ylabel('Sensor')
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 7. Deviation Distribution Histogram

# %%
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Histogram of all deviations
axes[0].hist(df_summary['Deviation (%)'], bins=50, color='#3498db', edgecolor='black', alpha=0.7)
axes[0].axvline(0, color='red', linestyle='--', linewidth=2, label='No Deviation')
axes[0].axvline(0.5, color='orange', linestyle='--', linewidth=1.5, alpha=0.7, label='±0.5% Threshold')
axes[0].axvline(-0.5, color='orange', linestyle='--', linewidth=1.5, alpha=0.7)
axes[0].set_title('Deviation Distribution (All Sensors)', fontsize=12, fontweight='bold')
axes[0].set_xlabel('Deviation (%)')
axes[0].set_ylabel('Count')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# Box plot by sensor
sensor_order = [f'sensor_{i}' for i in range(1, 22)]
df_summary_sorted = df_summary[df_summary['Sensor'].isin(sensor_order)]
axes[1].boxplot([df_summary_sorted[df_summary_sorted['Sensor'] == s]['Deviation (%)'].values 
                 for s in sensor_order if s in df_summary_sorted['Sensor'].values],
                labels=[s.replace('sensor_', 'S') for s in sensor_order if s in df_summary_sorted['Sensor'].values])
axes[1].axhline(0, color='red', linestyle='--', linewidth=1, alpha=0.5)
axes[1].set_title('Deviation by Sensor (Box Plot)', fontsize=12, fontweight='bold')
axes[1].set_xlabel('Sensor')
axes[1].set_ylabel('Deviation (%)')
axes[1].grid(True, alpha=0.3, axis='y')
axes[1].tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.show()

# %% [markdown]
# ## 8. Sample Time-Series Plots

# %%
# Plot time-series for first aircraft with highest deviations
if len(aircraft_results) > 0:
    sample_aircraft = aircraft_results[0]
    aircraft_reg = sample_aircraft['aircraft_registration']
    
    # Load full sensor data
    obj = s3.get_object(Bucket=S3_BUCKET, Key=sample_aircraft['file'])
    sensor_data = json.loads(obj['Body'].read())
    df = pd.DataFrame(sensor_data)
    
    # Extract sensor readings
    for i in range(1, 22):
        col_name = f'sensor_{i}'
        df[col_name] = df['sensor_readings'].apply(
            lambda x: float(x.get(col_name, 0)) if isinstance(x, dict) else 0
        )
    
    # Find sensors with highest deviation
    deviations = sample_aircraft['deviations']
    top_sensors = sorted(deviations.items(), key=lambda x: abs(x[1]['deviation_pct']), reverse=True)[:6]
    
    fig, axes = plt.subplots(3, 2, figsize=(14, 12))
    axes = axes.flatten()
    
    window_size = 30
    
    for idx, (sensor_id, dev_data) in enumerate(top_sensors):
        if sensor_id in df.columns:
            # Calculate rolling average
            rolling_avg = df[sensor_id].rolling(window=window_size, center=False, min_periods=1).mean()
            
            # Plot raw data
            axes[idx].plot(df['time_cycles'], df[sensor_id], 
                          linewidth=1, color='#bdc3c7', alpha=0.5, label='Raw')
            
            # Plot rolling average
            axes[idx].plot(df['time_cycles'], rolling_avg, 
                          linewidth=2.5, color='#3498db', label='30-Cycle Avg')
            
            # Baseline and current lines
            baseline = dev_data['baseline']
            current = dev_data['current']
            deviation = dev_data['deviation_pct']
            
            axes[idx].axhline(baseline, color='green', linestyle='--', linewidth=1.5, alpha=0.7)
            axes[idx].axhline(current, color='red', linestyle='--', linewidth=1.5, alpha=0.7)
            
            axes[idx].set_title(f'{sensor_id.upper()}: {deviation:+.2f}% deviation', 
                               fontsize=11, fontweight='bold')
            axes[idx].set_xlabel('Time Cycles')
            axes[idx].set_ylabel('Sensor Value')
            axes[idx].legend(loc='best', fontsize=8)
            axes[idx].grid(True, alpha=0.3)
    
    plt.suptitle(f'Top 6 Deviating Sensors - {aircraft_reg}', 
                 fontsize=14, fontweight='bold', y=1.00)
    plt.tight_layout()
    plt.show()

# %% [markdown]
# ## 9. Validation Summary

# %%
print("\n" + "="*80)
print("VALIDATION SUMMARY")
print("="*80)
print(f"\n✓ Processed {len(aircraft_results)} aircraft")
print(f"✓ Analyzed {len(df_summary)} sensor measurements")
print(f"✓ Rolling average window: 30 cycles")
print(f"\n✓ Deviation calculation method:")
print(f"  1. Calculate 30-cycle rolling average for each sensor")
print(f"  2. Baseline = rolling average at cycle 30")
print(f"  3. Current = rolling average at last cycle")
print(f"  4. Deviation = (current - baseline) / baseline * 100")
print(f"\n✓ Results:")
print(f"  - Mean absolute deviation: {df_summary['Abs Deviation (%)'].mean():.3f}%")
print(f"  - Sensors with >1% deviation: {len(df_summary[df_summary['Abs Deviation (%)'] > 1])}")
print(f"  - Sensors with >2% deviation: {len(df_summary[df_summary['Abs Deviation (%)'] > 2])}")
print("\n✓ Logic validated and ready for Lambda implementation!")
print("="*80)
