# OpenSky Flight Tracking & CMAPSS Assignment Visualization

import boto3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timezone
import json
from decimal import Decimal
import warnings
import os
warnings.filterwarnings('ignore')

# Set style
sns.set_style('whitegrid')
plt.rcParams['figure.figsize'] = (14, 8)

# Create images directory
IMAGES_DIR = 'images'
os.makedirs(IMAGES_DIR, exist_ok=True)

# AWS Configuration
REGION = 'us-east-1'  # Change to 'ap-south-1' if data is in Mumbai region
dynamodb = boto3.resource('dynamodb', region_name=REGION)

print('✓ Libraries loaded')
print(f'✓ Connected to AWS region: {REGION}')
print(f'✓ Images will be saved to: {IMAGES_DIR}/')

# Helper Functions
def decimal_to_float(obj):
    """Convert Decimal objects to float for pandas compatibility."""
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: decimal_to_float(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [decimal_to_float(item) for item in obj]
    return obj

def fetch_table_data(table_name):
    """Generic function to fetch all data from a DynamoDB table."""
    table = dynamodb.Table(table_name)
    
    try:
        response = table.scan()
        items = response.get('Items', [])
        
        # Handle pagination
        while 'LastEvaluatedKey' in response:
            response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
            items.extend(response.get('Items', []))
        
        # Convert Decimals to floats
        items = [decimal_to_float(item) for item in items]
        return pd.DataFrame(items)
    except Exception as e:
        print(f"Error fetching {table_name}: {e}")
        return pd.DataFrame()

# 1. Fetch Flight Operations Data
print("\n" + "="*80)
print("FETCHING DATA FROM DYNAMODB")
print("="*80)

print("\n[1/4] Fetching flight operations...")
flights_df = fetch_table_data('FlightOperations')

if not flights_df.empty:
    # Convert timestamps
    for col in ['timestamp', 'scheduled_departure', 'scheduled_arrival']:
        if col in flights_df.columns:
            flights_df[col] = pd.to_datetime(flights_df[col], errors='coerce')
    
    print(f"✓ Fetched {len(flights_df)} flight operations")
    print(f"  - Unique aircraft: {flights_df['aircraft_registration'].nunique()}")
    if 'status' in flights_df.columns:
        print(f"  - Status breakdown:")
        for status, count in flights_df['status'].value_counts().items():
            print(f"    • {status}: {count}")
else:
    print("⚠ No flight operations data found")

# 2. Fetch Aircraft-Engine Mappings
print("\n[2/4] Fetching aircraft-engine mappings...")
mappings_df = fetch_table_data('AircraftEngineMapping')

if not mappings_df.empty:
    if 'assigned_at' in mappings_df.columns:
        mappings_df['assigned_at'] = pd.to_datetime(mappings_df['assigned_at'], errors='coerce')
    
    print(f"✓ Fetched {len(mappings_df)} aircraft-engine mappings")
    print(f"  - Unique aircraft: {mappings_df['aircraft_registration'].nunique()}")
    if 'dataset' in mappings_df.columns:
        print(f"  - Datasets: {', '.join(mappings_df['dataset'].unique())}")
else:
    print("⚠ No mapping data found")

# 3. Fetch Aircraft Health Data
print("\n[3/4] Fetching aircraft health data...")
health_df = fetch_table_data('AircraftHealth')

if not health_df.empty:
    for col in ['timestamp', 'sensor_reading_timestamp']:
        if col in health_df.columns:
            health_df[col] = pd.to_datetime(health_df[col], errors='coerce')
    
    print(f"✓ Fetched {len(health_df)} aircraft health records")
    print(f"  - Unique aircraft: {health_df['aircraft_registration'].nunique()}")
    if 'max_rul' in health_df.columns:
        print(f"  - With max_rul: {health_df['max_rul'].notna().sum()}")
else:
    print("⚠ No health data found")

# 4. Fetch Airport Metadata
print("\n[4/4] Fetching airport metadata...")
airports_df = fetch_table_data('AirportMetadata')

if not airports_df.empty:
    print(f"✓ Fetched {len(airports_df)} airports")
    if 'tier' in airports_df.columns:
        for tier in sorted(airports_df['tier'].unique()):
            count = len(airports_df[airports_df['tier'] == tier])
            print(f"  - Tier {tier}: {count} airports")
else:
    print("⚠ No airport data found")

print("\n" + "="*80)
print("DATA FETCH COMPLETE")
print("="*80)


# VISUALIZATIONS
print("\n" + "="*80)
print("GENERATING VISUALIZATIONS")
print("="*80)

# Visualization 1: Flight Status Overview
if not flights_df.empty and 'status' in flights_df.columns:
    print("\n[VIZ 1] Flight Status Distribution")
    
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    
    # Pie chart
    status_counts = flights_df['status'].value_counts()
    colors = ['#2ecc71', '#3498db', '#e74c3c', '#f39c12']
    axes[0].pie(status_counts.values, labels=status_counts.index, autopct='%1.1f%%', 
                colors=colors[:len(status_counts)], startangle=90, textprops={'fontsize': 12})
    axes[0].set_title('Flight Status Distribution', fontsize=16, fontweight='bold', pad=20)
    
    # Bar chart by airport
    if 'origin_airport' in flights_df.columns:
        airport_status = flights_df.groupby(['origin_airport', 'status']).size().unstack(fill_value=0)
        top_airports = airport_status.sum(axis=1).nlargest(10)
        airport_status_top = airport_status.loc[top_airports.index]
        
        airport_status_top.plot(kind='barh', stacked=True, ax=axes[1], color=colors[:len(status_counts)])
        axes[1].set_xlabel('Number of Flights', fontsize=12)
        axes[1].set_ylabel('Airport', fontsize=12)
        axes[1].set_title('Top 10 Airports by Flight Count', fontsize=16, fontweight='bold', pad=20)
        axes[1].legend(title='Status', bbox_to_anchor=(1.05, 1), loc='upper left')
        axes[1].invert_yaxis()
    
    plt.tight_layout()
    plt.savefig(f'{IMAGES_DIR}/flight_status_overview.png', dpi=150, bbox_inches='tight')
    plt.show()
    print(f"✓ Saved: {IMAGES_DIR}/flight_status_overview.png")
else:
    print("\n⚠ Skipping flight status visualization - no data")

# Visualization 2: Aircraft-Engine Mapping Timeline
if not mappings_df.empty and 'assigned_at' in mappings_df.columns:
    print("\n[VIZ 2] Aircraft-Engine Mapping Analysis")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Timeline
    mappings_df['assigned_date'] = mappings_df['assigned_at'].dt.date
    timeline = mappings_df.groupby('assigned_date').size()
    axes[0, 0].plot(timeline.index, timeline.values, marker='o', linewidth=2.5, 
                    markersize=8, color='#e74c3c', markerfacecolor='white', markeredgewidth=2)
    axes[0, 0].fill_between(timeline.index, timeline.values, alpha=0.3, color='#e74c3c')
    axes[0, 0].set_xlabel('Date', fontsize=12)
    axes[0, 0].set_ylabel('Assignments', fontsize=12)
    axes[0, 0].set_title('Assignment Timeline', fontsize=14, fontweight='bold')
    axes[0, 0].grid(True, alpha=0.3)
    plt.setp(axes[0, 0].xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    # Dataset distribution
    if 'dataset' in mappings_df.columns:
        dataset_counts = mappings_df['dataset'].value_counts()
        axes[0, 1].bar(range(len(dataset_counts)), dataset_counts.values, 
                       color=['#9b59b6', '#3498db', '#1abc9c', '#f39c12'][:len(dataset_counts)])
        axes[0, 1].set_xticks(range(len(dataset_counts)))
        axes[0, 1].set_xticklabels(dataset_counts.index)
        axes[0, 1].set_ylabel('Number of Aircraft', fontsize=12)
        axes[0, 1].set_title('Distribution by CMAPSS Dataset', fontsize=14, fontweight='bold')
        axes[0, 1].grid(True, alpha=0.3, axis='y')
    
    # Engine unit distribution
    if 'engine_unit_id' in mappings_df.columns:
        unit_counts = mappings_df['engine_unit_id'].value_counts().head(15)
        axes[1, 0].barh(range(len(unit_counts)), unit_counts.values, color='#16a085')
        axes[1, 0].set_yticks(range(len(unit_counts)))
        axes[1, 0].set_yticklabels([f"Unit {uid}" for uid in unit_counts.index])
        axes[1, 0].set_xlabel('Number of Aircraft', fontsize=12)
        axes[1, 0].set_title('Top 15 Engine Units', fontsize=14, fontweight='bold')
        axes[1, 0].invert_yaxis()
        axes[1, 0].grid(True, alpha=0.3, axis='x')
    
    # Cumulative assignments
    mappings_sorted = mappings_df.sort_values('assigned_at')
    mappings_sorted['cumulative'] = range(1, len(mappings_sorted) + 1)
    axes[1, 1].plot(mappings_sorted['assigned_at'], mappings_sorted['cumulative'], 
                    linewidth=2.5, color='#27ae60')
    axes[1, 1].fill_between(mappings_sorted['assigned_at'], mappings_sorted['cumulative'], 
                            alpha=0.3, color='#27ae60')
    axes[1, 1].set_xlabel('Date', fontsize=12)
    axes[1, 1].set_ylabel('Cumulative Assignments', fontsize=12)
    axes[1, 1].set_title('Cumulative Assignment Growth', fontsize=14, fontweight='bold')
    axes[1, 1].grid(True, alpha=0.3)
    plt.setp(axes[1, 1].xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    plt.tight_layout()
    plt.savefig(f'{IMAGES_DIR}/aircraft_engine_mappings.png', dpi=150, bbox_inches='tight')
    plt.show()
    print(f"✓ Saved: {IMAGES_DIR}/aircraft_engine_mappings.png")
else:
    print("\n⚠ Skipping mapping visualization - no data")


# Visualization 3: Aircraft Health Analysis
if not health_df.empty:
    print("\n[VIZ 3] Aircraft Health Status")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Max RUL distribution
    if 'max_rul' in health_df.columns and health_df['max_rul'].notna().any():
        rul_data = health_df['max_rul'].dropna()
        axes[0, 0].hist(rul_data, bins=30, color='#1abc9c', edgecolor='black', alpha=0.7)
        axes[0, 0].axvline(rul_data.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean: {rul_data.mean():.1f}')
        axes[0, 0].axvline(rul_data.median(), color='orange', linestyle='--', linewidth=2, label=f'Median: {rul_data.median():.1f}')
        axes[0, 0].set_xlabel('Max RUL (cycles)', fontsize=12)
        axes[0, 0].set_ylabel('Number of Aircraft', fontsize=12)
        axes[0, 0].set_title('Distribution of Max RUL Values', fontsize=14, fontweight='bold')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3, axis='y')
    
    # Time cycles distribution
    if 'time_cycles' in health_df.columns:
        cycles_data = health_df['time_cycles'].dropna()
        axes[0, 1].hist(cycles_data, bins=30, color='#f39c12', edgecolor='black', alpha=0.7)
        axes[0, 1].axvline(cycles_data.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean: {cycles_data.mean():.1f}')
        axes[0, 1].set_xlabel('Current Time Cycles', fontsize=12)
        axes[0, 1].set_ylabel('Number of Aircraft', fontsize=12)
        axes[0, 1].set_title('Distribution of Current Time Cycles', fontsize=14, fontweight='bold')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3, axis='y')
    
    # Prediction status
    prediction_status = pd.DataFrame({
        'Status': ['With Prediction', 'Awaiting Prediction'],
        'Count': [
            health_df['degradation_score'].notna().sum() if 'degradation_score' in health_df.columns else 0,
            health_df['degradation_score'].isna().sum() if 'degradation_score' in health_df.columns else len(health_df)
        ]
    })
    axes[1, 0].bar(prediction_status['Status'], prediction_status['Count'], 
                   color=['#27ae60', '#e74c3c'], edgecolor='black', linewidth=1.5)
    axes[1, 0].set_ylabel('Number of Aircraft', fontsize=12)
    axes[1, 0].set_title('Prediction Status', fontsize=14, fontweight='bold')
    axes[1, 0].grid(True, alpha=0.3, axis='y')
    
    # Add count labels on bars
    for i, (status, count) in enumerate(zip(prediction_status['Status'], prediction_status['Count'])):
        axes[1, 0].text(i, count + max(prediction_status['Count']) * 0.02, str(count), 
                       ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    # RUL vs Time Cycles scatter
    if 'max_rul' in health_df.columns and 'time_cycles' in health_df.columns:
        valid_data = health_df[['max_rul', 'time_cycles']].dropna()
        if not valid_data.empty:
            axes[1, 1].scatter(valid_data['time_cycles'], valid_data['max_rul'], 
                             alpha=0.6, s=100, c='#3498db', edgecolors='black', linewidth=1)
            axes[1, 1].set_xlabel('Current Time Cycles', fontsize=12)
            axes[1, 1].set_ylabel('Max RUL (cycles)', fontsize=12)
            axes[1, 1].set_title('Max RUL vs Current Time Cycles', fontsize=14, fontweight='bold')
            axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'{IMAGES_DIR}/aircraft_health_analysis.png', dpi=150, bbox_inches='tight')
    plt.show()
    print(f"✓ Saved: {IMAGES_DIR}/aircraft_health_analysis.png")
else:
    print("\n⚠ Skipping health visualization - no data")

# Visualization 4: Geographic Distribution
if not flights_df.empty and not airports_df.empty and 'status' in flights_df.columns:
    print("\n[VIZ 4] Geographic Distribution of Aircraft")
    
    # Get grounded aircraft
    grounded = flights_df[flights_df['status'] == 'ARRIVED'].copy()
    
    if not grounded.empty and 'origin_airport' in grounded.columns:
        # Merge with airport coordinates
        grounded_with_coords = grounded.merge(
            airports_df[['icao_code', 'latitude', 'longitude', 'name', 'tier']], 
            left_on='origin_airport', 
            right_on='icao_code', 
            how='left'
        )
        
        # Count aircraft per airport
        airport_counts = grounded_with_coords.groupby(
            ['icao_code', 'latitude', 'longitude', 'name', 'tier']
        ).size().reset_index(name='aircraft_count')
        
        # Remove airports without coordinates
        airport_counts = airport_counts.dropna(subset=['latitude', 'longitude'])
        
        if not airport_counts.empty:
            fig, ax = plt.subplots(figsize=(16, 10))
            
            # Color by tier
            tier_colors = {1: '#e74c3c', 2: '#f39c12', 3: '#3498db'}
            tier_labels = {1: 'Tier 1 (Major Hubs)', 2: 'Tier 2 (Regional)', 3: 'Tier 3 (UDAN)'}
            
            for tier in sorted(airport_counts['tier'].unique()):
                tier_data = airport_counts[airport_counts['tier'] == tier]
                ax.scatter(
                    tier_data['longitude'], 
                    tier_data['latitude'], 
                    s=tier_data['aircraft_count'] * 150,
                    c=tier_colors.get(tier, '#95a5a6'),
                    alpha=0.6,
                    edgecolors='black',
                    linewidth=2,
                    label=tier_labels.get(tier, f'Tier {tier}')
                )
            
            # Add airport labels for top airports
            top_airports = airport_counts.nlargest(15, 'aircraft_count')
            for _, row in top_airports.iterrows():
                ax.annotate(
                    f"{row['icao_code']}\\n({int(row['aircraft_count'])})",
                    (row['longitude'], row['latitude']),
                    fontsize=9,
                    ha='center',
                    va='bottom',
                    fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7, edgecolor='black')
                )
            
            ax.set_xlabel('Longitude', fontsize=14, fontweight='bold')
            ax.set_ylabel('Latitude', fontsize=14, fontweight='bold')
            ax.set_title('Grounded Aircraft by Airport Location\\n(Bubble size = number of aircraft)', 
                        fontsize=16, fontweight='bold', pad=20)
            ax.legend(title='Airport Tier', fontsize=11, title_fontsize=12, loc='best')
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(f'{IMAGES_DIR}/geographic_distribution.png', dpi=150, bbox_inches='tight')
            plt.show()
            print(f"✓ Saved: {IMAGES_DIR}/geographic_distribution.png")
        else:
            print("⚠ No airports with valid coordinates")
    else:
        print("⚠ No grounded aircraft to visualize")
else:
    print("\n⚠ Skipping geographic visualization - insufficient data")


# Summary Statistics and Data Export
print("\n" + "="*80)
print("SUMMARY STATISTICS")
print("="*80)

# Combined summary
if not flights_df.empty and not mappings_df.empty:
    print("\n[SUMMARY] Grounded Aircraft with CMAPSS Assignments")
    
    # Get grounded aircraft
    if 'status' in flights_df.columns:
        grounded = flights_df[flights_df['status'] == 'ARRIVED'][
            ['aircraft_registration', 'origin_airport', 'timestamp']
        ].copy()
        
        # Merge with mappings
        summary = grounded.merge(
            mappings_df[['aircraft_registration', 'engine_unit_id', 'dataset']], 
            on='aircraft_registration', 
            how='left'
        )
        
        # Merge with health data
        if not health_df.empty:
            summary = summary.merge(
                health_df[['aircraft_registration', 'max_rul', 'time_cycles']], 
                on='aircraft_registration', 
                how='left'
            )
        
        # Sort by most recent
        summary = summary.sort_values('timestamp', ascending=False)
        
        print(f"\\nTotal grounded aircraft: {len(summary)}")
        print(f"With CMAPSS assignment: {summary['engine_unit_id'].notna().sum()}")
        if 'max_rul' in summary.columns:
            print(f"With health data: {summary['max_rul'].notna().sum()}")
        
        print("\\nTop 20 Most Recent Grounded Aircraft:")
        print("-" * 80)
        
        display_cols = ['aircraft_registration', 'origin_airport', 'engine_unit_id', 'dataset']
        if 'max_rul' in summary.columns:
            display_cols.append('max_rul')
        if 'time_cycles' in summary.columns:
            display_cols.append('time_cycles')
        
        print(summary[display_cols].head(20).to_string(index=False))
        
        # Export summary
        summary.to_csv(f'{IMAGES_DIR}/grounded_aircraft_summary.csv', index=False)
        print(f"\\n✓ Exported: {IMAGES_DIR}/grounded_aircraft_summary.csv")

# Export all data
print("\\n" + "="*80)
print("EXPORTING DATA")
print("="*80)

if not flights_df.empty:
    flights_df.to_csv(f'{IMAGES_DIR}/flight_operations_export.csv', index=False)
    print(f"✓ Exported: {IMAGES_DIR}/flight_operations_export.csv")

if not mappings_df.empty:
    mappings_df.to_csv(f'{IMAGES_DIR}/aircraft_engine_mappings_export.csv', index=False)
    print(f"✓ Exported: {IMAGES_DIR}/aircraft_engine_mappings_export.csv")

if not health_df.empty:
    health_df.to_csv(f'{IMAGES_DIR}/aircraft_health_export.csv', index=False)
    print(f"✓ Exported: {IMAGES_DIR}/aircraft_health_export.csv")

if not airports_df.empty:
    airports_df.to_csv(f'{IMAGES_DIR}/airport_metadata_export.csv', index=False)
    print(f"✓ Exported: {IMAGES_DIR}/airport_metadata_export.csv")

print("\\n" + "="*80)
print("VISUALIZATION COMPLETE!")
print("="*80)
print(f"\\nAll files saved to: {IMAGES_DIR}/")
print("\\nGenerated files:")
print("  • flight_status_overview.png")
print("  • aircraft_engine_mappings.png")
print("  • aircraft_health_analysis.png")
print("  • geographic_distribution.png")
print("  • grounded_aircraft_summary.csv")
print("  • flight_operations_export.csv")
print("  • aircraft_engine_mappings_export.csv")
print("  • aircraft_health_export.csv")
print("  • airport_metadata_export.csv")
