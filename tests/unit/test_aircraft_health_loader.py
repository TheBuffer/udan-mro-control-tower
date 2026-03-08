"""Unit tests for aircraft health data loader."""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock

from src.lambdas.aircraft_health_loader import (
    parse_cmapss_line,
    map_engine_to_aircraft,
    calculate_health_indicators,
    store_health_data_to_s3,
    store_health_metadata_to_dynamodb,
    AircraftHealthLoaderError,
    lambda_handler
)


class TestAircraftHealthLoader:
    """Test aircraft health loader functions."""
    
    def test_parse_cmapss_line_valid(self):
        """Test parsing valid C-MAPSS line."""
        line = "1 1 -0.0007 -0.0004 100.0 518.67 641.82 1589.70 1400.60 14.62 21.61 554.36 2388.06 9046.19 1.30 47.47 521.66 2388.02 8138.62 8.4195 0.03 392 2388 100.00 39.06 23.4190"
        
        data = parse_cmapss_line(line)
        
        assert data is not None
        assert data["unit_number"] == 1
        assert data["time_cycles"] == 1
        assert "operational_settings" in data
        assert "sensor_readings" in data
        assert len(data["sensor_readings"]) == 21
    
    def test_parse_cmapss_line_invalid(self):
        """Test parsing invalid C-MAPSS line."""
        line = "1 1 -0.0007"  # Too few values
        
        data = parse_cmapss_line(line)
        
        assert data is None
    
    def test_map_engine_to_aircraft(self):
        """Test mapping engine unit to aircraft registration."""
        reg1 = map_engine_to_aircraft(1, "FD001")
        reg2 = map_engine_to_aircraft(1, "FD001")
        reg3 = map_engine_to_aircraft(2, "FD001")
        
        # Same engine should generate same registration
        assert reg1 == reg2
        assert reg1.startswith("VT-")
        assert len(reg1) == 6  # VT-XXX
        
        # Different engine should generate different registration
        assert reg1 != reg3
    
    def test_calculate_health_indicators_no_history(self):
        """Test health indicator calculation without history."""
        sensor_readings = {
            "sensor_1": 518.67,
            "sensor_3": 1589.70,
            "sensor_10": 1.30
        }
        
        indicators = calculate_health_indicators(sensor_readings, [])
        
        assert "degradation_score" in indicators
        assert "anomaly_detected" in indicators
        assert "confidence" in indicators
        assert 0 <= indicators["degradation_score"] <= 1
    
    def test_calculate_health_indicators_with_history(self):
        """Test health indicator calculation with historical data."""
        baseline = {
            "sensor_3": 1500.0,
            "sensor_10": 1.30
        }
        current = {
            "sensor_3": 1600.0,  # Temperature increased
            "sensor_10": 1.25    # Pressure ratio decreased
        }
        
        indicators = calculate_health_indicators(current, [baseline])
        
        assert indicators["degradation_score"] > 0
        assert 0 <= indicators["degradation_score"] <= 1
    
    def test_store_health_data_to_s3(self, aws_mock):
        """Test storing health data to S3."""
        import boto3
        
        # Create mock S3 bucket
        s3_client = boto3.client("s3", region_name="ap-south-1")
        s3_client.create_bucket(
            Bucket="test-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"}
        )
        
        engine_data = [
            {
                "unit_number": 1,
                "time_cycles": 1,
                "sensor_readings": {"sensor_1": 518.67}
            }
        ]
        
        s3_key = store_health_data_to_s3(
            "VT-ABC",
            engine_data,
            s3_client,
            "test-bucket"
        )
        
        assert s3_key.startswith("aircraft-health/VT-ABC/")
        assert s3_key.endswith(".json")
        
        # Verify data was stored
        response = s3_client.get_object(Bucket="test-bucket", Key=s3_key)
        stored_data = json.loads(response["Body"].read())
        assert len(stored_data) == 1
        assert stored_data[0]["unit_number"] == 1
    
    def test_store_health_metadata_to_dynamodb(self, aws_mock):
        """Test storing health metadata to DynamoDB."""
        import boto3
        
        # Create mock DynamoDB table
        dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
        table = dynamodb.create_table(
            TableName="test-table",
            KeySchema=[
                {"AttributeName": "aircraft_registration", "KeyType": "HASH"},
                {"AttributeName": "timestamp", "KeyType": "RANGE"}
            ],
            AttributeDefinitions=[
                {"AttributeName": "aircraft_registration", "AttributeType": "S"},
                {"AttributeName": "timestamp", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST"
        )
        
        latest_reading = {
            "time_cycles": 100,
            "remaining_useful_life": 50,
            "sensor_readings": {"sensor_1": 518.67},
            "operational_settings": {"setting_1": -0.0007}
        }
        
        health_indicators = {
            "degradation_score": 0.35,
            "anomaly_detected": False,
            "confidence": 0.85
        }
        
        store_health_metadata_to_dynamodb(
            "VT-ABC",
            latest_reading,
            health_indicators,
            "s3://bucket/key",
            dynamodb,
            "test-table"
        )
        
        # Verify data was stored
        response = table.scan()
        assert len(response["Items"]) == 1
        item = response["Items"][0]
        assert item["aircraft_registration"] == "VT-ABC"
        assert float(item["degradation_score"]) == 0.35
    
    @patch("src.lambdas.aircraft_health_loader.os.path.exists")
    @patch("src.lambdas.aircraft_health_loader.load_cmapss_dataset")
    @patch("src.lambdas.aircraft_health_loader.get_dynamodb_resource")
    @patch("src.lambdas.aircraft_health_loader.get_s3_client")
    def test_lambda_handler_success(
        self,
        mock_s3,
        mock_dynamodb,
        mock_load_dataset,
        mock_exists
    ):
        """Test successful Lambda handler execution."""
        # Mock file existence
        mock_exists.return_value = True
        
        # Mock dataset loading
        mock_load_dataset.return_value = {
            1: [
                {
                    "unit_number": 1,
                    "time_cycles": 1,
                    "operational_settings": {"setting_1": -0.0007},
                    "sensor_readings": {"sensor_1": 518.67},
                    "remaining_useful_life": 100
                }
            ]
        }
        
        # Mock AWS clients
        mock_dynamodb_resource = MagicMock()
        mock_dynamodb.return_value = mock_dynamodb_resource
        
        mock_s3_client = MagicMock()
        mock_s3.return_value = mock_s3_client
        
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb_resource.Table.return_value = mock_table
        
        # Execute handler
        event = {
            "dataset": "FD001",
            "data_file": "/tmp/test_FD001.txt"
        }
        
        result = lambda_handler(event, {})
        
        assert result["statusCode"] == 200
        body = json.loads(result["body"])
        assert body["engines_processed"] == 1
    
    def test_lambda_handler_missing_data_file(self):
        """Test Lambda handler with missing data file parameter."""
        event = {}
        
        result = lambda_handler(event, {})
        
        assert result["statusCode"] == 500
        body = json.loads(result["body"])
        assert "error" in body
