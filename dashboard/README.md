# UDAN MRO Control Tower Dashboard

React + TypeScript dashboard for the UDAN MRO predictive maintenance system.

## Features

- **Interactive India Map**: Displays all 21 airports color-coded by tier
  - Green: Tier 1 (Major Hubs with full MRO)
  - Yellow: Tier 2 (Regional airports with limited MRO)
  - Red: Tier 3 (UDAN airports with no MRO)
- **Airport Details**: Click any airport to view detailed information
- **Fleet Overview**: Summary statistics and aircraft status
- **Responsive Design**: Works on desktop and mobile

## Setup

### Prerequisites

- Node.js 18+ and npm
- AWS Lambda functions deployed (see backend setup)

### Installation

```bash
cd dashboard
npm install
```

### Configuration

Create a `.env` file in the dashboard directory:

```env
VITE_API_BASE_URL=https://your-api-gateway-url.execute-api.us-east-1.amazonaws.com
```

### Development

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Build for Production

```bash
npm run build
```

The build output will be in the `dist/` directory.

### Deploy to S3

```bash
# Build the app
npm run build

# Upload to S3
aws s3 sync dist/ s3://your-dashboard-bucket/ --delete

# Invalidate CloudFront cache (if using CloudFront)
aws cloudfront create-invalidation --distribution-id YOUR_DIST_ID --paths "/*"
```

## Project Structure

```
dashboard/
├── src/
│   ├── components/       # React components
│   │   └── IndiaMap.tsx  # Interactive map component
│   ├── data/             # Static data
│   │   └── airports.ts   # Airport data with coordinates
│   ├── services/         # API services
│   │   └── api.ts        # API client
│   ├── types/            # TypeScript types
│   │   └── index.ts      # Type definitions
│   ├── App.tsx           # Main app component
│   ├── App.css           # App styles
│   ├── main.tsx          # Entry point
│   └── index.css         # Global styles
├── public/               # Static assets
├── index.html            # HTML template
├── package.json          # Dependencies
├── tsconfig.json         # TypeScript config
└── vite.config.ts        # Vite config
```

## Airport Tier Classification

### Tier 1: Major Hubs (5 airports)
- Full MRO capabilities
- 24/7 support
- Heavy maintenance, engine overhaul, component repair
- Airports: VIDP (Delhi), VABB (Mumbai), VOBL (Bangalore), VOMM (Chennai), VECC (Kolkata)

### Tier 2: Regional (6 airports)
- Limited MRO capabilities
- Line maintenance and routine inspections only
- Daytime support
- Airports: VAPO (Pune), VABP (Patna), VAGO (Goa), VABV (Vadodara), VOCI (Coimbatore), VOBZ (Visakhapatnam)

### Tier 3: UDAN (10 airports)
- No MRO facilities
- Must ferry to Tier 1/2 for repairs
- High operational risk
- Airports: VABM (Prayagraj), VARK (Rourkela), VAUD (Udaipur), VEJS (Jaisalmer), VAKE (Keshod), VABJ (Bhuj), VEKU (Kullu), VILD (Malda), VEKO (Silchar)

## Next Steps

1. Add fleet overview with aircraft locations
2. Add aircraft detail pages with health status
3. Add maintenance log viewer
4. Add real-time updates via WebSocket
5. Add AI copilot chat interface
6. Add dispatch recommendation viewer

## Technologies

- **React 18**: UI framework
- **TypeScript**: Type safety
- **Vite**: Build tool
- **React-Leaflet**: Interactive maps
- **TanStack Query**: Data fetching and caching
- **Recharts**: Charts and visualizations
- **Axios**: HTTP client
