"""
Lambda function for flight operations data ingestion.

This function:
1. Fetches flight data from public APIs (OpenSky Network)
2. Validates data using Pydantic schemas
3. Enriches with UDAN route metadata
4. Stores raw data to S3
5. Stores validated data to DynamoDB
6. Publishes FlightDataUpdated event to EventBridge
"""

import json
import os
import random
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Any

import boto3
import requests
from botocore.exceptions import ClientError

from src.models.grounded_aircraft import GroundedAircraft
from src.utils import get_logger, get_dynamodb_resource, get_s3_client, get_eventbridge_client

logger = get_logger(__name__)

# Environment variables
GROUNDED_AIRCRAFT_TABLE = os.getenv("GROUNDED_AIRCRAFT_TABLE", "GroundedAircraft")
UDAN_ROUTES_TABLE = os.getenv("UDAN_ROUTES_TABLE", "UDANRoutes")
AIRPORT_METADATA_TABLE = os.getenv("AIRPORT_METADATA_TABLE", "AirportMetadata")
AIRCRAFT_ENGINE_MAPPING_TABLE = os.getenv("AIRCRAFT_ENGINE_MAPPING_TABLE", "AircraftEngineMapping")
AIRCRAFT_HEALTH_TABLE = os.getenv("AIRCRAFT_HEALTH_TABLE", "AircraftHealth")
RAW_DATA_BUCKET = os.getenv("RAW_DATA_BUCKET", "udan-mro-raw")
EVENT_BUS_NAME = os.getenv("EVENT_BUS_NAME", "default")
CMAPSS_DATA_PATH = os.getenv("CMAPSS_DATA_PATH", "CMAPSSData")

# OpenSky Network API endpoint
OPENSKY_API_BASE = "https://opensky-network.org/api"


class FlightDataIngestionError(Exception):
    """Custom exception for flight data ingestion errors."""
    pass


def load_cached_flight_data() -> List[Dict[str, Any]]:
    """
    Load cached flight data from S3 as fallback when OpenSky API is unavailable.
    
    Returns:
        List of cached flight state dictionaries, or empty list if cache unavailable
    """
    try:
        s3_client = get_s3_client()
        cache_key = "flight-cache/latest.json"
        
        logger.info(f"Loading cached flight data from S3: {cache_key}")
        
        response = s3_client.get_object(
            Bucket=RAW_DATA_BUCKET,
            Key=cache_key
        )
        
        cached_data = json.loads(response['Body'].read().decode('utf-8'))
        logger.info(f"Loaded {len(cached_data)} flights from cache")
        return cached_data
        
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', '')
        if error_code == 'NoSuchKey':
            logger.warning("No cached flight data available - this is the first run")
        else:
            logger.error(f"Failed to load cached flight data: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error loading cache: {e}")
        return []


def save_cached_flight_data(flights: List[Dict[str, Any]]) -> bool:
    """
    Save successful flight data response to S3 cache for future fallback.
    
    Args:
        flights: List of flight state dictionaries from OpenSky API
    
    Returns:
        True if cache saved successfully, False otherwise
    """
    try:
        s3_client = get_s3_client()
        cache_key = "flight-cache/latest.json"
        
        logger.info(f"Saving {len(flights)} flights to cache: {cache_key}")
        
        s3_client.put_object(
            Bucket=RAW_DATA_BUCKET,
            Key=cache_key,
            Body=json.dumps(flights, default=str),
            ContentType="application/json",
            Metadata={
                "cached_at": datetime.now(timezone.utc).isoformat(),
                "flight_count": str(len(flights))
            }
        )
        
        logger.info("Cache updated successfully")
        return True
        
    except ClientError as e:
        logger.error(f"Failed to save cache: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error saving cache: {e}")
        return False


def fetch_flight_data_from_opensky(
    bbox: Optional[tuple] = None,
    time_window: int = 3600,
    max_retries: int = 1  # Single attempt with fallback
) -> List[Dict[str, Any]]:
    """
    Fetch flight data from OpenSky Network API with S3 cache fallback.
    
    Args:
        bbox: Bounding box (min_lat, max_lat, min_lon, max_lon) for India region
        time_window: Time window in seconds (default 1 hour)
        max_retries: Maximum number of retry attempts (default 1)
    
    Returns:
        List of flight state dictionaries
    """
    # Default to India bounding box if not provided
    if bbox is None:
        # India approximate bounding box
        bbox = (6.0, 37.0, 68.0, 97.0)
    
    min_lat, max_lat, min_lon, max_lon = bbox
    
    # OpenSky API endpoint for states
    url = f"{OPENSKY_API_BASE}/states/all"
    params = {
        "lamin": min_lat,
        "lamax": max_lat,
        "lomin": min_lon,
        "lomax": max_lon
    }
    
    try:
        logger.info(f"Attempting to fetch flight data from OpenSky API: {url}")
        
        # Single attempt with 30s timeout
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if not data or "states" not in data:
            logger.warning("No flight data returned from OpenSky API, will use cache")
            return load_cached_flight_data()
        
        # Parse OpenSky state vectors
        flights = []
        for state in data.get("states", []):
            if len(state) < 17:
                continue
            
            flight_data = {
                "icao24": state[0],
                "callsign": state[1].strip() if state[1] else None,
                "origin_country": state[2],
                "time_position": state[3],
                "last_contact": state[4],
                "longitude": state[5],
                "latitude": state[6],
                "baro_altitude": state[7],
                "on_ground": state[8],
                "velocity": state[9],
                "true_track": state[10],
                "vertical_rate": state[11],
                "sensors": state[12],
                "geo_altitude": state[13],
                "squawk": state[14],
                "spi": state[15],
                "position_source": state[16]
            }
            flights.append(flight_data)
        
        logger.info(f"Successfully fetched {len(flights)} flights from OpenSky API")
        
        # Cache the successful response to S3
        save_cached_flight_data(flights)
        
        return flights
        
    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
        logger.warning(f"OpenSky API timeout/connection error: {e}")
        logger.info("Falling back to cached flight data from S3")
        return load_cached_flight_data()
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching data from OpenSky API: {e}")
        raise FlightDataIngestionError(f"API request failed: {e}")
    except Exception as e:
        logger.error(f"Unexpected error fetching flight data: {e}")
        raise FlightDataIngestionError(f"Unexpected error: {e}")


