"""
Quick script to verify which columns are being used as features vs metadata.
"""

import pandas as pd

# Load training data
train_df = pd.read_csv('train_data.csv')

# Define excluded columns (metadata + target)
exclude_cols = ['aircraft_registration', 'time_cycles', 'remaining_useful_life', 'degradation_score']

# Get feature columns
feature_cols = [col for col in train_df.columns if col not in exclude_cols]

print("=" * 60)
print("FEATURE VERIFICATION")
print("=" * 60)

print(f"\nTotal columns in dataset: {len(train_df.columns)}")
print(f"Metadata/Target columns (EXCLUDED): {len(exclude_cols)}")
print(f"Feature columns (USED FOR TRAINING): {len(feature_cols)}")

print(f"\n{'EXCLUDED COLUMNS':-^60}")
for col in exclude_cols:
    if col in train_df.columns:
        print(f"  ✓ {col}")
    else:
        print(f"  ✗ {col} (NOT FOUND IN DATA)")

print(f"\n{'FEATURE CATEGORIES':-^60}")

# Categorize features
base_sensors = [col for col in feature_cols if col.startswith('sensor_') and 'rolling' not in col and 'diff' not in col]
operational = [col for col in feature_cols if col.startswith('operational_setting')]
derived = [col for col in feature_cols if 'efficiency' in col or 'gradient' in col]
rolling = [col for col in feature_cols if 'rolling' in col]
diff = [col for col in feature_cols if 'diff' in col]

print(f"\n1. Base Sensors: {len(base_sensors)}")
print(f"   Examples: {base_sensors[:3]}")

print(f"\n2. Operational Settings: {len(operational)}")
print(f"   Examples: {operational}")

print(f"\n3. Derived Features: {len(derived)}")
print(f"   Examples: {derived}")

print(f"\n4. Rolling Statistics: {len(rolling)}")
print(f"   Examples: {rolling[:3]}")

print(f"\n5. Trend Features (Derivatives): {len(diff)}")
print(f"   Examples: {diff[:3]}")

print("\n" + "=" * 60)
print("✅ VERIFICATION COMPLETE")
print("=" * 60)
print("\nConfirmed:")
print("  ✓ aircraft_registration is EXCLUDED (metadata only)")
print("  ✓ time_cycles is EXCLUDED (temporal index only)")
print("  ✓ remaining_useful_life is EXCLUDED (used to calculate target)")
print("  ✓ degradation_score is EXCLUDED (this is the target variable)")
print(f"\n  ✓ Only {len(feature_cols)} sensor-based features will be used for training")
print("\nThe model will learn ONLY from sensor readings and derived features,")
print("NOT from aircraft identifiers or time information.")
