# Fix VT-FXP S3 location for the newer record

$ErrorActionPreference = "Stop"

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"
$AIRCRAFT = "VT-FXP"
$TIMESTAMP = "2026-03-07T05:56:29.203996+00:00"
$S3_LOCATION = "s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/aircraft-health/VT-FXP/2026/03/06/version-dc1a5ece-248e-44cc-b206-5f1ccca9ebda.json"

Write-Host "Updating VT-FXP newer record with S3 location..." -ForegroundColor Yellow

# Create key JSON
$keyJson = @{
    "aircraft_registration" = @{
        "S" = $AIRCRAFT
    }
    "data_timestamp" = @{
        "S" = $TIMESTAMP
    }
} | ConvertTo-Json -Compress

$keyJson | Out-File -FilePath "temp_key.json" -Encoding ascii

# Create update values JSON
$updateValuesJson = @{
    ":loc" = @{
        "S" = $S3_LOCATION
    }
} | ConvertTo-Json -Compress

$updateValuesJson | Out-File -FilePath "temp_update.json" -Encoding ascii

aws dynamodb update-item `
    --table-name $TABLE_NAME `
    --key file://temp_key.json `
    --update-expression "SET s3_data_location = :loc" `
    --expression-attribute-values file://temp_update.json `
    --region $REGION

Remove-Item temp_key.json -ErrorAction SilentlyContinue
Remove-Item temp_update.json -ErrorAction SilentlyContinue

Write-Host "SUCCESS: Updated VT-FXP" -ForegroundColor Green
