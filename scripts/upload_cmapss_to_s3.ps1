# Upload CMAPSS data files to S3
# This makes the NASA turbofan engine degradation data available to Lambda

$BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$REGION = "us-east-1"
$CMAPSS_DIR = "CMAPSSData"

Write-Host "Uploading CMAPSS data files to S3..." -ForegroundColor Cyan

# Upload all CMAPSS data files
$files = Get-ChildItem -Path $CMAPSS_DIR -File

foreach ($file in $files) {
    $s3Key = "cmapss-data/$($file.Name)"
    Write-Host "  Uploading $($file.Name)..." -ForegroundColor Gray
    
    aws s3 cp "$CMAPSS_DIR/$($file.Name)" "s3://$BUCKET/$s3Key" --region $REGION
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "    Uploaded to s3://$BUCKET/$s3Key" -ForegroundColor Green
    } else {
        Write-Host "    Failed to upload $($file.Name)" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "CMAPSS data upload complete!" -ForegroundColor Green
$s3Path = "s3://$BUCKET/cmapss-data/"
Write-Host "Files available at: $s3Path" -ForegroundColor Cyan
