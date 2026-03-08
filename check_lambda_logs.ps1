# Check Lambda logs

$REGION = "us-east-1"
$FUNCTION_NAME = "CopilotAircraftStatus"

Write-Host "Fetching recent Lambda logs..." -ForegroundColor Cyan

# Get log group
$logGroup = "/aws/lambda/$FUNCTION_NAME"

# Get recent log streams
$streams = aws logs describe-log-streams --log-group-name $logGroup --region $REGION --order-by LastEventTime --descending --max-items 1 --output json 2>&1 | ConvertFrom-Json

if ($streams.logStreams) {
    $latestStream = $streams.logStreams[0].logStreamName
    Write-Host "Latest log stream: $latestStream" -ForegroundColor Yellow
    
    # Get log events
    $events = aws logs get-log-events --log-group-name $logGroup --log-stream-name $latestStream --region $REGION --output json 2>&1 | ConvertFrom-Json
    
    Write-Host "`nRecent log events:" -ForegroundColor Cyan
    foreach ($event in $events.events | Select-Object -Last 20) {
        Write-Host $event.message
    }
} else {
    Write-Host "No log streams found" -ForegroundColor Red
}
