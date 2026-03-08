# Enable Public Access for Maintenance Logs in S3

$bucketName = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$region = "ap-south-1"

Write-Host "=== Enabling Public Access for Maintenance Logs ===" -ForegroundColor Cyan
Write-Host ""

# Step 1: Disable Block Public Access
Write-Host "1. Disabling Block Public Access..." -ForegroundColor Yellow
aws s3api put-public-access-block `
    --bucket $bucketName `
    --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false" `
    --region $region

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK Block Public Access disabled" -ForegroundColor Green
} else {
    Write-Host "   ERROR Failed to disable Block Public Access" -ForegroundColor Red
    Write-Host "   You may need to do this manually in AWS Console" -ForegroundColor Yellow
    exit 1
}

# Step 2: Apply bucket policy
Write-Host ""
Write-Host "2. Applying bucket policy for maintenance-logs..." -ForegroundColor Yellow
aws s3api put-bucket-policy `
    --bucket $bucketName `
    --policy file://s3-public-policy.json `
    --region $region

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK Bucket policy applied" -ForegroundColor Green
} else {
    Write-Host "   ERROR Failed to apply bucket policy" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== Complete ===" -ForegroundColor Green
Write-Host "Maintenance logs are now publicly accessible via HTTPS URLs" -ForegroundColor Green
Write-Host ""
Write-Host "Test URL:" -ForegroundColor Yellow
Write-Host "https://$bucketName.s3.$region.amazonaws.com/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-57-56.377716Z.html" -ForegroundColor Cyan
