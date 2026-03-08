# Fix Bedrock Agent Model Configuration
# Changes from direct model to cross-region inference profile

$ErrorActionPreference = "Stop"

$AGENT_ID = "NSZQOEM1SL"
$REGION = "ap-south-1"

Write-Host "Fixing Bedrock Agent model configuration..." -ForegroundColor Cyan

# Get current agent configuration
Write-Host "`nStep 1: Getting current agent configuration..." -ForegroundColor Yellow
$agentJson = aws bedrock-agent get-age