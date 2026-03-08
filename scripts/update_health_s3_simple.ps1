# Simple script to update S3 locations for known aircraft

$ErrorActionPreference = "Stop"

Write-Host "Updating S3 locations for known aircraft..." -ForegroundColor Cyan

$REGION = "us-east-1"
$TABLE_NAME = "UdanMRO-AircraftHealth"
$BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"

# Known aircraft in DynamoDB
$aircraft = @("VT-FXP", "VT-HKC", "VT-SYW")

foreach ($reg in $aircraft) {
    Write-Host ""
    Write-Host "Processing $reg..." -ForegroundColor Yellow
    
    # Find latest S3 file for this aircraft
    $s3Files = aws s3 ls "s3://$BUCKET/aircraft-health/$reg/" --recursive --region ap-south-1
    
    if ($s3Files) {
        $latestFile = ($s3Files | Select-Object -Last 1) -replace '^\s+\S+\s+\S+\s+\d+\s+', ''
        $s3Location = "s3://$BUCKET/$latestFile"
        
        Write-Host "  Found: $latestFile" -ForegroundColor Green
        
        # Get existing record
        $query = aws dynamodb query `
            --table-name $TABLE_NAME `
            --key-condition-expression "aircraft_registration = :reg" `
            --expression-attribute-values '{":reg":{"S":"' + $reg + '"}}' `
            --region $REGION `
            --limit 1
        
        $result = $query | ConvertFrom-Json
        
        if ($result.Items.Count -gt 0) {
            $timestamp = $result.Items[0].data_timestamp.S
            
            # Update with S3 location
            aws dynamodb update-item `
                --table-name $TABLE_NAME `
                --key '{" aircraft_registration":{"S":"' + $reg + '"},"data_timestamp":{"S":"' + $timestamp + '"}}' `
                --update-expression "SET s3_data_location = :loc" `
                --expression-attribute-values '{":loc":{"S":"' + $s3Location + '"}}' `
                --region $REGION
            
            Write-Host "  Updated DynamoDB record" -ForegroundColor Green
        } else {
            Write-Host "  No DynamoDB record found" -ForegroundColor Red
        }
    } else {
        Write-Host "  No S3 files found" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Done! Test with:" -ForegroundColor Green
Write-Host '  $payload = ''{"aircraft_registration":"VT-FXP"}''; $bytes = [System.Text.Encoding]::UTF8.GetBytes($payload); $base64 = [Convert]::ToBase64String($bytes); aws lambda invoke --function-name DegradationPrediction --payload $base64 --region us-east-1 response.json; Get-Content response.json' -ForegroundColor White
Write-Host ""
