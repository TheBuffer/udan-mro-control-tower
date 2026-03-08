#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Set up CloudFront distribution for UDAN MRO Dashboard
.DESCRIPTION
    Creates a CloudFront distribution with HTTPS support for the S3-hosted dashboard
#>

$ErrorActionPreference = "Stop"

# Configuration
$BUCKET_NAME = "udan-mro-dashboard"
$REGION = "us-east-1"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CloudFront Distribution Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Creating CloudFront distribution..." -ForegroundColor Yellow
Write-Host "This may take 10-15 minutes to deploy globally." -ForegroundColor Gray
Write-Host ""

# CloudFront distribution configuration
$distributionConfig = @"
{
    "CallerReference": "udan-mro-dashboard-$(Get-Date -Format 'yyyyMMddHHmmss')",
    "Comment": "UDAN MRO Dashboard Distribution",
    "Enabled": true,
    "Origins": {
        "Quantity": 1,
        "Items": [
            {
                "Id": "S3-$BUCKET_NAME",
                "DomainName": "$BUCKET_NAME.s3-website-$REGION.amazonaws.com",
                "CustomOriginConfig": {
                    "HTTPPort": 80,
                    "HTTPSPort": 443,
                    "OriginProtocolPolicy": "http-only"
                }
            }
        ]
    },
    "DefaultRootObject": "index.html",
    "DefaultCacheBehavior": {
        "TargetOriginId": "S3-$BUCKET_NAME",
        "ViewerProtocolPolicy": "redirect-to-https",
        "AllowedMethods": {
            "Quantity": 2,
            "Items": ["GET", "HEAD"],
            "CachedMethods": {
                "Quantity": 2,
                "Items": ["GET", "HEAD"]
            }
        },
        "ForwardedValues": {
            "QueryString": false,
            "Cookies": {
                "Forward": "none"
            }
        },
        "MinTTL": 0,
        "DefaultTTL": 86400,
        "MaxTTL": 31536000,
        "Compress": true
    },
    "CustomErrorResponses": {
        "Quantity": 1,
        "Items": [
            {
                "ErrorCode": 404,
                "ResponsePagePath": "/index.html",
                "ResponseCode": "200",
                "ErrorCachingMinTTL": 300
            }
        ]
    },
    "PriceClass": "PriceClass_100",
    "ViewerCertificate": {
        "CloudFrontDefaultCertificate": true
    }
}
"@

$configFile = [System.IO.Path]::GetTempFileName()
$distributionConfig | Out-File -FilePath $configFile -Encoding utf8

Write-Host "Creating distribution..." -ForegroundColor Yellow
$result = aws cloudfront create-distribution --distribution-config file://$configFile | ConvertFrom-Json

Remove-Item $configFile

if ($LASTEXITCODE -eq 0) {
    $distributionId = $result.Distribution.Id
    $domainName = $result.Distribution.DomainName
    
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "CloudFront Distribution Created!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Distribution ID: $distributionId" -ForegroundColor Yellow
    Write-Host "Domain Name: $domainName" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "HTTPS URL:" -ForegroundColor Cyan
    Write-Host "  https://$domainName" -ForegroundColor White
    Write-Host ""
    Write-Host "Status: Deploying (this takes 10-15 minutes)" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To check deployment status:" -ForegroundColor Gray
    Write-Host "  aws cloudfront get-distribution --id $distributionId --query 'Distribution.Status'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "To invalidate cache after updates:" -ForegroundColor Gray
    Write-Host "  aws cloudfront create-invalidation --distribution-id $distributionId --paths '/*'" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host "  ✗ Failed to create CloudFront distribution" -ForegroundColor Red
    exit 1
}
