# Populate test data for Bedrock Agent demo

$ErrorActionPreference = "Stop"

$REGION = "ap-south-1"
$RISK_SCORES_TABLE = "UdanMroDataStack-RiskScoresTableCFA92C86-1JVKOBRLNLCJ5"
$PREDICTIONS_TABLE = "UdanMroDataStack-PredictionsTable49E6614E-OR62VON7DXYY"
$AIRCRAFT_HEALTH_TABLE = "UdanMroDataStack-AircraftHealthTable9F1F1BF2-1H0IR6WO7H3L4"

Write-Host "Populating test data for Bedrock Agent demo..." -ForegroundColor Cyan

# Test aircraft
$aircraft = @("VT-FXP", "VT-SYW", "VT-HKC")

foreach ($reg in $aircraft) {
    Write-Host "`nAdding data for $reg..." -ForegroundColor Yellow
    
    # Add risk score
    Write-Host "  Adding risk score..." -ForegroundColor White
    $riskItem = @{
        aircraft_registration = @{S = $reg}
        timestamp = @{S = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ")}
        risk_score = @{N = "$(Get-Random -Minimum 30 -Maximum 85)"}
        risk_level = @{S = "MEDIUM"}
        degradation_score = @{N = "$(Get-Random -Minimum 20 -Maximum 60)"}
        flight_hours_since_maintenance = @{N = "$(Get-Random -Minimum 100 -Maximum 500)"}
        cycles_since_maintenance = @{N = "$(Get-Random -Minimum 50 -Maximum 300)"}
    } | ConvertTo-Json -Compress
    
    aws dynamodb put-item --table-name $RISK_SCORES_TABLE --item $riskItem --region $REGION 2>&1 | Out-Null
    
    # Add prediction
    Write-Host "  Adding prediction..." -ForegroundColor White
    $predItem = @{
        aircraft_registration = @{S = $reg}
        prediction_timestamp = @{S = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ")}
        predicted_rul_cycles = @{N = "$(Get-Random -Minimum 50 -Maximum 200)"}
        confidence_score = @{N = "0.$(Get-Random -Minimum 70 -Maximum 95)"}
        model_version = @{S = "v1.0"}
        risk_level = @{S = "MEDIUM"}
    } | ConvertTo-Json -Compress
    
    aws dynamodb put-item --table-name $PREDICTIONS_TABLE --item $predItem --region $REGION 2>&1 | Out-Null
    
    # Add health data
    Write-Host "  Adding health data..." -ForegroundColor White
    $healthItem = @{
        aircraft_registration = @{S = $reg}
        data_timestamp = @{S = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ")}
        degradation_score = @{N = "$(Get-Random -Minimum 20 -Maximum 60)"}
        health_status = @{S = "OPERATIONAL"}
        sensor_data_s3_key = @{S = "aircraft-health/$reg/2024/03/07/data.json"}
        total_cycles = @{N = "$(Get-Random -Minimum 1000 -Maximum 5000)"}
        total_flight_hours = @{N = "$(Get-Random -Minimum 2000 -Maximum 10000)"}
    } | ConvertTo-Json -Compress
    
    aws dynamodb put-item --table-name $AIRCRAFT_HEALTH_TABLE --item $healthItem --region $REGION 2>&1 | Out-Null
    
    Write-Host "  Data added for $reg" -ForegroundColor Green
}

Write-Host "`nTest data populated successfully!" -ForegroundColor Green
Write-Host "`nYou can now test the agent with:" -ForegroundColor Yellow
Write-Host "  - What is the status of aircraft VT-FXP?" -ForegroundColor White
Write-Host "  - What is the status of aircraft VT-SYW?" -ForegroundColor White
Write-Host "  - What is the status of aircraft VT-HKC?" -ForegroundColor White