def map_opensky_to_grounded_aircraft(
    opensky_data: Dict[str, Any],
    udan_routes: Dict[str, Any],
    airport_database: Dict[str, Any]
) -> Optional[GroundedAircraft]:
    """
    Map OpenSky data to GroundedAircraft model.
    
    Args:
        opensky_data: Raw data from OpenSky API
        udan_routes: UDAN route metadata for enrichment
        airport_database: Database of airports with coordinates
    
    Returns:
        GroundedAircraft instance or None if not grounded or mapping fails
    """
    try:
        # Extract ICAO24 (unique aircraft identifier)
        icao24 = opensky_data.get("icao24")
        if not icao24:
            logger.debug("Skipping flight without ICAO24")
            return None
        
        # Use ICAO24 as the primary aircraft identifier
        # Map to Indian registration format (VT-XXX)
        aircraft_registration = generate_aircraft_registration_from_icao24(icao24)
        
        # Extract position and ground status
        latitude = opensky_data.get("latitude")
        longitude = opensky_data.get("longitude")
        on_ground = opensky_data.get("on_ground", False)
        
        # Skip aircraft without position data
        if latitude is None or longitude is None:
            logger.debug(f"Skipping aircraft {icao24} without position data")
            return None
        
        # ONLY process grounded aircraft - skip airborne aircraft entirely
        if not on_ground:
            logger.debug(f"Skipping airborne aircraft {icao24} - only tracking grounded aircraft")
            return None
        
        # Aircraft is on ground - find nearest airport
        current_airport = find_nearest_airport(latitude, longitude, airport_database)
        if not current_airport:
            logger.debug(f"Aircraft {icao24} on ground but no nearby airport found")
            return None
        
        # Get airport tier for logging
        airport_tier = airport_database[current_airport].get("tier", "Unknown")
        airport_name = airport_database[current_airport].get("name", current_airport)
        
        logger.info(
            f"Aircraft {aircraft_registration} (ICAO24: {icao24}) grounded at "
            f"{current_airport} ({airport_name}) - Tier {airport_tier}"
        )
        
        # Create timestamps
        last_contact = opensky_data.get("last_contact")
        timestamp = datetime.fromtimestamp(last_contact, tz=timezone.utc) if last_contact else datetime.now(timezone.utc)
        
        # For grounded aircraft, find potential UDAN routes from current airport
        route_id = None
        # Find UDAN routes originating from this airport
        potential_routes = find_udan_routes_from_airport(current_airport, udan_routes)
        if potential_routes:
            # For now, just mark that UDAN routes are available
            # Dispatch advisor will use this to suggest destinations
            logger.info(f"Found {len(potential_routes)} UDAN routes from {current_airport}")
        
        grounded_aircraft = GroundedAircraft(
            aircraft_registration=aircraft_registration,
            icao24=icao24,
            current_airport=current_airport,
            latitude=latitude,
            longitude=longitude,
            last_contact=timestamp,
            route_id=route_id,
            data_source="opensky_network",
            timestamp=timestamp
        )
        
        return grounded_aircraft
        
    except Exception as e:
        logger.warning(f"Failed to map OpenSky data to GroundedAircraft: {e}")
        return None


def generate_aircraft_registration_from_icao24(icao24: str) -> str:
    """
    Generate aircraft registration from ICAO24 address.
    
    ICAO24 is a unique 24-bit identifier assigned to each aircraft.
    For Indian aircraft, we map to VT-XXX format registrations.
    
    Args:
        icao24: ICAO24 address (6 hex characters)
    
    Returns:
        Aircraft registration in VT-XXX format
    """
    # Use hash of ICAO24 to generate consistent registration
    hash_val = int(icao24, 16) % 26**3
    
    # Convert to three letters
    letters = ""
    for _ in range(3):
        letters = chr(65 + (hash_val % 26)) + letters
        hash_val //= 26
    
    return f"VT-{letters}"


def find_nearest_airport(
    latitude: float,
    longitude: float,
    airport_database: Dict[str, Any],
    max_distance_km: float = 10.0
) -> Optional[str]:
    """
    Find nearest airport to given coordinates.
    
    Args:
        latitude: Aircraft latitude
        longitude: Aircraft longitude
        airport_database: Database of airports with coordinates
        max_distance_km: Maximum distance to consider (default 10km)
    
    Returns:
        Airport ICAO code if found within max_distance, None otherwise
    """
    from math import radians, sin, cos, sqrt, atan2
    
    def haversine_distance(lat1, lon1, lat2, lon2):
        """Calculate distance between two points using Haversine formula."""
        R = 6371  # Earth radius in kilometers
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c
    
    nearest_airport = None
    min_distance = max_distance_km
    
    for airport_code, airport_data in airport_database.items():
        airport_lat = airport_data.get("latitude")
        airport_lon = airport_data.get("longitude")
        
        if airport_lat is None or airport_lon is None:
            continue
        
        distance = haversine_distance(latitude, longitude, airport_lat, airport_lon)
        
        if distance < min_distance:
            min_distance = distance
            nearest_airport = airport_code
    
    if nearest_airport:
        logger.debug(f"Found nearest airport {nearest_airport} at {min_distance:.2f}km")
    
    return nearest_airport


