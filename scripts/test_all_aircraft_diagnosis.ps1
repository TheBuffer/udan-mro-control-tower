# Test Component Diagnosis for all aircraft to find ones with issues

$FUNCTION_NAME = "ComponentDiagnosisEngine"
$REGION = "us-east-1"

Write-Host "Testing Component Diagnosis for all aircraft..." -ForegroundColor Cyan

# Get all aircraft
$aircraft = @('VT-FXP', 'VT-HKC', 'VT-KKJ', 'VT-KNS', 'VT-LTQ', 'VT-MDC', 'VT-OWY', 'VT-OXZ', 
              'VT-OZP', 'VT-PCF', 'VT-PCM', 'VT-PDF', 'VT-PGN', 'VT-PIQ', 'VT-PIW', 'VT-PNY',
              'VT-PPS', 'VT-PSO', 'VT-PTU', 'VT-PZK', 'VT-QAD', 'VT-QAK', 'VT-QAX', 'VT-QHE',
              'VT-QHN', 'VT-SYW')

$aircraftWithIssues = @()
$counter = 0

foreach ($reg in $aircraft) {
    $counter++
    Write-Host "`n[$counter/$($aircraft.Count)] Testing $reg..." -ForegroundColor Yellow
    
    $payload = @{ aircraft_registration = $reg } | ConvertTo-Json -Compress
    $tempFile = [System.IO.Path]::GetTempFileName()
    $payload | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline
    
    try {
        aws lambda invoke `
            --function-name $FUNCTION_NAME `
            --payload "fileb://$tempFile" `
            --region $REGION `
            --log-type None `
            response.json 2>&1 | Out-Null
        
        if (Test-Path response.json) {
            $response = Get-Content response.json -Raw | ConvertFrom-Json
            
            if ($response.statusCode -eq 200) {
                $body = $response.body | ConvertFrom-Json
                
                $hasIssues = $false
                $issueCount = 0
                
                # Check for maintenance recommendations
                if ($body.maintenance_recommendations -and $body.maintenance_recommendations.Count -gt 0) {
                    $hasIssues = $true
                    $issueCount = $body.maintenance_recommendations.Count
                }
                
                # Check summary
                $critical = $body.summary.critical_components
                $maintenance = $body.summary.maintenance_required
                $elevated = $body.summary.elevated_components
                
                if ($hasIssues) {
                    Write-Host "  FOUND ISSUES: $issueCount recommendations" -ForegroundColor Red
                    Write-Host "    Critical: $critical, Maintenance: $maintenance, Elevated: $elevated" -ForegroundColor Yellow
                    
                    $aircraftWithIssues += @{
                        registration = $reg
                        recommendations = $issueCount
                        critical = $critical
                        maintenance = $maintenance
                        elevated = $elevated
                    }
                } else {
                    Write-Host "  All healthy" -ForegroundColor Green
                }
            } else {
                Write-Host "  Error: $($response.body)" -ForegroundColor Red
            }
        }
    }
    catch {
        Write-Host "  Exception: $($_.Exception.Message)" -ForegroundColor Red
    }
    finally {
        if (Test-Path $tempFile) {
            Remove-Item $tempFile -Force -ErrorAction SilentlyContinue
        }
        if (Test-Path response.json) {
            Remove-Item response.json -Force -ErrorAction SilentlyContinue
        }
    }
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Total aircraft tested: $($aircraft.Count)" -ForegroundColor White
Write-Host "Aircraft with issues: $($aircraftWithIssues.Count)" -ForegroundColor $(if ($aircraftWithIssues.Count -gt 0) { 'Yellow' } else { 'Green' })

if ($aircraftWithIssues.Count -gt 0) {
    Write-Host "`nAircraft with maintenance needs:" -ForegroundColor Yellow
    foreach ($ac in $aircraftWithIssues) {
        Write-Host "  $($ac.registration): $($ac.recommendations) recommendations (C:$($ac.critical) M:$($ac.maintenance) E:$($ac.elevated))" -ForegroundColor White
    }
}
