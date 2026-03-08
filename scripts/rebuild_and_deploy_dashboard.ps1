# Rebuild and Deploy Dashboard with Production Config

$bucketName = "udan-mro-dashboard"
$region = "us-east-1"
$distributionId = "E25Q4J0I739WLL"

Write-Host "Rebuilding dashboard with production configuration..." -ForegroundColor Cyan

# Navigate to dashboard directory
Push-Location dashboard

try {
    # Build with production env
    Write-Host "Building dashboard..." -ForegroundColor Yellow
    npm run build
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Build failed!" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "Build complete!" -ForegroundColor Green
    
    # Deploy to S3
    Write-Host "Deploying to S3..." -ForegroundColor Yellow
    aws s3 sync dist/ s3://$bucketName/ --delete --region $region
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "Dashboard deployed successfully!" -ForegroundColor Green
        
        # Invalidate CloudFront cache
        Write-Host "Invalidating CloudFront cache..." -ForegroundColor Yellow
        aws cloudfront create-invalidation --distribution-id $distributionId --paths "/*" --region us-east-1
        
        Write-Host ""
        Write-Host "CloudFront URL: https://dae77jnaco4z7.cloudfront.net" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Cache invalidation in progress (2-5 minutes)" -ForegroundColor Yellow
        Write-Host "The maintenance log feature should work after cache clears" -ForegroundColor Green
    } else {
        Write-Host "Deployment failed!" -ForegroundColor Red
        exit 1
    }
    
} finally {
    Pop-Location
}
