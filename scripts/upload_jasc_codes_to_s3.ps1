# Upload JASC Codes Reference to S3
# This makes the codes available for Bedrock AI to reference

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Upload JASC Codes to S3" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Configuration
$REGION = "us-east-1"
$S3_BUCKET = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$LOCAL_FILE = "data/jasc_codes_reference.json"
$S3_KEY = "reference-data/jasc_codes_reference.json"

Write-Host "`n[1/2] Checking file exists..." -ForegroundColor Yellow

if (-not (Test-Path $LOCAL_FILE)) {
    Write-Host "ERROR: File not found: $LOCAL_FILE" -ForegroundColor Red
    exit 1
}

Write-Host "File found: $LOCAL_FILE" -ForegroundColor Green

Write-Host "`n[2/2] Uploading to S3..." -ForegroundColor Yellow

aws s3 cp $LOCAL_FILE "s3://$S3_BUCKET/$S3_KEY" --region $REGION

if ($LASTEXITCODE -eq 0) {
    Write-Host "Successfully uploaded to s3://$S3_BUCKET/$S3_KEY" -ForegroundColor Green
} else {
    Write-Host "ERROR: Upload failed" -ForegroundColor Red
    exit 1
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Upload Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nJASC Codes Reference Location:" -ForegroundColor White
Write-Host "  s3://$S3_BUCKET/$S3_KEY" -ForegroundColor Cyan
Write-Host "`nBedrock AI can now access these codes for maintenance code assignment." -ForegroundColor White
