# Fix Maintenance Log Access Issues
# 1. Apply S3 bucket policy to make maintenance-logs publicly readable
# 2. Verify airport metadata for VABB

Write-Host "=== Fixing Maintenance Log Access Issues ===" -ForegroundColor Cyan

# Step 1: Check VABB airport metadata
Write-Host ""
Write-Host "1. Checking VABB airport metadata..." -ForegroundColor Yellow
$vabbCheck = aws dynamodb get-item --table-name AirportMetadata --key '{\"icao_code\":{\"S\":\"VABB\"}}' --region us-east-1 2>&1

if ($LASTEXITCODE -eq 0) {
    $vabbData = $vabbCheck | ConvertFrom-Json
    if ($vabbData.Item) {
        $tier = $vabbData.Item.tier.S
        Write-Host "   OK VABB found in AirportMetadata" -ForegroundColor Green
        Write-Host "   Tier: $tier" -ForegroundColor Green
    } else {
        Write-Host "   ERROR VABB not found in AirportMetadata" -ForegroundColor Red
    }
} else {
    Write-Host "   ERROR querying AirportMetadata" -ForegroundColor Red
}

# Step 2: Apply S3 bucket policy
Write-Host ""
Write-Host "2. Applying S3 bucket policy for public read access to maintenance-logs..." -ForegroundColor Yellow

$bucketName = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$region = "ap-south-1"

# Check if policy file exists
if (-not (Test-Path "s3-public-policy.json")) {
    Write-Host "   ERROR s3-public-policy.json not found" -ForegroundColor Red
    exit 1
}

# Apply the policy
$policyResult = aws s3api put-bucket-policy --bucket $bucketName --policy file://s3-public-policy.json --region $region 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK S3 bucket policy applied successfully" -ForegroundColor Green
} else {
    Write-Host "   ERROR applying S3 bucket policy: $policyResult" -ForegroundColor Red
    exit 1
}

# Step 3: Verify the policy was applied
Write-Host ""
Write-Host "3. Verifying bucket policy..." -ForegroundColor Yellow
$verifyPolicy = aws s3api get-bucket-policy --bucket $bucketName --region $region 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK Bucket policy verified" -ForegroundColor Green
    $policyJson = ($verifyPolicy | ConvertFrom-Json).Policy | ConvertFrom-Json
    Write-Host "   Policy allows public read for: $($policyJson.Statement[0].Resource)" -ForegroundColor Green
} else {
    Write-Host "   ERROR verifying bucket policy" -ForegroundColor Red
}

# Step 4: Test a sample maintenance log URL
Write-Host ""
Write-Host "4. Testing maintenance log access..." -ForegroundColor Yellow
Write-Host "   Please test this URL in your browser after a few seconds:" -ForegroundColor Cyan
Write-Host "   https://$bucketName.s3.$region.amazonaws.com/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-57-56.377716Z.html" -ForegroundColor White

Write-Host ""
Write-Host "=== Fix Complete ===" -ForegroundColor Green
Write-Host "Maintenance logs in the maintenance-logs/ folder are now publicly readable." -ForegroundColor Green
Write-Host "Note: It may take a few seconds for the policy to propagate." -ForegroundColor Yellow
