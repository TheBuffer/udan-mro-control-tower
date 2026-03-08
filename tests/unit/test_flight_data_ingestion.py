"""Unit tests for flight data ingestion Lambda function."""

import json
import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch, MagicMock
import responses

from src.lambdas.flight_data_ingestion import (
    fetch_flight_data_from_opensky,
    map_opensky_to_flight_operation,
    generate_aircraft_registration_from_icao24,
    validate_aircraft_type,
    store_raw_data_to_s3,
    store_validated_data_to_dynamodb,
    find_nearest_airport,
    find_udan_routes_from_airport,
    FlightDataIngestionError,
    lambda_handler
)
from src.models import FlightOperation, FlightStatus


class TestFlightDataIngestion:
    """Test flight data ingestion functions."""
    
    def test_generate_aircraft_registration(self):
        """Test aircraft registration generation from ICAO24."""
        reg1 = generate_aircraft_registration_from_icao24("800a3c")
        reg2 = generate_aircraft_registration_from_icao24("800a3c")
        reg3 = generate_aircraft_registration_from_icao24("800a3d")
        
        # Same ICAO24 should generate same registration
        assert reg1 == reg2
        assert reg1.startswith("VT-")
        assert len(reg1) == 6  # VT-XXX
        
        # Different ICAO24 should generate different registration
        assert reg1 != reg3
    
    def test_validate_aircraft_type_valid(self):
        """Test aircraft type validation with valid registration."""
        assert validate_aircraft_type("VT-ABC") is True
        assert validate_aircraft_type("VT-XYZ") is True
    
    def test_validate_aircraft_type_invalid(self):
        """Test aircraft type validation with invalid registration."""
        assert validate_aircraft_type("ABC123") is False
        assert validate_aircraft_type("N12345") is False
    
    def test_find_nearest_airport(self):
        """Test finding nearest airport from coordinates."""
        airport_database = {
            "VIDP": {
                "latitude": 28.5562,
                "longitude": 77.1000,
                "tier": 1
            },
            "VABB": {
                "latitude": 19.0896,
                "longitude": 72.8656,
                "tier": 1
            }
        }
        
        # Position near Delhi airport
        nearest = find_nearest_airport(28.5562, 77.1025, airport_database)
        assert nearest == "VIDP"
        
        # Position far from any airport
        nearest = find_nearest_airport(0.0, 0.0, airport_database, max_distance_km=10.0)
        assert nearest is None
    
    def test_find_udan_routes_from_airport(self):
        """Test finding UDAN routes from an airport."""
        udan_routes = {
            "UDAN-001": {"origin": "VIDP", "destination": "VABM", "operator": "IndiGo"},
            "UDAN-002": {"origin": "VIDP", "destination": "VARK", "operator": "Air India"},
            "UDAN-003": {"origin": "VABB", "destination": "VAPO", "operator": "SpiceJet"}
        }
        
        routes_from_delhi = find_udan_routes_from_airport("VIDP", udan_routes)
        assert len(routes_from_delhi) == 2
        assert all(r["origin"] == "VIDP" for r in routes_from_delhi)
        
        routes_from_mumbai = find_udan_routes_from_airport("VABB", udan_routes)
        assert len(routes_from_mumbai) == 1
    
    @responses.activate
    def test_fetch_flight_data_from_opensky_success(self):
        """Test successful fetch from OpenSky API."""
        # Mock OpenSky API response
        mock_response = {
            "time": 1709452800,
            "states": [
                [
                    "abc123",  # icao24
                    "AI123   ",  # callsign
                    "India",  # origin_country
                    1709452800,  # time_position
                    1709452800,  # last_contact
                    77.1025,  # longitude
                    28.5562,  # latitude
                    10000,  # baro_altitude
                    False,  # on_ground
                    250.5,  # velocity
                    90.0,  # true_track
                    0.0,  # vertical_rate
                    None,  # sensors
                    10100,  # geo_altitude
                    "1234",  # squawk
                    False,  # spi
                    0  # position_source
                ]
            ]
        }
        
        responses.add(
            responses.GET,
            "https://opensky-network.org/api/states/all",
            json=mock_response,
            status=200
        )
        
        flights = fetch_flight_data_from_opensky()
        
        assert len(flights) == 1
        assert flights[0]["icao24"] == "abc123"
        assert flights[0]["callsign"] == "AI123"
    
    @responses.activate
    def test_fetch_flight_data_from_opensky_api_error(self):
        """Test handling of API errors."""
        responses.add(
            responses.GET,
            "https://opensky-network.org/api/states/all",
            json={"error": "API error"},
            status=500
        )
        
        with pytest.raises(FlightDataIngestionError):
            fetch_flight_data_from_opensky()
    
    def test_map_opensky_to_flight_operation(self):
        """Test mapping OpenSky data to FlightOperation."""
        opensky_data = {
            "icao24": "800a3c",
            "callsign": "AI123",
            "origin_country": "India",
            "last_contact": 1709452800,
            "on_ground": True,  # Aircraft is grounded
            "latitude": 28.5562,  # Near Delhi airport
            "longitude": 77.1025
        }
        
        udan_routes = {
            "UDAN-001": {
                "route_id": "UDAN-001",
                "origin": "VIDP",
                "destination": "VABM"
            }
        }
        
        airport_database = {
            "VIDP": {
                "name": "Indira Gandhi International Airport",
                "city": "Delhi",
                "latitude": 28.5562,
                "longitude": 77.1000,
                "tier": 1,
                "has_mro_facility": True,
                "mro_capabilities": ["heavy_maintenance", "engine_overhaul"],
                "is_udan_airport": False
            }
        }
        
        flight_op = map_opensky_to_flight_operation(opensky_data, udan_routes, airport_database)
        
        assert flight_op is not None
        assert flight_op.aircraft_registration.startswith("VT-")
        assert flight_op.status == FlightStatus.ARRIVED  # Grounded
        assert flight_op.origin_airport == "VIDP"  # Identified from position
        assert flight_op.data_source == "opensky_network"
    
    def test_map_opensky_to_flight_operation_no_icao24(self):
        """Test mapping fails gracefully without ICAO24."""
        opensky_data = {
            "icao24": None,
            "on_ground": False
        }
        
        flight_op = map_opensky_to_flight_operation(opensky_data, {}, {})
        
        assert flight_op is None
    
    def test_store_raw_data_to_s3(self, aws_mock):
        """Test storing raw data to S3."""
        import boto3
        
        # Create mock S3 bucket
        s3_client = boto3.client("s3", region_name="ap-south-1")
        s3_client.create_bucket(
            Bucket="test-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"}
        )
        
        data = [{"test": "data"}]
        
        s3_key = store_raw_data_to_s3(data, s3_client, "test-bucket")
        
        assert s3_key.startswith("flight-ops/")
        assert s3_key.endswith(".json")
        
        # Verify data was stored
        response = s3_client.get_object(Bucket="test-bucket", Key=s3_key)
        stored_data = json.loads(response["Body"].read())
        assert stored_data == data
    
    def test_store_validated_data_to_dynamodb(self, aws_mock):
        """Test storing validated data to DynamoDB."""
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
        
        flight_ops = [
            FlightOperation(
                flight_number="AI123",
                aircraft_registration="VT-ABC",
                origin_airport="VIDP",
                destination_airport="VABM",
                scheduled_departure=datetime.now(timezone.utc),
                scheduled_arrival=datetime.now(timezone.utc),
                status=FlightStatus.SCHEDULED
            )
        ]
        
        count = store_validated_data_to_dynamodb(flight_ops, dynamodb, "test-table")
        
        assert count == 1
        
        # Verify data was stored
        response = table.scan()
        assert len(response["Items"]) == 1
    
    @patch("src.lambdas.flight_data_ingestion.get_dynamodb_resource")
    @patch("src.lambdas.flight_data_ingestion.get_s3_client")
    @patch("src.lambdas.flight_data_ingestion.get_eventbridge_client")
    @patch("src.lambdas.flight_data_ingestion.fetch_flight_data_from_opensky")
    @patch("src.lambdas.flight_data_ingestion.load_airport_database")
    def test_lambda_handler_success(
        self,
        mock_load_airports,
        mock_fetch,
        mock_eventbridge,
        mock_s3,
        mock_dynamodb
    ):
        """Test successful Lambda handler execution."""
        # Mock fetch returning flight data
        mock_fetch.return_value = [
            {
                "icao24": "800a3c",
                "callsign": "AI123",
                "origin_country": "India",
                "last_contact": 1709452800,
                "on_ground": True,
                "latitude": 28.5562,
                "longitude": 77.1025
            }
        ]
        
        # Mock airport database
        mock_load_airports.return_value = {
            "VIDP": {
                "name": "Indira Gandhi International Airport",
                "city": "Delhi",
                "latitude": 28.5562,
                "longitude": 77.1000,
                "tier": 1,
                "has_mro_facility": True,
                "mro_capabilities": ["heavy_maintenance"],
                "is_udan_airport": False
            }
        }
        
        # Mock AWS clients
        mock_dynamodb_resource = MagicMock()
        mock_dynamodb.return_value = mock_dynamodb_resource
        
        mock_s3_client = MagicMock()
        mock_s3.return_value = mock_s3_client
        
        mock_eventbridge_client = MagicMock()
        mock_eventbridge.return_value = mock_eventbridge_client
        # Mock EventBridge put_events response
        mock_eventbridge_client.put_events.return_value = {
            "FailedEntryCount": 0,
            "Entries": []
        }
        
        # Mock DynamoDB table operations
        mock_table = MagicMock()
        mock_dynamodb_resource.Table.return_value = mock_table
        mock_table.scan.return_value = {"Items": []}
        
        # Execute handler
        result = lambda_handler({}, {})
        
        assert result["statusCode"] == 200
        body = json.loads(result["body"])
        assert "flights_processed" in body
        assert body["grounded_aircraft"] == 1
    
    @patch("src.lambdas.flight_data_ingestion.get_dynamodb_resource")
    @patch("src.lambdas.flight_data_ingestion.get_s3_client")
    @patch("src.lambdas.flight_data_ingestion.get_eventbridge_client")
    @patch("src.lambdas.flight_data_ingestion.fetch_flight_data_from_opensky")
    def test_lambda_handler_no_data(
        self,
        mock_fetch,
        mock_eventbridge_client,
        mock_s3_client,
        mock_dynamodb_resource
    ):
        """Test Lambda handler with no flight data."""
        mock_fetch.return_value = []
        
        # Mock DynamoDB table operations
        mock_table = MagicMock()
        mock_dynamodb_resource.Table.return_value = mock_table
        mock_table.scan.return_value = {"Items": []}
        
        result = lambda_handler({}, {})
        
        assert result["statusCode"] == 200
        body = json.loads(result["body"])
        assert body["message"] == "No flight data available"
    
    @patch("src.lambdas.flight_data_ingestion.get_dynamodb_resource")
    @patch("src.lambdas.flight_data_ingestion.get_s3_client")
    @patch("src.lambdas.flight_data_ingestion.get_eventbridge_client")
    @patch("src.lambdas.flight_data_ingestion.fetch_flight_data_from_opensky")
    def test_lambda_handler_error(
        self,
        mock_fetch,
        mock_eventbridge_client,
        mock_s3_client,
        mock_dynamodb_resource
    ):
        """Test Lambda handler error handling."""
        mock_fetch.side_effect = FlightDataIngestionError("Test error")
        
        # Mock DynamoDB table operations
        mock_table = MagicMock()
        mock_dynamodb_resource.Table.return_value = mock_table
        mock_table.scan.return_value = {"Items": []}
        
        result = lambda_handler({}, {})
        
        assert result["statusCode"] == 500
        body = json.loads(result["body"])
        assert "error" in body
