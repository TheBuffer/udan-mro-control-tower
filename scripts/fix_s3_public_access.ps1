# Fix S3 Public Access for Maintenance Logs

$bucketName = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$region = "ap-south-1"

Write-Host "Fixing S3 public access for maintenance logs..." -ForegroundColor Cyan
Write-Host "Bucket: $bucketName" -ForegroundColor White
Write-Host "Region: $region" -ForegroundColor White
Write-Host ""

# Step 1: Disable Block Public Access
Write-Host "1. Disabling Block Public Access..." -ForegroundColor Yellow
aws s3api put-public-access-block --bucket $bucketName --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false" --region $region

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK" -ForegroundColor Green
} else {
    Write-Host "   Failed (may already be disabled)" -ForegroundColor Yellow
}

# Step 2: Create policy file
Write-Host ""
Write-Host "2. Creating bucket policy..." -ForegroundColor Yellow
$policy = @{
    Version = "2012-10-17"
    Statement = @(
        @{
            Sid = "PublicReadMaintenanceLogs"
            Effect = "Allow"
            Principal = "*"
            Action = "s3:GetObject"
            Resource = "arn:aws:s3:::$bucketName/maintenance-logs/*"
        }
    )
} | ConvertTo-Json -Depth 10

$policy | Out-File -FilePath "temp-policy.json" -Encoding utf8

# Step 3: Apply policy
Write-Host "3. Applying bucket policy..." -ForegroundColor Yellow
aws s3api put-bucket-policy --bucket $bucketName --policy file://temp-policy.json --region $region

if ($LASTEXITCODE -eq 0) {
    Write-Host "   OK" -ForegroundColor Green
} else {
    Write-Host "   Failed" -ForegroundColor Red
}

Remove-Item "temp-policy.json" -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Done! Maintenance logs should now be publicly accessible." -ForegroundColor Green
Write-Host ""
Write-Host "Test with:" -ForegroundColor Yellow
Write-Host "https://$bucketName.s3.$region.amazonaws.com/maintenance-logs/" -ForegroundColor Cyan
