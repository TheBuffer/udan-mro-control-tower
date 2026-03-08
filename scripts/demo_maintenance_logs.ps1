# Demo Maintenance Log Creator with Multiple Scenarios

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Maintenance Log Creator Demo" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$FUNCTION_NAME = "CopilotMaintenanceLogCreator"
$REGION = "us-east-1"

# Test aircraft with different health statuses
$testAircraft = @(
    @{ reg = "VT-HKC"; desc = "Healthy aircraft" },
    @{ reg = "VT-AAF"; desc = "Aircraft with maintenance required" }
)

Write-Host "`nGenerating maintenance logs for fleet..." -ForegroundColor Yellow
Write-Host ""

# Create table header
Write-Host "| Date       | ICAO  | Aircraft | Maintenance Type                    | ATA Codes | Work Description                                                    | Airport Tier |" -ForegroundColor Cyan
Write-Host "|------------|-------|----------|-------------------------------------|-----------|---------------------------------------------------------------------|--------------|" -ForegroundColor Cyan

foreach ($aircraft in $testAircraft) {
    $reg = $aircraft.reg
    
    # Create test payload
    $testPayload = @{
        aircraft_registration = $reg
    } | ConvertTo-Json -Compress
    
    $testFile = [System.IO.Path]::GetTempFileName()
    $testPayload | Out-File -FilePath $testFile -Encoding utf8 -NoNewline
    
    # Invoke Lambda
    aws lambda invoke `
        --function-name $FUNCTION_NAME `
        --payload "fileb://$testFile" `
        --region $REGION `
        test_response.json 2>&1 | Out-Null
    
    if ($LASTEXITCODE -eq 0 -and (Test-Path test_response.json)) {
        $response = Get-Content test_response.json -Raw | ConvertFrom-Json
        
        if ($response.response.httpStatusCode -eq 200) {
            $body = $response.response.responseBody.'application/json'.body | ConvertFrom-Json
            
            # Format work description (truncate if too long)
            $workDesc = $body.work_description
            if ($workDesc.Length -gt 67) {
                $workDesc = $workDesc.Substring(0, 64) + "..."
            }
            
            # Format ATA codes
            $ataCodes = if ($body.ata_codes -eq "None") { "-" } else { $body.ata_codes }
            
            # Format maintenance type (pad to 35 chars)
            $maintType = $body.maintenance_type.PadRight(35)
            
            # Print table row
            $color = switch ($body.maintenance_type) {
                "No Significant Maintenance" { "Green" }
                { $_ -like "Routine*" } { "Yellow" }
                { $_ -like "Unscheduled*" } { "Red" }
                default { "White" }
            }
            
            Write-Host "| $($body.date) | $($body.icao_country.PadRight(5)) | $($body.aircraft_registration.PadRight(8)) | $maintType | $($ataCodes.PadRight(9)) | $($workDesc.PadRight(67)) | $($body.airport_tier.PadRight(12)) |" -ForegroundColor $color
        }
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

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Demo Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Legend:" -ForegroundColor Yellow
Write-Host "  " -NoNewline; Write-Host "Green" -ForegroundColor Green -NoNewline; Write-Host " = No Significant Maintenance"
Write-Host "  " -NoNewline; Write-Host "Yellow" -ForegroundColor Yellow -NoNewline; Write-Host " = Routine Maintenance"
Write-Host "  " -NoNewline; Write-Host "Red" -ForegroundColor Red -NoNewline; Write-Host " = Unscheduled Maintenance"
