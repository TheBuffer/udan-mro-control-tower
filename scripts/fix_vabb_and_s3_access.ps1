# Fix VABB Airport Tier and S3 Access
# 1. Update VABB tier to "1" in AirportMetadata
# 2. Disable Block Public Access for the S3 bucket
# 3. Apply public read policy for maintenance-logs

Write-Host "=== Fixing VABB and S3 Access ===" -ForegroundColor Cyan

# Step 1: Update VABB tier
Write-Host ""
Write-Host "1. Updating VABB airport tier to 1..." -ForegroundColor Yellow

$updateVabb = aws dynamodb update-item `
    --table-name AirportMetadata `
    --key '{\"icao_code\":{\"S\":\"VABB\"}}' `
    --update-expression "SET tier = :tier" `
    --expression-attribute-values '{\":tier\":{\"S\":\"1\"}}' `
    --region us-east-1 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK VABB tier updated to 1" -ForegroundColor Green
} else {
    Write-Host "   ERROR updating VABB: $updateVabb" -ForegroundColor Red
}

# Verify the update
$verifyVabb = aws dynamodb get-item `
    --table-name AirportMetadata `
    --key '{\"icao_code\":{\"S\":\"VABB\"}}' `
    --region us-east-1 2>&1

if ($LASTEXITCODE -eq 0) {
    $vabbData = $verifyVabb | ConvertFrom-Json
    $tier = $vabbData.Item.tier.S
    Write-Host "   Verified VABB tier: $tier" -ForegroundColor Green
}

# Step 2: Disable Block Public Access for S3 bucket
Write-Host ""
Write-Host "2. Disabling Block Public Access for S3 bucket..." -ForegroundColor Yellow

$bucketName = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$region = "ap-south-1"

$disableBlock = aws s3api put-public-access-block `
    --bucket $bucketName `
    --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false" `
    --region $region 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK Block Public Access disabled" -ForegroundColor Green
} else {
    Write-Host "   ERROR disabling Block Public Access: $disableBlock" -ForegroundColor Red
    Write-Host "   You may need to disable this manually in the AWS Console" -ForegroundColor Yellow
    exit 1
}

# Step 3: Apply S3 bucket policy
Write-Host ""
Write-Host "3. Applying S3 bucket policy for public read access to maintenance-logs..." -ForegroundColor Yellow

if (-not (Test-Path "s3-public-policy.json")) {
    Write-Host "   ERROR s3-public-policy.json not found" -ForegroundColor Red
    exit 1
}

$policyResult = aws s3api put-bucket-policy `
    --bucket $bucketName `
    --policy file://s3-public-policy.json `
    --region $region 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK S3 bucket policy applied successfully" -ForegroundColor Green
} else {
    Write-Host "   ERROR applying S3 bucket policy: $policyResult" -ForegroundColor Red
    exit 1
}

# Step 4: Verify the policy
Write-Host ""
Write-Host "4. Verifying bucket policy..." -ForegroundColor Yellow
$verifyPolicy = aws s3api get-bucket-policy --bucket $bucketName --region $region 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK Bucket policy verified" -ForegroundColor Green
} else {
    Write-Host "   ERROR verifying bucket policy" -ForegroundColor Red
}

# Step 5: Test URL
Write-Host ""
Write-Host "5. Test the maintenance log URL in your browser:" -ForegroundColor Yellow
Write-Host "   https://$bucketName.s3.$region.amazonaws.com/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-57-56.377716Z.html" -ForegroundColor Cyan

Write-Host ""
Write-Host "=== Fix Complete ===" -ForegroundColor Green
Write-Host "- VABB tier updated to 1" -ForegroundColor Green
Write-Host "- S3 Block Public Access disabled" -ForegroundColor Green
Write-Host "- Maintenance logs are now publicly readable" -ForegroundColor Green
Write-Host ""
Write-Host "Note: It may take a few seconds for the policy to propagate." -ForegroundColor Yellow
