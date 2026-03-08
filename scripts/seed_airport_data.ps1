# Seed AirportMetadata table with Indian airports
$ErrorActionPreference = "Stop"

Write-Host "Seeding AirportMetadata table..." -ForegroundColor Cyan

$REGION = "us-east-1"

# Delhi Airport (where the grounded aircraft are)
aws dynamodb put-item --table-name AirportMetadata --region $REGION --item '{
  "icao_code": {"S": "VIDP"},
  "iata_code": {"S": "DEL"},
  "name": {"S": "Indira Gandhi International Airport"},
  "city": {"S": "Delhi"},
  "state": {"S": "Delhi"},
  "latitude": {"N": "28.5562"},
  "longitude": {"N": "77.1000"},
  "elevation_ft": {"N": "777"},
  "airport_type": {"S": "large_airport"},
  "tier": {"N": "1"},
  "has_mro_facility": {"BOOL": true},
  "mro_capabilities": {"SS": ["heavy_maintenance", "engine_overhaul", "component_repair", "24x7_support"]},
  "runway_count": {"N": "3"},
  "is_international": {"BOOL": true},
  "is_udan_airport": {"BOOL": false}
}'

Write-Host "Delhi airport seeded" -ForegroundColor Green

Write-Host "`nDone! AirportMetadata populated." -ForegroundColor Green
