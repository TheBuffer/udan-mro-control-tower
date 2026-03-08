# Fix S3 Maintenance Logs Public Access
$bucketName = "udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z"
$region = "ap-south-1"

Write-Host "=== Fixing S3 Maintenance Logs Access ===" -ForegroundColor Cyan
Write-Host "Bucket: $bucketName"
Write-Host "Region: $region"
Write-Host ""

# Step 1: Check current Block Public Access settings
Write-Host "1. Checking Block Public Access settings..." -ForegroundColor Yellow
$blockSettings = aws s3api get-public-access-block --bucket $bucketName --region $region 2>&1

if ($LASTEXITCODE -ne 0) {
    Write-Host "   No Block Public Access configuration found" -ForegroundColor Yellow
} else {
    Write-Host "   Current settings:" -ForegroundColor White
    Write-Host $blockSettings
}

# Step 2: Disable Block Public Access
Write-Host ""
Write-Host "2. Disabling Block Public Access..." -ForegroundColor Yellow
aws s3api put-public-access-block --bucket $bucketName --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false" --region $region

if ($LASTEXITCODE -eq 0) {
    Write-Host "   Block Public Access disabled" -ForegroundColor Green
} else {
    Write-Host "   Failed to disable Block Public Access" -ForegroundColor Red
    Write-Host "   Trying to continue anyway..." -ForegroundColor Yellow
}

# Step 3: Create bucket policy JSON
Write-Host ""
Write-Host "3. Creating bucket policy..." -ForegroundColor Yellow
$policyJson = @"
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadMaintenanceLogs",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::$bucketName/maintenance-logs/*"
    }
  ]
}
"@

$policyFile = "temp-s3-policy.json"
[System.IO.File]::WriteAllText($policyFile, $policyJson)

# Step 4: Apply bucket policy
Write-Host ""
Write-Host "4. Applying bucket policy..." -ForegroundColor Yellow
aws s3api put-bucket-policy --bucket $bucketName --policy file://$policyFile --region $region

if ($LASTEXITCODE -eq 0) {
    Write-Host "   Bucket policy applied successfully" -ForegroundColor Green
} else {
    Write-Host "   Failed to apply bucket policy" -ForegroundColor Red
    Remove-Item $policyFile -ErrorAction SilentlyContinue
    exit 1
}

Remove-Item $policyFile -ErrorAction SilentlyContinue

# Step 5: Verify access
Write-Host ""
Write-Host "5. Verifying public access..." -ForegroundColor Yellow
$logs = aws s3 ls s3://$bucketName/maintenance-logs/ --recursive --region $region | Select-Object -First 5

if ($logs) {
    Write-Host "   Found maintenance logs:" -ForegroundColor Green
    $logs | ForEach-Object {
        if ($_ -match '(\S+\s+\S+)\s+(\d+)\s+(.+)') {
            Write-Host "   - $($matches[3])"
        }
    }
    
    $firstLog = $logs[0]
    if ($firstLog -match '(\S+\s+\S+)\s+(\d+)\s+(.+)') {
        $testFile = $matches[3]
        $testUrl = "https://$bucketName.s3.$region.amazonaws.com/$testFile"
        Write-Host ""
        Write-Host "   Test URL:" -ForegroundColor Yellow
        Write-Host "   $testUrl" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "   Testing access..." -ForegroundColor White
        
        try {
            $response = Invoke-WebRequest -Uri $testUrl -Method Head -ErrorAction Stop
            Write-Host "   Public access is working! Status: $($response.StatusCode)" -ForegroundColor Green
        } catch {
            Write-Host "   Public access test failed: $($_.Exception.Message)" -ForegroundColor Red
            Write-Host "   The bucket policy may need a few seconds to propagate." -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "   No maintenance logs found yet" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== Complete ===" -ForegroundColor Green
Write-Host "Maintenance logs should now be publicly accessible" -ForegroundColor Green
Write-Host ""
