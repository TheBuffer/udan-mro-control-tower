"""
Lambda function for aircraft health data loading from NASA C-MAPSS dataset.

This function:
1. Loads NASA C-MAPSS turbofan engine degradation data
2. Maps sensor readings to aircraft components
3. Calculates health indicators and RUL
4. Stores health data to S3 with versioning
5. Stores metadata to DynamoDB AircraftHealth table
"""

import json
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

from src.utils import get_logger, get_dynamodb_resource, get_s3_client

logger = get_logger(__name__)

# Environment variables
AIRCRAFT_HEALTH_TABLE = os.getenv("AIRCRAFT_HEALTH_TABLE", "AircraftHealth")
HEALTH_DATA_BUCKET = os.getenv("HEALTH_DATA_BUCKET", "udan-mro-raw")
CMAPSS_DATA_PATH = os.getenv("CMAPSS_DATA_PATH", "/tmp/cmapss")

# C-MAPSS Sensor Column Mapping
SENSOR_COLUMNS = {
    "unit_number": 0,
    "time_cycles": 1,
    "operational_setting_1": 2,
    "operational_setting_2": 3,
    "operational_setting_3": 4,
    "sensor_1": 5,   # Total temperature at fan inlet (°R)
    "sensor_2": 6,   # Total temperature at LPC outlet (°R)
    "sensor_3": 7,   # Total temperature at HPC outlet (°R)
    "sensor_4": 8,   # Total temperature at LPT outlet (°R)
    "sensor_5": 9,   # Pressure at fan inlet (psia)
    "sensor_6": 10,  # Total pressure in bypass-duct (psia)
    "sensor_7": 11,  # Total pressure at HPC outlet (psia)
    "sensor_8": 12,  # Physical fan speed (rpm)
    "sensor_9": 13,  # Physical core speed (rpm)
    "sensor_10": 14, # Engine pressure ratio (P50/P2)
    "sensor_11": 15, # Static pressure at HPC outlet (psia)
    "sensor_12": 16, # Ratio of fuel flow to Ps30 (pps/psi)
    "sensor_13": 17, # Corrected fan speed (rpm)
    "sensor_14": 18, # Corrected core speed (rpm)
    "sensor_15": 19, # Bypass Ratio
    "sensor_16": 20, # Burner fuel-air ratio
    "sensor_17": 21, # Bleed Enthalpy
    "sensor_18": 22, # Demanded fan speed (rpm)
    "sensor_19": 23, # Demanded corrected fan speed (rpm)
    "sensor_20": 24, # HPT coolant bleed (lbm/s)
    "sensor_21": 25, # LPT coolant bleed (lbm/s)
}

# Sensor to Component Mapping
COMPONENT_SENSORS = {
    "fan": ["sensor_1", "sensor_8", "sensor_13", "sensor_18", "sensor_19"],
    "lpc": ["sensor_2"],  # Low Pressure Compressor
    "hpc": ["sensor_3", "sensor_7", "sensor_11"],  # High Pressure Compressor
    "lpt": ["sensor_4", "sensor_21"],  # Low Pressure Turbine
    "hpt": ["sensor_20"],  # High Pressure Turbine
    "combustor": ["sensor_12", "sensor_16"],
    "nozzle": ["sensor_6", "sensor_15"],
}


class AircraftHealthLoaderError(Exception):
    """Custom exception for aircraft health loader errors."""
    pass


def parse_cmapss_line(line: str) -> Optional[Dict[str, Any]]:
    """
    Parse a single line from C-MAPSS dataset.
    
    Args:
        line: Space-separated values from C-MAPSS file
    
    Returns:
        Dictionary with parsed sensor readings or None if invalid
    """
    try:
        values = [float(v) for v in line.strip().split()]
        
        if len(values) != 26:
            logger.warning(f"Invalid line: expected 26 values, got {len(values)}")
            return None
        
        return {
            "unit_number": int(values[0]),
            "time_cycles": int(values[1]),
            "operational_settings": {
                "setting_1": values[2],
                "setting_2": values[3],
                "setting_3": values[4]
            },
            "sensor_readings": {
                f"sensor_{i}": values[4 + i] for i in range(1, 22)
            }
        }
    except (ValueError, IndexError) as e:
        logger.warning(f"Failed to parse line: {e}")
        return None