def find_udan_routes_from_airport(
    origin_airport: str,
    udan_routes: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Find all UDAN routes originating from given airport.
    
    Args:
        origin_airport: Origin airport ICAO code
        udan_routes: Dictionary of UDAN routes
    
    Returns:
        List of UDAN routes from this airport
    """
    routes = []
    for route_id, route_data in udan_routes.items():
        if route_data.get("origin") == origin_airport:
            routes.append({
                "route_id": route_id,
                "destination": route_data.get("destination"),
                "operator": route_data.get("operator"),
                **route_data
            })
    return routes


def find_udan_route(
    origin: str,
    destination: str,
    udan_routes: Dict[str, Any]
) -> Optional[str]:
    """
    Find UDAN route ID for given origin-destination pair.
    
    Args:
        origin: Origin airport ICAO code
        destination: Destination airport ICAO code
        udan_routes: Dictionary of UDAN routes
    
    Returns:
        Route ID if found, None otherwise
    """
    for route_id, route_data in udan_routes.items():
        if (route_data.get("origin") == origin and 
            route_data.get("destination") == destination):
            return route_id
    return None


def validate_aircraft_type(aircraft_registration: str) -> bool:
    """
    Validate aircraft type against supported configurations.
    
    For demo purposes, accepts all VT-XXX registrations.
    In production, this would query aircraft registry.
    """
    # Check registration format
    if not aircraft_registration.startswith("VT-"):
        return False
    
    # For demo, all VT- registrations are valid
    # In production, check against aircraft registry
    return True


def enrich_with_udan_metadata(
    grounded_aircraft: GroundedAircraft,
    udan_routes: Dict[str, Any]
) -> GroundedAircraft:
    """
    Enrich grounded aircraft with UDAN route metadata.
    
    Args:
        grounded_aircraft: GroundedAircraft instance
        udan_routes: UDAN route metadata
    
    Returns:
        Enriched GroundedAircraft
    """
    if grounded_aircraft.route_id and grounded_aircraft.route_id in udan_routes:
        route_data = udan_routes[grounded_aircraft.route_id]
        # Add any additional enrichment here
        logger.debug(f"Enriched aircraft with UDAN route: {grounded_aircraft.route_id}")
    
    return grounded_aircraft


def store_raw_data_to_s3(
    data: List[Dict[str, Any]],
    s3_client,
    bucket: str
) -> str:
    """
    Store raw flight data to S3 with date partitioning.
    
    Args:
        data: Raw flight data
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
    
    Returns:
        S3 key where data was stored
    """
    now = datetime.now(timezone.utc)
    
    # Create partitioned path: flight-ops/YYYY/MM/DD/HH/batch-{uuid}.json
    s3_key = (
        f"flight-ops/{now.year:04d}/{now.month:02d}/{now.day:02d}/"
        f"{now.hour:02d}/batch-{uuid.uuid4()}.json"
    )
    
    try:
        s3_client.put_object(
            Bucket=bucket,
            Key=s3_key,
            Body=json.dumps(data, default=str),
            ContentType="application/json",
            Metadata={
                "ingestion_timestamp": now.isoformat(),
                "record_count": str(len(data))
            }
        )
        logger.info(f"Stored raw data to S3: s3://{bucket}/{s3_key}")
        return s3_key
        
    except ClientError as e:
        logger.error(f"Failed to store raw data to S3: {e}")
        raise FlightDataIngestionError(f"S3 storage failed: {e}")


def store_validated_data_to_dynamodb(
    grounded_aircraft_list: List[GroundedAircraft],
    dynamodb_resource,
    table_name: str
) -> int:
    """
    Store validated grounded aircraft to DynamoDB.
    
    Args:
        grounded_aircraft_list: List of validated GroundedAircraft instances
        dynamodb_resource: Boto3 DynamoDB resource
        table_name: DynamoDB table name
    
    Returns:
        Number of records stored
    """
    table = dynamodb_resource.Table(table_name)
    stored_count = 0
    
    try:
        with table.batch_writer() as batch:
            for aircraft in grounded_aircraft_list:
                item = aircraft.model_dump()
                # Convert datetime objects to ISO strings and floats to Decimal
                for key, value in item.items():
                    if isinstance(value, datetime):
                        item[key] = value.isoformat()
                    elif isinstance(value, float):
                        item[key] = Decimal(str(value))
                
                # Add TTL (90 days from now)
                ttl = int((datetime.now(timezone.utc).timestamp() + 90 * 24 * 3600))
                item["ttl"] = ttl
                
                batch.put_item(Item=item)
                stored_count += 1
        
        logger.info(f"Stored {stored_count} grounded aircraft to DynamoDB")
        return stored_count
        
    except ClientError as e:
        logger.error(f"Failed to store data to DynamoDB: {e}")
        raise FlightDataIngestionError(f"DynamoDB storage failed: {e}")


def publish_flight_data_updated_event(
    grounded_aircraft_list: List[GroundedAircraft],
    eventbridge_client,
    event_bus_name: str
) -> None:
    """
    Publish GroundedAircraftUpdated event to EventBridge.
    
    Args:
        grounded_aircraft_list: List of grounded aircraft
        eventbridge_client: Boto3 EventBridge client
        event_bus_name: EventBridge event bus name
    """
    try:
        entries = []
        for aircraft in grounded_aircraft_list:
            entry = {
                "Source": "udan.mro.flight-ingestion",
                "DetailType": "GroundedAircraftUpdated",
                "Detail": json.dumps({
                    "aircraft_registration": aircraft.aircraft_registration,
                    "icao24": aircraft.icao24,
                    "current_airport": aircraft.current_airport,
                    "timestamp": aircraft.timestamp.isoformat(),
                    "route_id": aircraft.route_id
                }),
                "EventBusName": event_bus_name
            }
            entries.append(entry)
        
        # EventBridge allows max 10 entries per request
        for i in range(0, len(entries), 10):
            batch = entries[i:i+10]
            response = eventbridge_client.put_events(Entries=batch)
            
            failed_count = response.get("FailedEntryCount", 0)
            if failed_count > 0:
                logger.warning(f"{failed_count} events failed to publish")
        
        logger.info(f"Published {len(entries)} GroundedAircraftUpdated events")
        
    except ClientError as e:
        logger.error(f"Failed to publish events to EventBridge: {e}")
        # Don't raise exception - event publishing is non-critical


def load_udan_routes(dynamodb_resource, table_name: str) -> Dict[str, Any]:
    """
    Load UDAN routes from DynamoDB.
    
    Args:
        dynamodb_resource: Boto3 DynamoDB resource
        table_name: DynamoDB table name
    
    Returns:
        Dictionary of UDAN routes
    """
    table = dynamodb_resource.Table(table_name)
    
    try:
        response = table.scan()
        routes = {}
        for item in response.get("Items", []):
            routes[item["route_id"]] = item
        
        logger.info(f"Loaded {len(routes)} UDAN routes")
        return routes
        
    except ClientError as e:
        logger.warning(f"Failed to load UDAN routes: {e}")
        return {}


def load_airport_database(dynamodb_resource, table_name: str) -> Dict[str, Any]:
    """
    Load airport database from DynamoDB.
    
    Args:
        dynamodb_resource: Boto3 DynamoDB resource
        table_name: DynamoDB table name
    
    Returns:
        Dictionary of airports with coordinates and tier information
    """
    table = dynamodb_resource.Table(table_name)
    
    try:
        response = table.scan()
        airports = {}
        for item in response.get("Items", []):
            # Convert DynamoDB set to list for mro_capabilities
            mro_capabilities = item.get("mro_capabilities", set())
            if isinstance(mro_capabilities, set):
                mro_capabilities = list(mro_capabilities)
            
            airports[item["icao_code"]] = {
                "iata_code": item.get("iata_code"),
                "name": item.get("name"),
                "city": item.get("city"),
                "state": item.get("state"),
                "latitude": float(item.get("latitude", 0)),
                "longitude": float(item.get("longitude", 0)),
                "elevation_ft": item.get("elevation_ft", 0),
                "airport_type": item.get("airport_type"),
                "tier": int(item.get("tier", 3)),  # Default to Tier 3 if not specified
                "has_mro_facility": item.get("has_mro_facility", False),
                "mro_capabilities": mro_capabilities,
                "runway_count": item.get("runway_count", 1),
                "is_international": item.get("is_international", False),
                "is_udan_airport": item.get("is_udan_airport", False)
            }
        
        logger.info(f"Loaded {len(airports)} airports")
        return airports
        
    except ClientError as e:
        logger.warning(f"Failed to load airport database: {e}")
        # Return default airport database for demo
        return get_default_airport_database()


def get_default_airport_database() -> Dict[str, Any]:
    """
    Get default airport database with major Indian airports.
    
    This is a fallback when DynamoDB table is not available.
    Matches the schema from populate_airport_metadata.py
    
    Returns:
        Dictionary of airports with coordinates and tier information
    """
    return {
        # ===== TIER 1: Major Hubs with Full MRO =====
        "VIDP": {
            "iata_code": "DEL",
            "name": "Indira Gandhi International Airport",
            "city": "Delhi",
            "state": "Delhi",
            "latitude": 28.5562,
            "longitude": 77.1000,
            "elevation_ft": 777,
            "airport_type": "large_airport",
            "tier": 1,
            "has_mro_facility": True,
            "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
            "runway_count": 3,
            "is_international": True,
            "is_udan_airport": False
        },
        "VABB": {
            "iata_code": "BOM",
            "name": "Chhatrapati Shivaji Maharaj International Airport",
            "city": "Mumbai",
            "state": "Maharashtra",
            "latitude": 19.0896,
            "longitude": 72.8656,
            "elevation_ft": 39,
            "airport_type": "large_airport",
            "tier": 1,
            "has_mro_facility": True,
            "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
            "runway_count": 2,
            "is_international": True,
            "is_udan_airport": False
        },
        "VOBL": {
            "iata_code": "BLR",
            "name": "Kempegowda International Airport",
            "city": "Bangalore",
            "state": "Karnataka",
            "latitude": 13.1979,
            "longitude": 77.7063,
            "elevation_ft": 3000,
            "airport_type": "large_airport",
            "tier": 1,
            "has_mro_facility": True,
            "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
            "runway_count": 2,
            "is_international": True,
            "is_udan_airport": False
        },
        "VOMM": {
            "iata_code": "MAA",
            "name": "Chennai International Airport",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "latitude": 12.9941,
            "longitude": 80.1709,
            "elevation_ft": 52,
            "airport_type": "large_airport",
            "tier": 1,
            "has_mro_facility": True,
            "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
            "runway_count": 2,
            "is_international": True,
            "is_udan_airport": False
        },
        "VECC": {
            "iata_code": "CCU",
            "name": "Netaji Subhas Chandra Bose International Airport",
            "city": "Kolkata",
            "state": "West Bengal",
            "latitude": 22.6547,
            "longitude": 88.4467,
            "elevation_ft": 16,
            "airport_type": "large_airport",
            "tier": 1,
            "has_mro_facility": True,
            "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
            "runway_count": 2,
            "is_international": True,
            "is_udan_airport": False
        },
        
        # ===== TIER 2: Regional Airports with Limited MRO =====
        "VAPO": {
            "iata_code": "PNQ",
            "name": "Pune Airport",
            "city": "Pune",
            "state": "Maharashtra",
            "latitude": 18.5821,
            "longitude": 73.9197,
            "elevation_ft": 1942,
            "airport_type": "medium_airport",
            "tier": 2,
            "has_mro_facility": True,
            "mro_capabilities": ["line_maintenance", "routine_inspections", "minor_repairs"],
            "runway_count": 1,
            "is_international": True,
            "is_udan_airport": True
        },
        "VABP": {
            "iata_code": "PAT",
            "name": "Jay Prakash Narayan International Airport",
            "city": "Patna",
            "state": "Bihar",
            "latitude": 25.5913,
            "longitude": 85.0880,
            "elevation_ft": 170,
            "airport_type": "medium_airport",
            "tier": 2,
            "has_mro_facility": True,
            "mro_capabilities": ["line_maintenance", "routine_inspections", "minor_repairs"],
            "runway_count": 1,
            "is_international": True,
            "is_udan_airport": True
        },
        "VAGO": {
            "iata_code": "GOI",
            "name": "Dabolim Airport",
            "city": "Goa",
            "state": "Goa",
            "latitude": 15.3808,
            "longitude": 73.8314,
            "elevation_ft": 184,
            "airport_type": "medium_airport",
            "tier": 2,
            "has_mro_facility": True,
            "mro_capabilities": ["line_maintenance", "routine_inspections", "minor_repairs"],
            "runway_count": 1,
            "is_international": True,
            "is_udan_airport": False
        },
        "VABV": {
            "iata_code": "BDQ",
            "name": "Vadodara Airport",
            "city": "Vadodara",
            "state": "Gujarat",
            "latitude": 22.3362,
            "longitude": 73.2263,
            "elevation_ft": 129,
            "airport_type": "medium_airport",
            "tier": 2,
            "has_mro_facility": True,
            "mro_capabilities": ["line_maintenance", "routine_inspections"],
            "runway_count": 1,
            "is_international": False,
            "is_udan_airport": True
        },
        
        # ===== TIER 3: UDAN Airports with Minimal/No MRO =====
        "VABM": {
            "iata_code": "IXD",
            "name": "Bamrauli Airport",
            "city": "Prayagraj",
            "state": "Uttar Pradesh",
            "latitude": 25.4401,
            "longitude": 81.7339,
            "elevation_ft": 322,
            "airport_type": "small_airport",
            "tier": 3,
            "has_mro_facility": False,
            "mro_capabilities": [],
            "runway_count": 1,
            "is_international": False,
            "is_udan_airport": True
        },
        "VARK": {
            "iata_code": "RRK",
            "name": "Rourkela Airport",
            "city": "Rourkela",
            "state": "Odisha",
            "latitude": 22.2567,
            "longitude": 84.8147,
            "elevation_ft": 659,
            "airport_type": "small_airport",
            "tier": 3,
            "has_mro_facility": False,
            "mro_capabilities": [],
            "runway_count": 1,
            "is_international": False,
            "is_udan_airport": True
        },
        "VAUD": {
            "iata_code": "UDR",
            "name": "Maharana Pratap Airport",
            "city": "Udaipur",
            "state": "Rajasthan",
            "latitude": 24.6177,
            "longitude": 73.8961,
            "elevation_ft": 1684,
            "airport_type": "small_airport",
            "tier": 3,
            "has_mro_facility": False,
            "mro_capabilities": [],
            "runway_count": 1,
            "is_international": False,
            "is_udan_airport": True
        },
    }


def check_aircraft_engine_mapping(
    aircraft_registration: str,
    dynamodb_resource,
    table_name: str
) -> Optional[Dict[str, Any]]:
    """
    Check if aircraft already has a CMAPSS engine mapping.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        dynamodb_resource: Boto3 DynamoDB resource
        table_name: AircraftEngineMapping table name
    
    Returns:
        Mapping record if exists, None otherwise
    """
    table = dynamodb_resource.Table(table_name)
    
    try:
        response = table.get_item(
            Key={"aircraft_registration": aircraft_registration}
        )
        
        if "Item" in response:
            logger.debug(f"Found existing mapping for {aircraft_registration}: engine unit {response['Item'].get('engine_unit_id')}")
            return response["Item"]
        
        return None
        
    except ClientError as e:
        logger.warning(f"Error checking aircraft mapping: {e}")
        return None


def get_available_cmapss_engines(
    dynamodb_resource,
    mapping_table_name: str,
    dataset: str = "FD001"
) -> List[int]:
    """
    Get list of available (unassigned) CMAPSS engine units.
    
    Args:
        dynamodb_resource: Boto3 DynamoDB resource
        mapping_table_name: AircraftEngineMapping table name
        dataset: CMAPSS dataset name (FD001, FD002, FD003, FD004)
    
    Returns:
        List of available engine unit IDs
    """
    # CMAPSS datasets have different numbers of engines
    dataset_sizes = {
        "FD001": 100,  # train_FD001 has 100 engines
        "FD002": 260,  # train_FD002 has 260 engines
        "FD003": 100,  # train_FD003 has 100 engines
        "FD004": 249   # train_FD004 has 249 engines
    }
    
    total_engines = dataset_sizes.get(dataset, 100)
    all_engines = set(range(1, total_engines + 1))
    
    # Query all existing mappings for this dataset
    table = dynamodb_resource.Table(mapping_table_name)
    
    try:
        response = table.scan(
            FilterExpression="dataset = :dataset",
            ExpressionAttributeValues={":dataset": dataset}
        )
        
        assigned_engines = {item["engine_unit_id"] for item in response.get("Items", [])}
        available_engines = list(all_engines - assigned_engines)
        
        logger.info(f"Dataset {dataset}: {len(available_engines)}/{total_engines} engines available")
        return available_engines
        
    except ClientError as e:
        logger.warning(f"Error querying available engines: {e}")
        # Return all engines if query fails
        return list(all_engines)


def assign_cmapss_engine_to_aircraft(
    aircraft_registration: str,
    icao24: str,
    dynamodb_resource,
    mapping_table_name: str,
    dataset: str = "FD001"
) -> Optional[Dict[str, Any]]:
    """
    Assign a random available CMAPSS engine unit to an aircraft.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        icao24: ICAO24 address for deterministic assignment
        dynamodb_resource: Boto3 DynamoDB resource
        mapping_table_name: AircraftEngineMapping table name
        dataset: CMAPSS dataset name
    
    Returns:
        Mapping record if successful, None otherwise
    """
    # Get available engines
    available_engines = get_available_cmapss_engines(dynamodb_resource, mapping_table_name, dataset)
    
    if not available_engines:
        logger.warning(f"No available engines in dataset {dataset} for {aircraft_registration}")
        return None
    
    # Use deterministic random selection based on ICAO24 for consistency
    random.seed(icao24)
    engine_unit_id = random.choice(available_engines)
    random.seed()  # Reset seed
    
    # Create mapping record
    table = dynamodb_resource.Table(mapping_table_name)
    timestamp = datetime.now(timezone.utc).isoformat()
    
    mapping = {
        "aircraft_registration": aircraft_registration,
        "icao24": icao24,
        "engine_unit_id": engine_unit_id,
        "dataset": dataset,
        "assigned_at": timestamp,
        "data_source": "auto_assigned"
    }
    
    try:
        table.put_item(Item=mapping)
        logger.info(f"Assigned engine unit {engine_unit_id} from {dataset} to {aircraft_registration}")
        return mapping
        
    except ClientError as e:
        logger.error(f"Failed to store aircraft-engine mapping: {e}")
        return None


def load_cmapss_engine_data(
    engine_unit_id: int,
    dataset: str = "FD001",
    s3_client=None,
    bucket: str = None
) -> Optional[List[Dict[str, Any]]]:
    """
    Load CMAPSS engine data for a specific unit with RUL ground truth from S3.
    
    Args:
        engine_unit_id: Engine unit number
        dataset: CMAPSS dataset name
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
    
    Returns:
        List of sensor readings for the engine with RUL values, or None if not found
    """
    if s3_client is None:
        s3_client = get_s3_client()
    
    if bucket is None:
        bucket = RAW_DATA_BUCKET
    
    data_key = f"cmapss-data/train_{dataset}.txt"
    rul_key = f"cmapss-data/RUL_{dataset}.txt"
    
    try:
        # Load training data from S3
        logger.debug(f"Loading CMAPSS data from S3: {data_key}")
        data_response = s3_client.get_object(Bucket=bucket, Key=data_key)
        data_content = data_response['Body'].read().decode('utf-8')
        
        # Load RUL ground truth values from S3
        rul_values = {}
        try:
            logger.debug(f"Loading RUL data from S3: {rul_key}")
            rul_response = s3_client.get_object(Bucket=bucket, Key=rul_key)
            rul_content = rul_response['Body'].read().decode('utf-8')
            
            for idx, line in enumerate(rul_content.strip().split('\n'), start=1):
                if line.strip():
                    rul_values[idx] = int(line.strip())
            logger.debug(f"Loaded RUL values for {len(rul_values)} engines from {dataset}")
        except ClientError as e:
            logger.warning(f"Failed to load RUL file from S3: {e}")
        
        # Parse engine data
        engine_readings = []
        
        for line in data_content.strip().split('\n'):
            if not line.strip():
                continue
                
            values = [float(v) for v in line.strip().split()]
            
            if len(values) < 26:
                continue
            
            unit_num = int(values[0])
            
            if unit_num == engine_unit_id:
                reading = {
                    "unit_number": unit_num,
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
                engine_readings.append(reading)
        
        if not engine_readings:
            logger.warning(f"No data found for engine unit {engine_unit_id} in {dataset}")
            return None
        
        # DO NOT add RUL to readings - it will be predicted by XGBoost
        # RUL ground truth is only used for model training, not stored with aircraft data
        logger.info(f"Loaded {len(engine_readings)} readings for engine unit {engine_unit_id} from S3 (RUL will be predicted)")
        return engine_readings
            
    except ClientError as e:
        logger.error(f"Error loading CMAPSS data from S3: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error loading CMAPSS data: {e}")
        return None


def cleanup_duplicate_health_records(
    aircraft_registration: str,
    current_airport: str,
    dynamodb_resource,
    health_table_name: str
) -> bool:
    """
    Clean up duplicate health records for an aircraft.
    
    Logic:
    - If newer entry is at SAME airport as older entry → delete newer (aircraft hasn't moved)
    - If newer entry is at DIFFERENT airport → delete older (aircraft has moved)
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        current_airport: Current airport ICAO code
        dynamodb_resource: Boto3 DynamoDB resource
        health_table_name: AircraftHealth table name
    
    Returns:
        True if cleanup successful or no duplicates found, False on error
    """
    try:
        table = dynamodb_resource.Table(health_table_name)
        
        # Query all records for this aircraft
        response = table.query(
            KeyConditionExpression=boto3.dynamodb.conditions.Key('aircraft_registration').eq(aircraft_registration)
        )
        
        items = response.get('Items', [])
        
        if len(items) <= 1:
            # No duplicates
            return True
        
        # Sort by timestamp descending (newest first)
        sorted_items = sorted(
            items,
            key=lambda x: x.get('sensor_reading_timestamp', x.get('timestamp', '')),
            reverse=True
        )
        
        newest = sorted_items[0]
        oldest = sorted_items[-1]
        
        newest_airport = newest.get('current_airport', '')
        oldest_airport = oldest.get('current_airport', '')
        
        # Determine which record to delete
        if newest_airport == oldest_airport:
            # Same airport - delete newer record (aircraft hasn't moved, older data still valid)
            to_delete = newest
            logger.info(
                f"Aircraft {aircraft_registration} at same airport ({newest_airport}) - "
                f"deleting newer record"
            )
        else:
            # Different airport - delete older record (aircraft has moved)
            to_delete = oldest
            logger.info(
                f"Aircraft {aircraft_registration} moved from {oldest_airport} to {newest_airport} - "
                f"deleting older record"
            )
        
        # Delete the record using data_timestamp (the actual sort key for UdanMRO-AircraftHealth)
        delete_key = {
            'aircraft_registration': to_delete['aircraft_registration'],
            'data_timestamp': to_delete.get('data_timestamp', to_delete.get('sensor_reading_timestamp', to_delete.get('timestamp')))
        }
        
        table.delete_item(Key=delete_key)
        logger.info(f"Deleted duplicate record for {aircraft_registration}")
        
        return True
        
    except ClientError as e:
        logger.error(f"Failed to cleanup duplicates for {aircraft_registration}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during cleanup for {aircraft_registration}: {e}")
        return False


def update_existing_aircraft_location(
    aircraft_registration: str,
    current_airport: str,
    dynamodb_resource,
    health_table_name: str
) -> bool:
    """
    Update the current_airport field for an existing aircraft health record.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        current_airport: Current airport ICAO code
        dynamodb_resource: Boto3 DynamoDB resource
        health_table_name: AircraftHealth table name
    
    Returns:
        True if update successful, False otherwise
    """
    try:
        table = dynamodb_resource.Table(health_table_name)
        
        # Query the latest record for this aircraft
        response = table.query(
            KeyConditionExpression=boto3.dynamodb.conditions.Key('aircraft_registration').eq(aircraft_registration),
            ScanIndexForward=False,
            Limit=1
        )
        
        items = response.get('Items', [])
        
        if not items:
            logger.debug(f"No health record found for {aircraft_registration}")
            return False
        
        item = items[0]
        existing_airport = item.get('current_airport')
        
        # Only update if airport has changed or is missing
        if existing_airport == current_airport:
            logger.debug(f"Aircraft {aircraft_registration} still at {current_airport} - no update needed")
            return True
        
        # Update the current_airport field using data_timestamp (the actual sort key)
        update_key = {
            'aircraft_registration': item['aircraft_registration'],
            'data_timestamp': item.get('data_timestamp', item.get('sensor_reading_timestamp', item.get('timestamp')))
        }
        
        table.update_item(
            Key=update_key,
            UpdateExpression='SET current_airport = :airport',
            ExpressionAttributeValues={
                ':airport': current_airport
            }
        )
        
        if existing_airport:
            logger.info(f"Aircraft {aircraft_registration} moved from {existing_airport} to {current_airport}")
        else:
            logger.info(f"Updated {aircraft_registration} location to {current_airport}")
        
        return True
        
    except ClientError as e:
        logger.error(f"Failed to update location for {aircraft_registration}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error updating location for {aircraft_registration}: {e}")
        return False



def initialize_aircraft_health_data(
    aircraft_registration: str,
    engine_readings: List[Dict[str, Any]],
    dynamodb_resource,
    health_table_name: str,
    s3_client,
    bucket: str,
    current_airport: str = None
) -> bool:
    """
    Initialize aircraft health data from CMAPSS engine readings.
    
    Stores:
    - Full time-series sensor data to S3 (all cycles)
    - Latest reading metadata to DynamoDB
    - NO RUL or degradation scores (will be predicted by XGBoost)
    
    Cleans up duplicate records before writing new data.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        engine_readings: List of CMAPSS sensor readings (without RUL)
        dynamodb_resource: Boto3 DynamoDB resource
        health_table_name: AircraftHealth table name
        s3_client: Boto3 S3 client
        bucket: S3 bucket name
        current_airport: Current airport ICAO code (optional)
    
    Returns:
        True if successful, False otherwise
    """
    if not engine_readings:
        return False
    
    # Clean up duplicate records before writing new data
    if current_airport:
        cleanup_duplicate_health_records(
            aircraft_registration,
            current_airport,
            dynamodb_resource,
            health_table_name
        )
    
    # Get latest reading
    latest_reading = engine_readings[-1]
    
    # Store full time-series data to S3
    now = datetime.now(timezone.utc)
    s3_key = (
        f"aircraft-health/{aircraft_registration}/"
        f"{now.year:04d}/{now.month:02d}/{now.day:02d}/"
        f"version-{uuid.uuid4()}.json"
    )
    
    try:
        s3_client.put_object(
            Bucket=bucket,
            Key=s3_key,
            Body=json.dumps(engine_readings, default=str),
            ContentType="application/json",
            Metadata={
                "aircraft_registration": aircraft_registration,
                "timestamp": now.isoformat(),
                "record_count": str(len(engine_readings)),
                "data_source": "nasa_cmapss_auto_assigned"
            }
        )
        logger.info(f"Stored health data to S3: s3://{bucket}/{s3_key}")
        
    except ClientError as e:
        logger.error(f"Failed to store health data to S3: {e}")
        return False
    
    # Store metadata to DynamoDB
    table = dynamodb_resource.Table(health_table_name)
    
    # Convert floats to Decimal for DynamoDB
    def convert_floats(obj):
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: convert_floats(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_floats(item) for item in obj]
        return obj
    
    timestamp = now.isoformat()
    
    # Build DynamoDB item - ONLY sensor data, NO predictions
    # NOTE: UdanMRO-AircraftHealth table uses data_timestamp as sort key (not sensor_reading_timestamp)
    item = {
        "aircraft_registration": aircraft_registration,
        "data_timestamp": timestamp,  # Sort key for UdanMRO-AircraftHealth table
        "sensor_reading_timestamp": timestamp,  # Keep for compatibility
        "timestamp": timestamp,
        "time_cycles": latest_reading["time_cycles"],
        # Sensor readings from CMAPSS (raw data only)
        "sensor_readings": convert_floats(latest_reading["sensor_readings"]),
        "operational_settings": convert_floats(latest_reading["operational_settings"]),
        # S3 location of full time-series data
        "s3_data_location": s3_key,
        "data_source": "nasa_cmapss_auto_assigned",
        "is_synthetic": True
    }
    
    # Add current_airport if provided
    if current_airport:
        item["current_airport"] = current_airport
    
    try:
        table.put_item(Item=item)
        logger.info(
            f"Initialized health data for {aircraft_registration} in DynamoDB "
            f"(sensor data only, awaiting XGBoost prediction)"
        )
        return True
        
    except ClientError as e:
        logger.error(f"Failed to store health metadata to DynamoDB: {e}")
        return False
def cleanup_duplicate_health_records(
    aircraft_registration: str,
    current_airport: str,
    dynamodb_resource,
    health_table_name: str
) -> bool:
    """
    Clean up duplicate health records for an aircraft.

    Logic:
    - If newer entry is at SAME airport as older entry → delete newer (aircraft hasn't moved)
    - If newer entry is at DIFFERENT airport → delete older (aircraft has moved)

    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        current_airport: Current airport ICAO code
        dynamodb_resource: Boto3 DynamoDB resource
        health_table_name: AircraftHealth table name

    Returns:
        True if cleanup successful or no duplicates found, False on error
    """
    try:
        table = dynamodb_resource.Table(health_table_name)

        # Query all records for this aircraft
        response = table.query(
            KeyConditionExpression=boto3.dynamodb.conditions.Key('aircraft_registration').eq(aircraft_registration)
        )

        items = response.get('Items', [])

        if len(items) <= 1:
            # No duplicates
            return True

        # Sort by timestamp descending (newest first)
        sorted_items = sorted(
            items,
            key=lambda x: x.get('sensor_reading_timestamp', x.get('timestamp', '')),
            reverse=True
        )

        newest = sorted_items[0]
        oldest = sorted_items[-1]

        newest_airport = newest.get('current_airport', '')
        oldest_airport = oldest.get('current_airport', '')

        # Determine which record to delete
        if newest_airport == oldest_airport:
            # Same airport - delete newer record (aircraft hasn't moved, older data still valid)
            to_delete = newest
            logger.info(
                f"Aircraft {aircraft_registration} at same airport ({newest_airport}) - "
                f"deleting newer record"
            )
        else:
            # Different airport - delete older record (aircraft has moved)
            to_delete = oldest
            logger.info(
                f"Aircraft {aircraft_registration} moved from {oldest_airport} to {newest_airport} - "
                f"deleting older record"
            )

        # Delete the record
        delete_key = {
            'aircraft_registration': to_delete['aircraft_registration'],
            'sensor_reading_timestamp': to_delete.get('sensor_reading_timestamp', to_delete.get('timestamp'))
        }

        table.delete_item(Key=delete_key)
        logger.info(f"Deleted duplicate record for {aircraft_registration}")

        return True

    except ClientError as e:
        logger.error(f"Failed to cleanup duplicates for {aircraft_registration}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during cleanup for {aircraft_registration}: {e}")
        return False



def process_new_grounded_aircraft(
    aircraft_registration: str,
    icao24: str,
    current_airport: str,
    dynamodb_resource,
    s3_client
) -> bool:
    """
    Process a newly detected grounded aircraft by assigning CMAPSS data if needed.
    
    Args:
        aircraft_registration: Aircraft registration (VT-XXX)
        icao24: ICAO24 address
        current_airport: Current airport ICAO code
        dynamodb_resource: Boto3 DynamoDB resource
        s3_client: Boto3 S3 client
    
    Returns:
        True if processing successful (or already mapped), False otherwise
    """
    # Check if aircraft already has a mapping
    existing_mapping = check_aircraft_engine_mapping(
        aircraft_registration,
        dynamodb_resource,
        AIRCRAFT_ENGINE_MAPPING_TABLE
    )
    
    if existing_mapping:
        logger.debug(f"Aircraft {aircraft_registration} already has engine mapping")
        return True
    
    # Assign a new CMAPSS engine
    logger.info(f"New aircraft detected: {aircraft_registration} - assigning CMAPSS engine data")
    
    mapping = assign_cmapss_engine_to_aircraft(
        aircraft_registration,
        icao24,
        dynamodb_resource,
        AIRCRAFT_ENGINE_MAPPING_TABLE,
        dataset="FD001"  # Default to FD001 dataset
    )
    
    if not mapping:
        logger.error(f"Failed to assign engine to {aircraft_registration}")
        return False
    
    # Load CMAPSS engine data from S3
    engine_readings = load_cmapss_engine_data(
        mapping["engine_unit_id"],
        mapping["dataset"],
        s3_client,
        RAW_DATA_BUCKET
    )
    
    if not engine_readings:
        logger.error(f"Failed to load engine data for {aircraft_registration}")
        return False
    
    # Initialize aircraft health data
    success = initialize_aircraft_health_data(
        aircraft_registration,
        engine_readings,
        dynamodb_resource,
        AIRCRAFT_HEALTH_TABLE,
        s3_client,
        RAW_DATA_BUCKET,
        current_airport
    )
    
    if success:
        logger.info(f"Successfully initialized {aircraft_registration} with CMAPSS engine {mapping['engine_unit_id']}")
    else:
        logger.error(f"Failed to initialize health data for {aircraft_registration}")
    
    return success


def lambda_handler(event, context):
    """
    Lambda handler for grounded aircraft tracking.
    
    This function is triggered by EventBridge on a schedule (every 2 hours).
    
    Focus: Track grounded aircraft (on_ground=true) and identify their current airport
    for dispatch decision support.
    """
    logger.info("Starting grounded aircraft tracking")
    
    try:
        # Initialize AWS clients
        dynamodb = get_dynamodb_resource()
        s3_client = get_s3_client()
        eventbridge_client = get_eventbridge_client()
        
        # Load UDAN routes and airport database for enrichment
        udan_routes = load_udan_routes(dynamodb, UDAN_ROUTES_TABLE)
        airport_database = load_airport_database(dynamodb, AIRPORT_METADATA_TABLE)
        
        # Fetch flight data from OpenSky Network
        raw_flight_data = fetch_flight_data_from_opensky()
        
        if not raw_flight_data:
            logger.info("No flight data to process")
            return {
                "statusCode": 200,
                "body": json.dumps({"message": "No flight data available"})
            }
        
        # Store raw data to S3
        s3_key = store_raw_data_to_s3(raw_flight_data, s3_client, RAW_DATA_BUCKET)
        
        # Map and validate grounded aircraft
        grounded_aircraft_list = []
        new_aircraft_processed = 0
        existing_aircraft_updated = 0
        
        for raw_data in raw_flight_data:
            aircraft = map_opensky_to_grounded_aircraft(raw_data, udan_routes, airport_database)
            if aircraft:
                # Validate aircraft type
                if validate_aircraft_type(aircraft.aircraft_registration):
                    # Enrich with UDAN metadata
                    aircraft = enrich_with_udan_metadata(aircraft, udan_routes)
                    grounded_aircraft_list.append(aircraft)
                    
                    # Process grounded aircraft
                    icao24 = raw_data.get("icao24")
                    if icao24:
                        try:
                            # Check if this is a new aircraft (no engine mapping)
                            existing_mapping = check_aircraft_engine_mapping(
                                aircraft.aircraft_registration,
                                dynamodb,
                                AIRCRAFT_ENGINE_MAPPING_TABLE
                            )
                            
                            if not existing_mapping:
                                # New aircraft - assign CMAPSS data and create health records
                                success = process_new_grounded_aircraft(
                                    aircraft.aircraft_registration,
                                    icao24,
                                    aircraft.current_airport,
                                    dynamodb,
                                    s3_client
                                )
                                if success:
                                    new_aircraft_processed += 1
                            else:
                                # Aircraft has mapping - check if it has health records
                                table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
                                health_check = table.query(
                                    KeyConditionExpression=boto3.dynamodb.conditions.Key('aircraft_registration').eq(aircraft.aircraft_registration),
                                    Limit=1
                                )
                                
                                if not health_check.get('Items'):
                                    # Has mapping but no health records - create them
                                    logger.info(f"Aircraft {aircraft.aircraft_registration} has mapping but no health records - creating")
                                    
                                    # Load CMAPSS engine data
                                    engine_readings = load_cmapss_engine_data(
                                        existing_mapping["engine_unit_id"],
                                        existing_mapping["dataset"],
                                        s3_client,
                                        RAW_DATA_BUCKET
                                    )
                                    
                                    if engine_readings:
                                        success = initialize_aircraft_health_data(
                                            aircraft.aircraft_registration,
                                            engine_readings,
                                            dynamodb,
                                            AIRCRAFT_HEALTH_TABLE,
                                            s3_client,
                                            RAW_DATA_BUCKET,
                                            aircraft.current_airport
                                        )
                                        if success:
                                            new_aircraft_processed += 1
                                    else:
                                        logger.error(f"Failed to load engine data for {aircraft.aircraft_registration}")
                                else:
                                    # Has both mapping and health records - just update location
                                    success = update_existing_aircraft_location(
                                        aircraft.aircraft_registration,
                                        aircraft.current_airport,
                                        dynamodb,
                                        AIRCRAFT_HEALTH_TABLE
                                    )
                                    if success:
                                        existing_aircraft_updated += 1
                        except Exception as e:
                            logger.warning(f"Failed to process aircraft {aircraft.aircraft_registration}: {e}")
        
        logger.info(
            f"Found {len(grounded_aircraft_list)} grounded aircraft "
            f"({new_aircraft_processed} new, {existing_aircraft_updated} updated)"
        )
        
        if not grounded_aircraft_list:
            logger.info("No grounded aircraft found")
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "message": "No grounded aircraft found",
                    "raw_data_s3_key": s3_key
                })
            }
        
        # Store validated data to DynamoDB
        stored_count = store_validated_data_to_dynamodb(
            grounded_aircraft_list,
            dynamodb,
            GROUNDED_AIRCRAFT_TABLE
        )
        
        # Publish events to EventBridge
        publish_flight_data_updated_event(
            grounded_aircraft_list,
            eventbridge_client,
            EVENT_BUS_NAME
        )
        
        logger.info("Grounded aircraft tracking completed successfully")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Grounded aircraft tracking successful",
                "raw_data_s3_key": s3_key,
                "flights_processed": len(raw_flight_data),
                "grounded_aircraft_stored": stored_count,
                "new_aircraft_processed": new_aircraft_processed,
                "existing_aircraft_updated": existing_aircraft_updated
            })
        }
        
    except FlightDataIngestionError as e:
        logger.error(f"Grounded aircraft tracking error: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "FlightDataIngestionError",
                "message": str(e)
            })
        }
    except Exception as e:
        logger.error(f"Unexpected error in grounded aircraft tracking: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "InternalError",
                "message": "An unexpected error occurred"
            })
        }
