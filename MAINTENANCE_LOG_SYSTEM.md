# Maintenance Log System

## Overview

The Maintenance Log Creator generates professional HTML maintenance log documents and stores them in S3. These documents can be easily converted to PDF or printed directly from a browser.

## How It Works

1. **Generate Log**: Ask Bedrock Agent to create a maintenance log for an aircraft
2. **HTML Document**: System generates a formatted HTML document with:
   - Aircraft information
   - Maintenance status and type
   - ATA codes (only if maintenance required)
   - Work description
   - Component summary
   - Advisory notes for elevated components
3. **S3 Storage**: Document is automatically uploaded to S3
4. **Access**: You receive both S3 and HTTPS URLs to access the document

## Storage Location

Maintenance logs are stored in S3 with the following structure:

```
s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/
  maintenance-logs/
    {aircraft_registration}/
      {year}/
        {month}/
          {day}/
            maintenance-log-{timestamp}.html
```

Example:
```
s3://udanmrodatastack-rawdatabucket57f26c03-uciok0uey75z/
  maintenance-logs/
    VT-KKJ/
      2026/
        03/
          07/
            maintenance-log-2026-03-07T16-46-00.000000Z.html
```

## Accessing Logs

### Via S3 URL
```
s3://bucket-name/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-46-00.000000Z.html
```

### Via HTTPS URL
```
https://bucket-name.s3.us-east-1.amazonaws.com/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-46-00.000000Z.html
```

## Converting to PDF

### Option 1: Browser Print
1. Open the HTTPS URL in a browser
2. Press Ctrl+P (Windows) or Cmd+P (Mac)
3. Select "Save as PDF"
4. Save the PDF

### Option 2: AWS CLI
```powershell
# Download the HTML file
aws s3 cp s3://bucket-name/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-46-00.000000Z.html ./maintenance-log.html

# Open in browser and print to PDF
start ./maintenance-log.html
```

### Option 3: Automated PDF Generation (Future Enhancement)
Consider adding a Lambda function with headless Chrome (Puppeteer) to automatically generate PDFs.

## Document Contents

### Header Section
- Aircraft Maintenance Log title
- UDAN MRO branding
- Generation timestamp

### Aircraft Information
- Registration number
- Date and timestamp
- Current location and airport tier

### Maintenance Status
- Maintenance type (color-coded badge):
  - Green: No Significant Maintenance
  - Yellow: Routine/Elevated Monitoring
  - Orange: Maintenance Required
  - Red: Critical
- ATA codes (only if maintenance needed)

### Work Description
- Detailed description of required work
- Component-specific issues
- Maintenance actions needed

### Component Summary
- Total components analyzed
- Critical components count
- Maintenance required count
- Elevated (monitoring) count
- Healthy components count

### Advisory Notes (if applicable)
- Elevated components requiring monitoring
- Affected sensors
- Recommendations for next steps

### Footer
- Auto-generation notice
- Timestamp
- Contact information

## Example Usage

### Via Bedrock Agent
```
"Create a maintenance log for VT-KKJ"
```

Response includes:
```json
{
  "aircraft_registration": "VT-KKJ",
  "date": "2026-03-07",
  "maintenance_type": "No Significant Maintenance",
  "document_location": "s3://bucket/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-46-00.000000Z.html",
  "document_url": "https://bucket.s3.us-east-1.amazonaws.com/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-46-00.000000Z.html"
}
```

### Via AWS CLI
```powershell
# List all logs for an aircraft
aws s3 ls s3://bucket-name/maintenance-logs/VT-KKJ/ --recursive

# Download a specific log
aws s3 cp s3://bucket-name/maintenance-logs/VT-KKJ/2026/03/07/maintenance-log-2026-03-07T16-46-00.000000Z.html ./

# Download all logs for an aircraft
aws s3 sync s3://bucket-name/maintenance-logs/VT-KKJ/ ./VT-KKJ-logs/
```

## Styling

The HTML document includes:
- Professional styling with print-optimized CSS
- Color-coded status badges
- Responsive layout
- Print-friendly formatting (removes shadows, adjusts margins)
- Clean, readable typography

## Security

- Documents are stored in private S3 bucket
- Access requires AWS credentials
- HTTPS URLs can be made public via S3 bucket policies if needed
- Consider adding pre-signed URLs for temporary access

## Future Enhancements

1. **PDF Generation**: Add Lambda function with Puppeteer/Chrome to auto-generate PDFs
2. **Email Delivery**: Send maintenance logs via email to maintenance team
3. **Digital Signatures**: Add cryptographic signatures for compliance
4. **Archival**: Implement lifecycle policies for long-term storage
5. **Search**: Add DynamoDB index for quick log retrieval
6. **Templates**: Support multiple log templates for different maintenance types
7. **Attachments**: Include sensor charts and diagnostic images
