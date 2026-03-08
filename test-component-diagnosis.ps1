# Test Component Diagnosis for a critical aircraft
param(
    [string]$AircraftReg = "VT-UWS"
)

Write-Host "Testing Component Diagnosis for $AircraftReg..." -ForegroundColor Cyan

# Test ComponentDiagnosisEngine Lambda
$payload = @{
    aircraft_registration = $AircraftReg
} | ConvertTo-Json

Write-Host "`nInvoking ComponentDiagnosisEngine..." -ForegroundColor Yellow

aws lambda invoke `
    --function-name ComponentDiagnosisEngine `
    --payload $payload `
    --region us-east-1 `
    diagnosis-response.json | Out-Null

Write-Host "`nDiagnosis Response:" -ForegroundColor Green
$result = Get-Content diagnosis-response.json | ConvertFrom-Json

if ($result.statusCode -eq 200) {
    $body = $result.body | ConvertFrom-Json
    
    Write-Host "`nComponent Health Summary:" -ForegroundColor Yellow
    Write-Host "  Total Components: $($body.summary.total_components)"
    Write-Host "  Critical: $($body.summary.critical_components)"
    Write-Host "  Maintenance Required: $($body.summary.maintenance_required)"
    Write-Host "  Elevated: $($body.summary.elevated_components)"
    Write-Host "  Healthy: $($body.summary.healthy_components)"
    
    Write-Host "`nAffected ATA Codes:" -ForegroundColor Yellow
    if ($body.affected_ata_codes.Count -gt 0) {
        foreach ($ata in $body.affected_ata_codes) {
            Write-Host "  - $($ata.jasc_code): $($ata.jasc_description) [$($ata.status)]"
        }
    } else {
        Write-Host "  None"
    }
    
    Write-Host "`nMaintenance Recommendations:" -ForegroundColor Yellow
    if ($body.maintenance_recommendations.Count -gt 0) {
        foreach ($rec in $body.maintenance_recommendations) {
            Write-Host "  - $rec"
        }
    } else {
        Write-Host "  None"
    }
} else {
    Write-Host "Error: $($result.body)" -ForegroundColor Red
}

# Clean up
Remove-Item diagnosis-response.json -ErrorAction SilentlyContinue
