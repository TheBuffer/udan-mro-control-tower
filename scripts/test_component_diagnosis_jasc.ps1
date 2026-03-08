# Test Component Diagnosis Lambda with JASC codes

$FUNCTION_NAME = "ComponentDiagnosisEngine"
$REGION = "us-east-1"
$AIRCRAFT = "VT-HKC"

Write-Host "Testing Component Diagnosis for: $AIRCRAFT" -ForegroundColor Cyan

# Create payload
$payload = @{
    aircraft_registration = $AIRCRAFT
} | ConvertTo-Json -Compress

$tempFile = [System.IO.Path]::GetTempFileName()
$payload | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline

# Invoke Lambda
aws lambda invoke `
    --function-name $FUNCTION_NAME `
    --payload "fileb://$tempFile" `
    --region $REGION `
    response.json

if ($LASTEXITCODE -eq 0 -and (Test-Path response.json)) {
    $response = Get-Content response.json -Raw | ConvertFrom-Json
    
    if ($response.statusCode -eq 200) {
        $body = $response.body | ConvertFrom-Json
        
        Write-Host "`n========================================" -ForegroundColor Cyan
        Write-Host "Component Health Summary" -ForegroundColor Cyan
        Write-Host "========================================" -ForegroundColor Cyan
        
        foreach ($comp in $body.component_health.PSObject.Properties) {
            $health = $comp.Value
            Write-Host "`n$($health.component_name) (JASC $($health.jasc_code))" -ForegroundColor White
            Write-Host "  ATA: $($health.jasc_description)" -ForegroundColor Gray
            Write-Host "  Health Score: $($health.health_score)" -ForegroundColor $(if ($health.health_score -lt 0.7) { 'Red' } elseif ($health.health_score -lt 0.85) { 'Yellow' } else { 'Green' })
            Write-Host "  Status: $($health.status.ToUpper())" -ForegroundColor White
            Write-Host "  Priority: $($health.priority)" -ForegroundColor White
        }
        
        if ($body.maintenance_recommendations -and $body.maintenance_recommendations.Count -gt 0) {
            Write-Host "`n========================================" -ForegroundColor Cyan
            Write-Host "Maintenance Recommendations" -ForegroundColor Cyan
            Write-Host "========================================" -ForegroundColor Cyan
            
            foreach ($rec in $body.maintenance_recommendations) {
                Write-Host "`n[$($rec.priority)] $($rec.component_name) (JASC $($rec.jasc_code))" -ForegroundColor $(if ($rec.priority -like '*URGENT*') { 'Red' } elseif ($rec.priority -like '*High*') { 'Yellow' } else { 'White' })
                Write-Host "  ATA Chapter: $($rec.jasc_description)" -ForegroundColor Gray
                Write-Host "  Health Score: $($rec.health_score)" -ForegroundColor White
                Write-Host "  Action: $($rec.action_required)" -ForegroundColor White
                
                if ($rec.top_concerns -and $rec.top_concerns.Count -gt 0) {
                    Write-Host "  Top Concerns:" -ForegroundColor Yellow
                    foreach ($concern in $rec.top_concerns) {
                        $devPct = [math]::Round($concern.deviation_pct * 100, 2)
                        Write-Host "    - $($concern.sensor_name): $devPct% deviation ($($concern.concern_level))" -ForegroundColor White
                    }
                }
            }
        } else {
            Write-Host "`nNo maintenance recommendations - all components healthy!" -ForegroundColor Green
        }
        
        Write-Host "`n========================================" -ForegroundColor Cyan
        Write-Host "Summary" -ForegroundColor Cyan
        Write-Host "========================================" -ForegroundColor Cyan
        Write-Host "Total Components: $($body.summary.total_components)" -ForegroundColor White
        Write-Host "Critical: $($body.summary.critical_components)" -ForegroundColor $(if ($body.summary.critical_components -gt 0) { 'Red' } else { 'Green' })
        Write-Host "Maintenance Required: $($body.summary.maintenance_required)" -ForegroundColor $(if ($body.summary.maintenance_required -gt 0) { 'Yellow' } else { 'Green' })
        Write-Host "Elevated: $($body.summary.elevated_components)" -ForegroundColor White
        Write-Host "Healthy: $($body.summary.healthy_components)" -ForegroundColor Green
        
    } else {
        Write-Host "Lambda returned error: $($response.body)" -ForegroundColor Red
    }
} else {
    Write-Host "Failed to invoke Lambda or response file not found" -ForegroundColor Red
}

# Cleanup
if (Test-Path $tempFile) {
    Remove-Item $tempFile -Force -ErrorAction SilentlyContinue
}
if (Test-Path response.json) {
    Remove-Item response.json -Force -ErrorAction SilentlyContinue
}
