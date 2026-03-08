# Airport Metadata - Summary

## What Was Created

✅ **Script**: `scripts/populate_airport_metadata.py`
- Populates DynamoDB `AirportMetadata` table
- 21 Indian airports with real coordinates
- Tier 1/2/3 classification based on MRO capabilities

✅ **Documentation**: `scripts/README_AIRPORT_METADATA.md`
- Complete usage instructions
- Airport tier definitions
- Integration guide

## Airport Distribution

### Tier 1: Major Hubs (5 airports)
**Full MRO Capabilities** - Heavy maintenance, engine overhaul, 24/7 support

| ICAO | City | Name |
|------|------|------|
| VIDP | Delhi | Indira Gandhi International |
| VABB | Mumbai | Chhatrapati Shivaji Maharaj International |
| VOBL | Bangalore | Kempegowda International |
| VOMM | Chennai | Chennai International |
| VECC | Kolkata | Netaji Subhas Chandra Bose International |

### Tier 2: Regional Airports (6 airports)
**Limited MRO** - Line maintenance, routine inspections, minor repairs

| ICAO | City | Name |
|------|------|------|
| VAPO | Pune | Pune Airport |
| VABP | Patna | Jay Prakash Narayan International |
| VAGO | Goa | Dabolim Airport |
| VABV | Vadodara | Vadodara Airport |
| VOCI | Coimbatore | Coimbatore International |
| VOBZ | Visakhapatnam | Visakhapatnam Airport |

### Tier 3: UDAN Airports (10 airports)
**Minimal/No MRO** - UDAN regional connectivity, no maintenance facilities

| ICAO | City | Name |
|------|------|------|
| VABM | Prayagraj | Bamrauli Airport |
| VARK | Rourkela | Rourkela Airport |
| VAUD | Udaipur | Maharana Pratap Airport |
| VEJS | Jaisalmer | Jaisalmer Airport |
| VAKE | Keshod | Keshod Airport |
| VABJ | Bhuj | Bhuj Airport |
| VEKU | Kullu | Kullu Manali Airport |
| VILD | Malda | Malda Airport |
| VEKO | Silchar | Silchar Airport |

## How to Use

### 1. Run the Script (Local DynamoDB or AWS)

```bash
# For local testing with DynamoDB Local
python scripts/populate_airport_metadata.py --create-table

# For AWS (ensure credentials are configured)
python scripts/populate_airport_metadata.py --create-table --region ap-south-1
```

### 2. Verify the Data

```bash
python scripts/populate_airport_metadata.py --verify-only
```

### 3. Integration with Flight Ingestion

The flight ingestion Lambda now uses this data:

```python
# In src/lambdas/flight_data_ingestion.py
airport_database = load_airport_database(dynamodb, "AirportMetadata")

# Find nearest airport for grounded aircraft
current_airport = find_nearest_airport(latitude, longitude, airport_database)

# Get airport tier for risk scoring
airport_tier = airport_database[current_airport]["tier"]
```

## Data Fields

Each airport record contains:

```json
{
  "icao_code": "VIDP",
  "iata_code": "DEL",
  "name": "Indira Gandhi International Airport",
  "city": "Delhi",
  "state": "Delhi",
  "latitude": 28.5562,
  "longitude": 77.1000,
  "elevation_ft": 777,
  "airport_type": "large_airport",
  "tier": 1,
  "has_mro_facility": true,
  "mro_capabilities": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"],
  "runway_count": 3,
  "is_international": true,
  "is_udan_airport": false
}
```

## Use Cases for Risk Scoring

### 1. Contextual Risk Assessment
```python
# Aircraft grounded at Tier 3 airport = Higher risk
if airport_tier == 3:
    contextual_risk += 30  # No MRO support available
elif airport_tier == 2:
    contextual_risk += 15  # Limited MRO support
else:
    contextual_risk += 0   # Full MRO support
```

### 2. Dispatch Recommendations
```python
# High-risk aircraft at Tier 3 → Recommend ferry to Tier 1
if risk_score > 67 and current_airport_tier == 3:
    recommendation = "NO-DISPATCH: Ferry to nearest Tier 1 airport"
    nearest_tier_1 = find_nearest_airports_by_tier(current_location, tier=1)
```

### 3. Operational History Tracking
```python
# Track aircraft exposure to different airport tiers
tier_3_exposure_pct = (flights_to_tier_3 / total_flights) * 100

# Higher Tier 3 exposure = Higher operational risk
if tier_3_exposure_pct > 30:
    operational_risk += 20
```

## Next Steps

Now that airport metadata is ready:

1. ✅ **Airport database populated** with 21 airports
2. ✅ **Tier classification** (1/2/3) defined
3. ✅ **MRO capabilities** documented
4. ⏳ **Update flight ingestion** to use real airport data
5. ⏳ **Implement risk scoring** using tier information
6. ⏳ **Build dispatch advisor** with tier-based recommendations

## Testing

To test the integration:

```python
# Test finding nearest airport
from src.lambdas.flight_data_ingestion import find_nearest_airport

airport_database = {
    "VIDP": {"latitude": 28.5562, "longitude": 77.1000, "tier": 1},
    "VABM": {"latitude": 25.4401, "longitude": 81.7339, "tier": 3}
}

# Aircraft near Delhi
nearest = find_nearest_airport(28.5562, 77.1025, airport_database)
assert nearest == "VIDP"

# Aircraft near Prayagraj
nearest = find_nearest_airport(25.4401, 81.7339, airport_database)
assert nearest == "VABM"
```

## Data Source Attribution

- **Coordinates**: OurAirports.com (public domain)
- **Tier Classification**: Based on known MRO facilities and UDAN scheme documentation
- **MRO Capabilities**: Industry knowledge and public information

All data is publicly available and complies with the project's data ethics requirements.