def load_cmapss_dataset(
    file_path: str,
    rul_file_path: Optional[str] = None
) -> Dict[int, List[Dict[str, Any]]]:
    """
    Load C-MAPSS dataset from file.
    
    Args:
        file_path: Path to C-MAPSS data file (train or test)
        rul_file_path: Optional path to RUL ground truth file
    
    Returns:
        Dictionary mapping unit_number to list of sensor readings
    """
    engines = {}
    rul_values = {}
    
    # Load RUL ground truth if provided
    if rul_file_path and os.path.exists(rul_file_path):
        with open(rul_file_path, 'r') as f:
            for idx, line in enumerate(f, start=1):
                rul_values[idx] = int(line.strip())
        logger.info(f"Loaded RUL values for {len(rul_values)} engines")
    
    # Load sensor data
    with open(file_path, 'r') as f:
        for line in f:
            data = parse_cmapss_line(line)
            if data:
                unit_num = data["unit_number"]
                if unit_num not in engines:
                    engines[unit_num] = []
                engines[unit_num].append(data)
    
    # Add RUL to each engine's data
    for unit_num, readings in engines.items():
        if unit_num in rul_values:
            # RUL is for the last cycle in test data
            last_cycle = readings[-1]["time_cycles"]
            rul = rul_values[unit_num]
            
            # Calculate RUL for each cycle
            for reading in readings:
                cycles_from_end = last_cycle - reading["time_cycles"]
                reading["remaining_useful_life"] = rul + cycles_from_end
    
    logger.info(f"Loaded data for {len(engines)} engines from {file_path}")
    return engines


def map_engine_to_aircraft(
    engine_unit: int,
    dataset_name: str = "FD001"
) -> str:
    """
    Map C-MAPSS engine unit number to aircraft registration.
    
    For demo purposes, creates synthetic VT-XXX registrations.
    In production, this would query an aircraft registry.
    
    Args:
        engine_unit: Engine unit number from C-MAPSS dataset
        dataset_name: Dataset name (FD001, FD002, etc.)
    
    Returns:
        Aircraft registration in VT-XXX format
    """
    # Use hash to generate consistent registration
    hash_val = hash(f"{dataset_name}-{engine_unit}") % 26**3
    
    letters = ""
    for _ in range(3):
        letters = chr(65 + (hash_val % 26)) + letters
        hash_val //= 26
    
    return f"VT-{letters}"


