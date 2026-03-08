# Airport Metadata Population Script

## Overview

This script populates the `AirportMetadata` DynamoDB table with real Indian airport data, including coordinates and tier classification for the UDAN MRO Control Tower system.

## Airport Tier Classification

### Tier 1: Major Hubs (5 airports)
Full MRO capabilities with 24/7 support, heavy maintenance, and engine overhaul facilities.

- **VIDP** - Delhi (Indira Gandhi International)
- **VABB** - Mumbai (Chhatrapati Shivaji Maharaj International)
- **VOBL** - Bangalore (Kempegowda International)
- **VOMM** - Chennai (Chennai International)
- **VECC** - Kolkata (Netaji Subhas Chandra Bose International)

### Tier 2: Regional Airports (6 airports)
Limited MRO capabilities with line maintenance and routine inspections.

- **VAPO** - Pune
- **VABP** - Patna (Jay Prakash Narayan International)
- **VAGO** - Goa (Dabolim)
- **VABV** - Vadodara
- **VOCI** - Coimbatore
- **VOBZ** - Visakhapatnam

### Tier 3: UDAN Airports (10 airports)
Minimal or no MRO facilities, primarily UDAN regional connectivity airports.

- **VABM** - Prayagraj (Bamrauli)
- **VARK** - Rourkela
- **VAUD** - Udaipur (Maharana Pratap)
- **VEJS** - Jaisalmer
- **VAKE** - Keshod
- **VABJ** - Bhuj
- **VEKU** - Kullu Manali
- **VILD** - Malda
- **VEKO** - Silchar

## Data Fields

Each airport record contains:

```python
{
    "icao_code": "VIDP",                    # Primary key
    "iata_code": "DEL",
    "name": "Indira Gandhi International Airport",
    "city": "Delhi",
    "state": "Delhi",
    "latitude": 28.5562,
    "longitude": 77.1000,
    "elevation_ft": 777,
    "airport_type": "large_airport",        # large/medium/small
    "tier": 1,                              # 1, 2, or 3
    "has_mro_facility": True,
    "mro_capabilities": [                   # Set of capabilities
        "heavy_maintenance",
        "engine_overhaul",
        "component_repair",
        "24x7_support"
    ],
    "runway_count": 3,
    "is_international": True,
    "is_udan_airport": False
}
```

## Usage

### Prerequisites

```bash
# Ensure AWS credentials are configured
aws configure

# Or set environment variables
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=ap-south-1
```

### Basic Usage

```bash
# Populate the AirportMetadata table
python scripts/populate_airport_metadata.py

# Create table and populate
python scripts/populate_airport_metadata.py --create-table

# Use custom table name
python scripts/populate_airport_metadata.py --table-name MyAirportTable

# Use different region
python scripts/populate_airport_metadata.py --region us-east-1

# Verify existing data without populating
python scripts/populate_airport_metadata.py --verify-only
```

### Command-Line Options

```
--table-name TABLE_NAME    DynamoDB table name (default: AirportMetadata)
--region REGION            AWS region (default: ap-south-1)
--create-table             Create table if it doesn't exist
--verify-only              Only verify existing data without populating
```

## Example Output

```
============================================================
AIRPORT METADATA POPULATION SCRIPT
============================================================
Table: AirportMetadata
Region: ap-south-1
============================================================

Populating 21 airports...
  ✓ VIDP - Indira Gandhi International Airport (Tier 1)
  ✓ VABB - Chhatrapati Shivaji Maharaj International Airport (Tier 1)
  ✓ VOBL - Kempegowda International Airport (Tier 1)
  ...
  ✓ VABM - Bamrauli Airport (Tier 3)
  ✓ VARK - Rourkela Airport (Tier 3)

✅ Successfully populated 21 airports!

Tier Distribution:
  Tier 1 (Full MRO): 5 airports
  Tier 2 (Limited MRO): 6 airports
  Tier 3 (Minimal/No MRO): 10 airports

============================================================
VERIFICATION
============================================================

Total airports in table: 21

--- TIER 1 AIRPORTS (Full MRO) ---
  VOBL - Kempegowda International Airport, Bangalore
    MRO: heavy_maintenance, engine_overhaul, component_repair, 24x7_support
  VOMM - Chennai International Airport, Chennai
    MRO: heavy_maintenance, engine_overhaul, component_repair, 24x7_support
  ...

--- TIER 2 AIRPORTS (Limited MRO) ---
  VOCI - Coimbatore International Airport, Coimbatore
    MRO: line_maintenance, routine_inspections
  ...

--- TIER 3 AIRPORTS (Minimal/No MRO) ---
  VABJ - Bhuj Airport, Bhuj
    UDAN: Yes
  ...

============================================================
✅ SCRIPT COMPLETED SUCCESSFULLY!
============================================================
```

## DynamoDB Table Schema

### Primary Key
- **icao_code** (String, HASH)

### Global Secondary Indexes

1. **TierIndex**
   - Partition Key: `tier` (Number)
   - Use case: Query all airports by tier

2. **CityIndex**
   - Partition Key: `city` (String)
   - Use case: Query airports by city

### Billing Mode
- Pay-per-request (on-demand)

## Integration with Flight Ingestion

The flight data ingestion Lambda (`src/lambdas/flight_data_ingestion.py`) uses this data to:

1. **Identify grounded aircraft location**: Find nearest airport using lat/lon
2. **Determine airport tier**: Assess maintenance risk based on current location
3. **Find UDAN routes**: Discover available routes from current airport
4. **Support dispatch decisions**: Recommend Tier 1/2/3 destinations

## Data Sources

- **Coordinates**: OurAirports.com (public domain)
- **Tier Classification**: Manual classification based on:
  - Known MRO facilities (Air India Engineering, GMR Aero Technic, etc.)
  - Airport size and traffic
  - UDAN scheme documentation
  - Industry knowledge

## Updating Airport Data

To add or modify airports:

1. Edit the `INDIAN_AIRPORTS` list in `populate_airport_metadata.py`
2. Run the script to update the table
3. Verify the changes with `--verify-only`

## Troubleshooting

### Error: Table already exists
```bash
# Use existing table without --create-table flag
python scripts/populate_airport_metadata.py
```

### Error: Access Denied
```bash
# Check AWS credentials
aws sts get-caller-identity

# Ensure IAM permissions for DynamoDB
```

### Error: Region not found
```bash
# Specify correct region
python scripts/populate_airport_metadata.py --region ap-south-1
```

## Next Steps

After populating the airport metadata:

1. ✅ Airport database is ready for flight ingestion
2. ⏳ Implement aircraft health data loader (Task 2.4)
3. ⏳ Implement maintenance log processor (Task 2.6)
4. ⏳ Implement risk scoring engine (Task 4.1)
5. ⏳ Implement dispatch advisor (Task 9.1)
