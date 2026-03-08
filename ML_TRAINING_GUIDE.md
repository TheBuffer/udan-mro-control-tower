# ML Model Training Guide

## Overview

This guide covers training the XGBoost regression model for predictive maintenance. The model predicts aircraft degradation scores (0.0-1.0) based on sensor readings and operational data.

## Prerequisites

1. Install ML dependencies:
```bash
pip install xgboost scikit-learn pandas numpy
```

2. Ensure training data has been prepared (Task 5.1 completed)

## Training the Model

### Basic Training (No Hyperparameter Tuning)

```bash
python scripts/train_model.py \
  --train-data s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/train.csv \
  --val-data s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/validation.csv \
  --test-data s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/test.csv \
  --output-bucket udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z \
  --region ap-south-1
```

### Training with Hyperparameter Tuning

Add the `--hyperparameter-tuning` flag for GridSearchCV optimization:

```bash
python scripts/train_model.py \
  --train-data s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/train.csv \
  --val-data s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/validation.csv \
  --test-data s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/training-data/20260307_014123/test.csv \
  --output-bucket udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z \
  --region ap-south-1 \
  --hyperparameter-tuning
```

**Note:** Hyperparameter tuning takes significantly longer (30-60 minutes) but may improve model performance.

## Model Architecture

- **Algorithm**: XGBoost Regressor
- **Objective**: Regression (predict continuous degradation score)
- **Target Variable**: `degradation_score = 1.0 - (current_RUL / max_RUL)`
- **Input Features**: 574 features including:
  - 21 sensor readings
  - 3 operational settings
  - Derived features (temperature gradients, efficiency ratios)
  - Rolling statistics (7-day and 30-day windows)
  - Trend features (first and second-order differences)

## Default Hyperparameters

```python
{
    'objective': 'reg:squarederror',
    'max_depth': 5,
    'learning_rate': 0.1,
    'n_estimators': 200,
    'min_child_weight': 3,
    'subsample': 0.9,
    'colsample_bytree': 0.9,
    'random_state': 42
}
```

## Hyperparameter Tuning Grid

When `--hyperparameter-tuning` is enabled, GridSearchCV explores:

```python
{
    'max_depth': [3, 5, 7],
    'learning_rate': [0.01, 0.05, 0.1],
    'n_estimators': [100, 200, 300],
    'min_child_weight': [1, 3, 5],
    'subsample': [0.8, 0.9, 1.0],
    'colsample_bytree': [0.8, 0.9, 1.0]
}
```

## Evaluation Metrics

The model is evaluated using:

- **RMSE** (Root Mean Squared Error): Lower is better
- **MAE** (Mean Absolute Error): Lower is better
- **R²** (Coefficient of Determination): Higher is better (max 1.0)

## Output Files

The training script saves to S3:

1. **Model**: `s3://{bucket}/models/{timestamp}/xgboost_model.json`
   - Trained XGBoost model in JSON format
   
2. **Metrics**: `s3://{bucket}/models/{timestamp}/metrics.json`
   - Performance metrics for train/val/test sets
   
3. **Features**: `s3://{bucket}/models/{timestamp}/feature_names.json`
   - List of feature names used for training

## Expected Performance

Based on the training data statistics:

- **Training Set**: 62,156 samples, mean degradation 0.238
- **Validation Set**: 13,855 samples, mean degradation 0.195
- **Test Set**: 13,224 samples, mean degradation 0.237

Target performance (test set):
- RMSE < 0.10
- MAE < 0.08
- R² > 0.75

## Next Steps

After training completes:

1. Review model metrics in the output
2. Proceed to Task 5.3: Create inference Lambda function
3. Deploy model to SageMaker endpoint (optional for production)

## Troubleshooting

### Out of Memory Error

If training fails with OOM error, reduce the dataset size or use a machine with more RAM.

### Slow Training

- Disable hyperparameter tuning for faster training
- Reduce `n_estimators` in the parameter grid
- Use fewer cross-validation folds (change `cv=3` to `cv=2`)

### Poor Model Performance

- Check feature distributions in `notebooks/05_training_data_visualization.ipynb`
- Verify normalization statistics are correct
- Try different hyperparameter combinations
- Check for data quality issues (missing values, outliers)
