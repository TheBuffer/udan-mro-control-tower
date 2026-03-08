# Flight Data Ingestion - Updated Implementation

## Overview

The flight data ingestion Lambda has been updated to properly support the UDAN MRO Control Tower's dispatch recommendation requirements.

## Key Changes

### 1. **ICAO24-Based Aircraft Tracking**

**Previous**: Used callsign as primary identifier
**Now**: Uses ICAO24 (unique 24-bit aircraft identifier) as primary identifier

```python
icao24 = opensky_data.get("icao24")  # e.g., "800a3c"
aircraft_registration = generate_aircraft_registration_from_icao24(icao24)  # e.g., "VT-LBO"
```

**Why**: ICAO24 is globally unique and persistent, while callsigns change per flight.

### 2. **Focus on Grounded Aircraft**

**Previous**: Tracked all aircraft regardless of status
**Now**: Prioritizes grounded aircraft (`on_ground: true`) for dispatch decisions

```python
if on_ground:
    # Aircraft is on ground - find nearest airport
    current_airport = find_nearest_airport(latitude, longitude, airport_database)
    status = FlightStatus.ARRIVED
    logger.info(f"Aircraft {aircraft_registration} grounded at {current_airport}")
else:
    # Aircraft is airborne - tracking only
    status = FlightStatus.DEPARTED
```

**Why**: Dispatch recommendations only apply to grounded aircraft awaiting next flight.

### 3. **Airport Identification via Geolocation**

**Previous**: Hardcoded origin/destination airports
**Now**: Uses Haversine distance calculation to find nearest airport

```python
def find_nearest_airport(latitude, longitude, airport_database, max_distance_km=10.0):
    """Find nearest airport within 10km of aircraft position."""
    # Calculate distance using Haversine formula
    # Return airport ICAO code if within max_distance
```

**Why**: OpenSky API doesn't provide origin/destination, so we infer from position.

### 4. **UDAN Route Discovery**

**Previous**: Attempted to match single hardcoded route
**Now**: Discovers all UDAN routes from identified airport

```python
def find_udan_routes_from_airport(origin_airport, udan_routes):
    """Find all UDAN routes originating from given airport."""
    routes = []
    for route_id, route_data in udan_routes.items():
        if route_data.get("origin") == origin_airport:
            routes.append(route_data)
    return routes
```

**Why**: Dispatch advisor needs all possible UDAN destinations from current location.

### 5. **Airport Database Integration**

**New**: Loads airport metadata from DynamoDB with fallback to default database

```python
def load_airport_database(dynamodb_resource, table_name):
    """Load airports with coordinates and MRO capabilities."""
    # Returns: {
    #   "VIDP": {
    #     "name": "Indira Gandhi International",
    #     "latitude": 28.5562,
    #     "longitude": 77.1000,
    #     "city": "Delhi",
    #     "has_mro": True
    #   }
    # }
```

**Includes**: 12 major Indian airports (5 with MRO facilities, 7 UDAN airports)

## Data Flow for Dispatch Recommendations

```
1. OpenSky API → Fetch all aircraft in India bounding box
                 ↓
2. Filter → on_ground: true (grounded aircraft only)
                 ↓
3. Geolocate → Find nearest airport (within 10km)
                 ↓
4. Identify → Aircraft ICAO24 → VT-XXX registration
                 ↓
5. Discover → Find all UDAN routes from current airport
                 ↓
6. Store → DynamoDB with:
           - aircraft_registration (VT-XXX)
           - origin_airport (current location)
           - status (ARRIVED)
           - timestamp
                 ↓
7. Publish → EventBridge event for risk scoring
                 ↓
8. Dispatch Advisor → Use stored data to recommend:
                      - Destination airport
                      - Route selection
                      - MRO considerations
```

## Example Output

### Grounded Aircraft at Delhi (VIDP)

```json
{
  "flight_number": "AI123",
  "aircraft_registration": "VT-LBO",
  "origin_airport": "VIDP",
  "destination_airport": "ZZZZ",  // Unknown until dispatch decision
  "status": "ARRIVED",
  "data_source": "opensky_network",
  "timestamp": "2026-03-04T00:56:09Z"
}
```

### Available UDAN Routes from VIDP

```json
[
  {
    "route_id": "UDAN-001",
    "origin": "VIDP",
    "destination": "VABM",  // Prayagraj
    "operator": "IndiGo"
  },
  {
    "route_id": "UDAN-002",
    "origin": "VIDP",
    "destination": "VARK",  // Rourkela
    "operator": "Air India"
  }
]
```

## Integration with Dispatch Advisor

The dispatch advisor (Task 9.1) will:

1. **Query grounded aircraft** from DynamoDB (status=ARRIVED)
2. **Retrieve risk scores** for each aircraft
3. **Find UDAN routes** from current airport
4. **Evaluate each destination**:
   - MRO capabilities at destination
   - Spares availability
   - Weather conditions
   - Maintenance risk level
5. **Generate recommendation**:
   - Dispatch to destination X (if low risk)
   - No-dispatch, ferry to MRO hub (if high risk)
   - Caution dispatch with alternate airports (if medium risk)

## Airport Database

### Airports with MRO Facilities
- VIDP (Delhi)
- VABB (Mumbai)
- VOBL (Bangalore)
- VOMM (Chennai)
- VECC (Kolkata)
- VAPO (Pune)

### UDAN Airports (Limited MRO)
- VABM (Prayagraj)
- VARK (Rourkela)
- VABP (Patna)
- VAGO (Goa)
- VAUD (Udaipur)
- VABV (Vadodara)

## Testing

All 14 unit tests pass, including:
- ICAO24 to registration mapping
- Nearest airport calculation (Haversine distance)
- UDAN route discovery from airport
- Grounded aircraft identification
- End-to-end Lambda handler with grounded aircraft count

## Next Steps

1. **Populate AirportMetadata table** with real UDAN airport data
2. **Populate UDANRoutes table** with official UDAN route list
3. **Implement dispatch advisor** (Task 9.1) using this data
4. **Add trajectory tracking** to improve origin/destination inference
5. **Integrate with risk scoring** to prioritize high-risk grounded aircraft
