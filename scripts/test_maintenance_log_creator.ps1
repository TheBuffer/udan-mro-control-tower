# Test Maintenance Log Creator Lambda

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Testing Maintenance Log Creator Lambda" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$FUNCTION_NAME = "CopilotMaintenanceLogCreator"
$REGION = "us-east-1"

# Test aircraft
$testAircraft = @("VT-HKC", "VT-AAF", "VT-AAN")

foreach ($aircraft in $testAircraft) {
    Write-Host "`n----------------------------------------" -ForegroundColor Yellow
    Write-Host "Testing: $aircraft" -ForegroundColor Cyan
    Write-Host "----------------------------------------" -ForegroundColor Yellow
    
    # Create test payload
    $testPayload = @{
        aircraft_registration = $aircraft
    } | ConvertTo-Json -Compress
    
    $testFile = [System.IO.Path]::GetTempFileName()
    $testPayload | Out-File -FilePath $testFile -Encoding utf8 -NoNewline
    
    # Invoke Lambda
    aws lambda invoke `
        --function-name $FUNCTION_NAME `
        --payload "fileb://$testFile" `
        --region $REGION `
        test_response.json | Out-Null
    
    if ($LASTEXITCODE -eq 0 -and (Test-Path test_response.json)) {
        $response = Get-Content test_response.json -Raw | ConvertFrom-Json
        
        if ($response.response.httpStatusCode -eq 200) {
            $body = $response.response.responseBody.'application/json'.body | ConvertFrom-Json
            
            Write-Host "`nMaintenance Log Entry:" -ForegroundColor Green
            Write-Host "  Date: $($body.date)" -ForegroundColor White
            Write-Host "  ICAO Country: $($body.icao_country)" -ForegroundColor White
            Write-Host "  Aircraft: $($body.aircraft_registration)" -ForegroundColor White
            Write-Host "  Maintenance Type: $($body.maintenance_type)" -ForegroundColor $(
                if ($body.maintenance_type -eq 'No Significant Maintenance') { 'Green' }
                elseif ($body.maintenance_type -like 'Routine*') { 'Yellow' }
                else { 'Red' }
            )
            Write-Host "  ATA Codes: $($body.ata_codes)" -ForegroundColor White
            Write-Host "  Current Airport: $($body.current_airport)" -ForegroundColor White
            Write-Host "  Airport Tier: $($body.airport_tier)" -ForegroundColor White
            
            Write-Host "`n  Work Description:" -ForegroundColor Cyan
            Write-Host "    $($body.work_description)" -ForegroundColor White
            
            Write-Host "`n  Component Summary:" -ForegroundColor Cyan
            Write-Host "    Total: $($body.component_summary.total_components)" -ForegroundColor White
            Write-Host "    Critical: $($body.component_summary.critical)" -ForegroundColor $(if ($body.component_summary.critical -gt 0) { 'Red' } else { 'White' })
            Write-Host "    Maintenance Required: $($body.component_summary.maintenance_required)" -ForegroundColor $(if ($body.component_summary.maintenance_required -gt 0) { 'Yellow' } else { 'White' })
            Write-Host "    Elevated: $($body.component_summary.elevated)" -ForegroundColor $(if ($body.component_summary.elevated -gt 0) { 'Yellow' } else { 'White' })
            Write-Host "    Healthy: $($body.component_summary.healthy)" -ForegroundColor $(if ($body.component_summary.healthy -gt 0) { 'Green' } else { 'White' })
            
            if ($body.affected_ata_details -and $body.affected_ata_details.Count -gt 0) {
                Write-Host "`n  Affected ATA Codes:" -ForegroundColor Cyan
                foreach ($ata in $body.affected_ata_details) {
                    Write-Host "    - $($ata.jasc_code): $($ata.jasc_description)" -ForegroundColor White
                    Write-Host "      Status: $($ata.status)" -ForegroundColor $(
                        if ($ata.status -eq 'critical') { 'Red' }
                        elseif ($ata.status -eq 'maintenance_required') { 'Yellow' }
                        elseif ($ata.status -eq 'elevated') { 'Yellow' }
                        else { 'White' }
                    )
                    if ($ata.components) {
                        Write-Host "      Components: $($ata.components -join ', ')" -ForegroundColor Gray
                    }
                }
            }
            
            # Format as table row (matching the image format)
            Write-Host "`n  Table Format:" -ForegroundColor Cyan
            Write-Host "  | $($body.date) | $($body.icao_country) | $($body.aircraft_registration) | $($body.maintenance_type) | $($body.ata_codes) | $($body.work_description.Substring(0, [Math]::Min(50, $body.work_description.Length)))... | $($body.airport_tier) |" -ForegroundColor White
            
        } else {
            Write-Host "ERROR: Lambda returned status $($response.response.httpStatusCode)" -ForegroundColor Red
            $errorBody = $response.response.responseBody.'application/json'.body | ConvertFrom-Json
            Write-Host "Error: $($errorBody.error)" -ForegroundColor Red
        }
    } else {
        Write-Host "ERROR: Failed to invoke Lambda" -ForegroundColor Red
    }
    
    # Cleanup
    if (Test-Path $testFile) {
        Remove-Item $testFile -Force -ErrorAction SilentlyContinue
    }
}

# Cleanup
if (Test-Path test_response.json) {
    Remove-Item test_response.json -Force -ErrorAction SilentlyContinue
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Testing Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
