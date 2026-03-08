"""
Train XGBoost model to predict DEGRADATION SCORE (0-100%)
Then extrapolate RUL from degradation score

IMPORTANT: Splits by engine units to prevent data leakage
- 70% of engines for training
- 30% of engines for testing
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
import os
import boto3
from datetime import datetime

print("="*80)
print("TRAINING SIMPLE DEGRADATION MODEL")
print("="*80)

# Column names for CMAPSS data
columns = ['unit_id', 'time_cycles', 'op_setting_1', 'op_setting_2', 'op_setting_3'] + \
          [f'sensor_{i}' for i in range(1, 22)]

print("\nLoading C-MAPSS datasets (FD001-FD004)...")

# Load all 4 CMAPSS datasets
all_data = []
for dataset_num in [1, 2, 3, 4]:
    filename = f'CMAPSSData/train_FD00{dataset_num}.txt'
    print(f"  Loading {filename}...")
    
    df = pd.read_csv(filename, sep=' ', header=None)
    df.drop(df.columns[[26, 27]], axis=1, inplace=True)
    df.columns = columns
    
    # Add dataset identifier and offset unit_id to make them unique across datasets
    df['dataset'] = dataset_num
    df['unit_id'] = df['unit_id'] + (dataset_num - 1) * 1000  # Offset to make unique
    
    all_data.append(df)
    print(f"    Loaded {len(df)} samples from {df['unit_id'].nunique()} engines")

# Combine all datasets
train_df = pd.concat(all_data, ignore_index=True)

print(f"\nTotal data loaded:")
print(f"  Samples: {len(train_df)}")
print(f"  Unique engines: {train_df['unit_id'].nunique()}")

# Calculate degradation score (0-100%) based on RUL
def add_degradation_score(df):
    # Get max cycle for each unit
    max_cycles = df.groupby('unit_id')['time_cycles'].max().reset_index()
    max_cycles.columns = ['unit_id', 'max_cycle']
    
    # Merge and calculate RUL
    df = df.merge(max_cycles, on='unit_id', how='left')
    df['RUL'] = df['max_cycle'] - df['time_cycles']
    
    # Calculate degradation score (0-100%)
    # degradation = 0% at start, 100% at failure
    df['degradation_score'] = (df['time_cycles'] / df['max_cycle']) * 100
    
    # Cap at 100%
    df['degradation_score'] = df['degradation_score'].clip(0, 100)
    
    df.drop('max_cycle', axis=1, inplace=True)
    
    return df

train_df = add_degradation_score(train_df)

print("\n" + "="*80)
print("SPLITTING DATA BY ENGINE UNITS (NO DATA LEAKAGE)")
print("="*80)

# Get unique engine IDs
unique_engines = train_df['unit_id'].unique()
np.random.seed(42)
np.random.shuffle(unique_engines)

# Split engines 70-30
split_idx = int(len(unique_engines) * 0.7)
train_engines = unique_engines[:split_idx]
test_engines = unique_engines[split_idx:]

print(f"\nTotal engines: {len(unique_engines)}")
print(f"Training engines: {len(train_engines)} (70%)")
print(f"Test engines: {len(test_engines)} (30%)")

# Split data by engine
train_data = train_df[train_df['unit_id'].isin(train_engines)]
test_data = train_df[train_df['unit_id'].isin(test_engines)]

print(f"\nTraining samples: {len(train_data)}")
print(f"Test samples: {len(test_data)}")
print(f"Train degradation range: {train_data['degradation_score'].min():.1f}% - {train_data['degradation_score'].max():.1f}%")
print(f"Test degradation range: {test_data['degradation_score'].min():.1f}% - {test_data['degradation_score'].max():.1f}%")

print("\nPreparing features...")

# Select features (sensors that show degradation)
feature_cols = ['time_cycles', 'op_setting_1', 'op_setting_2', 'op_setting_3',
                'sensor_2', 'sensor_3', 'sensor_4', 'sensor_7', 'sensor_8',
                'sensor_9', 'sensor_11', 'sensor_12', 'sensor_13', 'sensor_14',
                'sensor_15', 'sensor_17', 'sensor_20', 'sensor_21']

X_train = train_data[feature_cols]
y_train = train_data['degradation_score']

X_test = test_data[feature_cols]
y_test = test_data['degradation_score']

print(f"Feature columns: {len(feature_cols)}")
print(f"Training set: {len(X_train)} samples, mean degradation: {y_train.mean():.1f}%")
print(f"Test set: {len(X_test)} samples, mean degradation: {y_test.mean():.1f}%")

# Train XGBoost model
print("\n" + "="*80)
print("TRAINING XGBOOST MODEL")
print("="*80)

model = xgb.XGBRegressor(
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

# Evaluate
print("\n" + "="*80)
print("MODEL EVALUATION")
print("="*80)

y_pred_train = model.predict(X_train)
y_pred_test = model.predict(X_test)

train_rmse = np.sqrt(mean_squared_error(y_train, y_pred_train))
train_mae = mean_absolute_error(y_train, y_pred_train)
train_r2 = r2_score(y_train, y_pred_train)

test_rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))
test_mae = mean_absolute_error(y_test, y_pred_test)
test_r2 = r2_score(y_test, y_pred_test)

print(f"\nTraining Performance:")
print(f"  RMSE: {train_rmse:.2f}%")
print(f"  MAE: {train_mae:.2f}%")
print(f"  R²: {train_r2:.4f}")

print(f"\nTest Performance:")
print(f"  RMSE: {test_rmse:.2f}%")
print(f"  MAE: {test_mae:.2f}%")
print(f"  R²: {test_r2:.4f}")

# Test prediction -> RUL conversion
print("\n" + "="*80)
print("DEGRADATION -> RUL CONVERSION TEST")
print("="*80)

sample_degradation = [20, 40, 60, 80, 95]
max_cycles = 200  # Typical max cycles for an engine

for deg in sample_degradation:
    rul = max_cycles * (1 - deg/100)
    print(f"  Degradation {deg}% -> RUL {rul:.0f} cycles")

# Save model locally
print("\n" + "="*80)
print("SAVING MODEL")
print("="*80)

os.makedirs('models', exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
model_dir = f'models/simple_{timestamp}'
os.makedirs(model_dir, exist_ok=True)

model_path = f'{model_dir}/degradation_model.joblib'
joblib.dump(model, model_path)
print(f"\nModel saved locally: {model_path}")

# Save feature names and metadata
feature_info = {
    'model_version': f'simple_{timestamp}',
    'training_date': datetime.now().isoformat(),
    'feature_names': feature_cols,
    'model_type': 'XGBRegressor',
    'target': 'degradation_score',
    'target_range': [0, 100],
    'target_unit': 'percentage',
    'datasets_used': ['FD001', 'FD002', 'FD003', 'FD004'],
    'total_engines': len(unique_engines),
    'train_engines': len(train_engines),
    'test_engines': len(test_engines),
    'train_samples': len(X_train),
    'test_samples': len(X_test),
    'metrics': {
        'train_rmse': float(train_rmse),
        'train_mae': float(train_mae),
        'train_r2': float(train_r2),
        'test_rmse': float(test_rmse),
        'test_mae': float(test_mae),
        'test_r2': float(test_r2)
    },
    'rul_calculation': 'RUL = max_cycles * (1 - degradation_score/100)'
}

import json
info_path = f'{model_dir}/model_info.json'
with open(info_path, 'w') as f:
    json.dump(feature_info, f, indent=2)

print(f"Model info saved: {info_path}")

# Upload to S3
print("\n" + "="*80)
print("UPLOADING TO S3")
print("="*80)

try:
    s3_client = boto3.client('s3', region_name='us-east-1')
    bucket = 'udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z'
    
    # Upload model
    s3_model_key = f'models/simple_{timestamp}/degradation_model.joblib'
    s3_client.upload_file(model_path, bucket, s3_model_key)
    print(f"\n✓ Model uploaded: s3://{bucket}/{s3_model_key}")
    
    # Upload metadata
    s3_info_key = f'models/simple_{timestamp}/model_info.json'
    s3_client.upload_file(info_path, bucket, s3_info_key)
    print(f"✓ Metadata uploaded: s3://{bucket}/{s3_info_key}")
    
    print(f"\n" + "="*80)
    print("✓ TRAINING COMPLETE!")
    print("="*80)
    print(f"\nModel Location:")
    print(f"  Local: {model_path}")
    print(f"  S3: s3://{bucket}/{s3_model_key}")
    print(f"\nPerformance Summary:")
    print(f"  Test RMSE: {test_rmse:.2f}%")
    print(f"  Test MAE: {test_mae:.2f}%")
    print(f"  Test R²: {test_r2:.4f}")
    print(f"\nNext Steps:")
    print(f"  1. Update Lambda environment variable MODEL_KEY to: {s3_model_key}")
    print(f"  2. Deploy Lambda function")
    print(f"  3. Test predictions")
    
except Exception as e:
    print(f"\n✗ S3 upload failed: {e}")
    print(f"Model saved locally at: {model_path}")
    print(f"You can manually upload to S3 later")