def calculate_health_indicators(
    current_reading: Dict[str, Any],
    historical_readings: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Calculate health indicators from sensor readings and RUL.
    
    Args:
        current_reading: Current reading with sensor data and RUL
        historical_readings: Historical readings for trend analysis
    
    Returns:
        Dictionary of health indicators
    """
    # Calculate degradation score based on RUL
    degradation_score = 0.0
    
    # If RUL is available, use it to calculate degradation
    rul = current_reading.get("remaining_useful_life")
    if rul is not None and historical_readings:
        # Find max RUL from historical data (earliest reading has highest RUL)
        max_rul = max(r.get("remaining_useful_life", 0) for r in historical_readings if r.get("remaining_useful_life") is not None)
        
        if max_rul > 0:
            # Degradation score = 1 - (current_RUL / max_RUL)
            # As RUL decreases, degradation increases
            degradation_score = 1.0 - (rul / max_rul)
            degradation_score = max(0.0, min(1.0, degradation_score))
    else:
        # Fallback: use sensor-based degradation if no RUL
        sensor_readings = current_reading.get("sensor_readings", {})
        if historical_readings:
            baseline = historical_readings[0].get("sensor_readings", {})
            
            # Key degradation indicators
            # Higher temperature = more degradation
            temp_increase = (
                sensor_readings.get("sensor_3", 0) - baseline.get("sensor_3", 0)
            ) / baseline.get("sensor_3", 1) if baseline.get("sensor_3", 0) != 0 else 0
            
            # Lower pressure ratio = more degradation
            pressure_decrease = (
                baseline.get("sensor_10", 1) - sensor_readings.get("sensor_10", 1)
            ) / baseline.get("sensor_10", 1) if baseline.get("sensor_10", 0) != 0 else 0
            
            degradation_score = max(0, min(1, (temp_increase + pressure_decrease) / 2))
    
    return {
        "degradation_score": round(degradation_score, 4),
        "anomaly_detected": degradation_score > 0.7,
        "confidence": 0.85  # Placeholder confidence score
    }


def store_health_data_to_s3(
    aircraft_registration: str,
    engine_data: List[Dict[str, Any]],
    s3_client,
    bucket: str
) -> str:
    """
    Store aircraft health data to S3 with versioning.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        engine_data: List of sensor readings over time
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
    
    Returns:
        S3 key where data was stored
    """
    now = datetime.now(timezone.utc)
    
    # Create versioned path: aircraft-health/VT-XXX/YYYY/MM/DD/version-{uuid}.json
    s3_key = (
        f"aircraft-health/{aircraft_registration}/"
        f"{now.year:04d}/{now.month:02d}/{now.day:02d}/"
        f"version-{uuid.uuid4()}.json"
    )
    
    try:
        s3_client.put_object(
            Bucket=bucket,
            Key=s3_key,
            Body=json.dumps(engine_data, default=str),
            ContentType="application/json",
            Metadata={
                "aircraft_registration": aircraft_registration,
                "timestamp": now.isoformat(),
                "record_count": str(len(engine_data)),
                "data_source": "nasa_cmapss"
            }
        )
        logger.info(f"Stored health data to S3: s3://{bucket}/{s3_key}")
        return s3_key
        
    except ClientError as e:
        logger.error(f"Failed to store health data to S3: {e}")
        raise AircraftHealthLoaderError(f"S3 storage failed: {e}")


def store_health_metadata_to_dynamodb(
    aircraft_registration: str,
    latest_reading: Dict[str, Any],
    health_indicators: Dict[str, Any],
    s3_key: str,
    dynamodb_resource,
    table_name: str
) -> None:
    """
    Store aircraft health metadata to DynamoDB.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        latest_reading: Most recent sensor reading
        health_indicators: Calculated health indicators
        s3_key: S3 key where full data is stored
        dynamodb_resource: Boto3 DynamoDB resource
        table_name: DynamoDB table name
    """
    table = dynamodb_resource.Table(table_name)
    
    # Convert floats to Decimal for DynamoDB
    def convert_floats(obj):
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: convert_floats(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_floats(item) for item in obj]
        return obj
    
    try:
        timestamp = datetime.now(timezone.utc).isoformat()
        
        item = {
            "aircraft_registration": aircraft_registration,
            "sensor_reading_timestamp": timestamp,  # Sort key required by table schema
            "timestamp": timestamp,  # Keep for backward compatibility
            "time_cycles": latest_reading["time_cycles"],
            "remaining_useful_life": latest_reading.get("remaining_useful_life"),
            "degradation_score": convert_floats(health_indicators["degradation_score"]),
            "anomaly_detected": health_indicators["anomaly_detected"],
            "confidence": convert_floats(health_indicators["confidence"]),
            "sensor_readings": convert_floats(latest_reading["sensor_readings"]),
            "operational_settings": convert_floats(latest_reading["operational_settings"]),
            "s3_data_location": s3_key,
            "data_source": "nasa_cmapss",
            "is_synthetic": True
        }
        
        table.put_item(Item=item)
        logger.info(f"Stored health metadata for {aircraft_registration} to DynamoDB")
        
    except ClientError as e:
        logger.error(f"Failed to store health metadata to DynamoDB: {e}")
        raise AircraftHealthLoaderError(f"DynamoDB storage failed: {e}")


def lambda_handler(event, context):
    """
    Lambda handler for aircraft health data loading.
    
    Event structure:
    {
        "dataset": "FD001",  # FD001, FD002, FD003, or FD004
        "data_file": "/path/to/test_FD001.txt",
        "rul_file": "/path/to/RUL_FD001.txt"  # Optional
    }
    """
    logger.info("Starting aircraft health data loading")
    
    try:
        # Get parameters from event
        dataset = event.get("dataset", "FD001")
        data_file = event.get("data_file")
        rul_file = event.get("rul_file")
        
        if not data_file:
            raise AircraftHealthLoaderError("data_file parameter is required")
        
        if not os.path.exists(data_file):
            raise AircraftHealthLoaderError(f"Data file not found: {data_file}")
        
        # Initialize AWS clients
        dynamodb = get_dynamodb_resource()
        s3_client = get_s3_client()
        
        # Load C-MAPSS dataset
        engines = load_cmapss_dataset(data_file, rul_file)
        
        processed_count = 0
        
        # Process each engine
        for unit_num, readings in engines.items():
            # Map engine to aircraft registration
            aircraft_registration = map_engine_to_aircraft(unit_num, dataset)
            
            # Get latest reading
            latest_reading = readings[-1]
            
            # Calculate health indicators
            health_indicators = calculate_health_indicators(
                latest_reading,
                readings
            )
            
            # Store full data to S3
            s3_key = store_health_data_to_s3(
                aircraft_registration,
                readings,
                s3_client,
                HEALTH_DATA_BUCKET
            )
            
            # Store metadata to DynamoDB
            store_health_metadata_to_dynamodb(
                aircraft_registration,
                latest_reading,
                health_indicators,
                s3_key,
                dynamodb,
                AIRCRAFT_HEALTH_TABLE
            )
            
            processed_count += 1
            
            if processed_count % 10 == 0:
                logger.info(f"Processed {processed_count}/{len(engines)} engines")
        
        logger.info("Aircraft health data loading completed successfully")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Aircraft health data loading successful",
                "dataset": dataset,
                "engines_processed": processed_count
            })
        }
        
    except AircraftHealthLoaderError as e:
        logger.error(f"Aircraft health loader error: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "AircraftHealthLoaderError",
                "message": str(e)
            })
        }
    except Exception as e:
        logger.error(f"Unexpected error in aircraft health loading: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "InternalError",
                "message": "An unexpected error occurred"
            })
        }
