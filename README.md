# UDAN MRO Control Tower

> AI-Powered Predictive Maintenance System for Aircraft Fleet Management

[![AWS](https://img.shields.io/badge/AWS-Lambda%20%7C%20DynamoDB%20%7C%20S3%20%7C%20Bedrock-orange)](https://aws.amazon.com/)
[![React](https://img.shields.io/badge/React-18.x-blue)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-blue)](https://www.typescriptlang.org/)
[![Python](https://img.shields.io/badge/Python-3.11-green)](https://www.python.org/)

Built for **AI for Bharat Hackathon 2026** 🇮🇳

---

## 🎯 Overview

The UDAN MRO Control Tower is a comprehensive AI-powered predictive maintenance platform that transforms aircraft maintenance from reactive to proactive. By combining real-time flight data, machine learning predictions, component-level diagnostics, and an AI copilot, we help airlines reduce downtime, improve safety, and optimize maintenance operations.

### Key Features

- ✅ **Real-time Flight Data Ingestion** - Monitors 421 aircraft with live data from OpenSky Network
- ✅ **ML-Based Degradation Prediction** - XGBoost model trained on NASA CMAPSS dataset
- ✅ **Component-Level Diagnosis** - Identifies specific engine components needing attention with ATA codes
- ✅ **AI Copilot** - Natural language interface powered by Amazon Bedrock Agent (Nova Premier)
- ✅ **Interactive Dashboard** - React-based UI with India map visualization
- ✅ **Automated Maintenance Logs** - Generates regulation-compliant HTML/PDF documents

### System Metrics

- 📊 **421 aircraft** with health data
- 📊 **26 aircraft** with real-time monitoring
- 📊 **21 airports** across India (Tier 1/2/3 classification)
- 📊 **5 AI tools** for maintenance intelligence
- 📊 **~$50/month** AWS operational costs

---

## 🏗️ Architecture

```
OpenSky Network API → Data Ingestion (Every 5 min) → S3 + DynamoDB
                                                            ↓
                                        ┌───────────────────┴───────────────────┐
                                        ↓                                       ↓
                            ML Degradation Prediction              Component Diagnosis
                            (XGBoost + CMAPSS)                    (11 Sensors + ATA Codes)
                                        ↓                                       ↓
                                        └───────────────────┬───────────────────┘
                                                            ↓
                                            Bedrock Agent (5 Action Groups)
                                                            ↓
                                            Interactive Dashboard (React)
```

### Technology Stack

**Backend (AWS)**:
- Lambda (8 functions) - Serverless compute
- DynamoDB (7 tables) - NoSQL database
- S3 (6 buckets) - Object storage
- Bedrock Agent - AI/ML inference
- API Gateway - RESTful APIs
- EventBridge - Scheduled triggers

**Frontend**:
- React 18 + TypeScript
- Leaflet.js - Interactive maps
- Vite - Build tool
- Axios - HTTP client

**Data Science**:
- XGBoost - ML model
- NASA CMAPSS - Training dataset
- Python 3.11 - Data processing

---

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and npm
- Python 3.11+
- AWS Account with credentials configured
- AWS CLI installed

### 1. Clone the Repository

```bash
git clone https://github.com/TheBuffer/udan-mro-control-tower.git
cd udan-mro-control-tower
```

### 2. Backend Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Deploy AWS infrastructure (optional - already deployed)
python scripts/clean_deployment.py
```

### 3. Dashboard Setup

```bash
cd dashboard
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

### 4. Environment Configuration

Create `dashboard/.env`:

```env
VITE_API_BASE_URL=https://your-api-gateway-url.execute-api.us-east-1.amazonaws.com/prod
VITE_USE_MOCK_DATA=false
VITE_AWS_REGION=us-east-1
```

---

## 📊 Dashboard Features

### Interactive Map
- 21 airports across India color-coded by MRO tier
- Aircraft markers showing fleet distribution
- Click airports/aircraft for detailed information

### Fleet Overview
- Real-time aircraft health monitoring
- Filter by risk level (Low/Medium/High)
- Sortable aircraft table with key metrics

### AI Copilot Chat
- Natural language queries
- 5 specialized tools:
  1. Aircraft Status
  2. Dispatch Advisor
  3. Component Diagnosis
  4. Degradation Prediction
  5. Maintenance Log Creator

### Maintenance Logs
- Automated generation with ATA codes
- Professional HTML format
- PDF export capability
- S3 storage with HTTPS access

---

## 🔧 Core Components

### 1. Data Ingestion Pipeline

**File**: `src/lambdas/flight_data_ingestion.py`

- Fetches grounded aircraft from OpenSky Network API
- Runs every 5 minutes via EventBridge
- Maps aircraft to engine types (CFM56-5B, CFM56-7B)
- Stores sensor data in S3 and DynamoDB

### 2. Degradation Prediction

**File**: `src/lambdas/degradation_prediction.py`

- XGBoost ML model trained on NASA CMAPSS dataset
- Predicts degradation score (0-100%) and RUL (Remaining Useful Life)
- Analyzes 11 engine sensors
- Updates predictions in real-time

### 3. Component Diagnosis Engine

**File**: `src/lambdas/component_diagnosis_engine.py`

- Analyzes 11 critical engine sensors
- Maps deviations to specific components
- Assigns industry-standard ATA codes
- Classifies status: Healthy/Elevated/Maintenance Required/Critical

### 4. Bedrock Agent (AI Copilot)

**Files**: `copilot_*.py`

5 specialized Lambda functions:
- `copilot_aircraft_status_standalone.py` - Complete health snapshot
- `copilot_dispatch_advisor_standalone.py` - Dispatch recommendations
- `copilot_component_diagnosis_standalone.py` - Component analysis
- `copilot_degradation_prediction_standalone.py` - ML predictions
- `copilot_maintenance_log_creator_standalone.py` - Log generation

### 5. Dashboard APIs

**Files**: `dashboard_*.py`

- `dashboard_fleet_api.py` - Aircraft data endpoint
- `dashboard_fleet_overview_api.py` - Fleet statistics
- `dashboard_bedrock_proxy.py` - AI chat proxy
- `dashboard_maintenance_log_api.py` - Log generation

---

## 📖 Documentation

### Getting Started
- [System Overview & Dashboard Guide](SYSTEM_OVERVIEW_AND_DASHBOARD_GUIDE.md) - **Start here!**
- [Quick Start Dashboard](QUICK_START_DASHBOARD.md)
- [Project Presentation](PROJECT_PRESENTATION.md)

### Architecture & Design
- [Clean Architecture](CLEAN_ARCHITECTURE.md)
- [AWS Resource Audit](AWS_RESOURCE_AUDIT.md)
- [Data Availability Notes](DATA_AVAILABILITY_NOTES.md)

### AI & ML
- [Bedrock Agent Configuration](BEDROCK_AGENT_CONFIGURATION_GUIDE.md)
- [5 Action Groups](BEDROCK_AGENT_5_ACTION_GROUPS.md)
- [Component Diagnosis Thresholds](COMPONENT_DIAGNOSIS_THRESHOLDS.md)

### Deployment
- [Clean Deployment Guide](CLEAN_DEPLOYMENT_GUIDE.md)
- [Dashboard Deployment](DASHBOARD_COMPLETE_SOLUTION.md)
- [Bedrock Proxy Deployment](BEDROCK_PROXY_DEPLOYMENT.md)

### Features
- [Maintenance Log System](MAINTENANCE_LOG_SYSTEM.md)
- [Airport Tier Reference](AIRPORT_TIER_REFERENCE.md)
- [Aircraft Engine Mapping](AIRCRAFT_ENGINE_MAPPING_IMPLEMENTATION.md)

---

## 🎨 Dashboard Screenshots

### Main Dashboard
![Dashboard Overview](docs/images/dashboard-overview.png)

### Interactive Map
![India Map](docs/images/india-map.png)

### AI Copilot Chat
![AI Chat](docs/images/ai-chat.png)

### Maintenance Log
![Maintenance Log](docs/images/maintenance-log.png)

---

## 🔍 Example Queries

### AI Copilot

**Aircraft Status**:
```
What is the status of VT-AAF?
```

**Dispatch Decision**:
```
Can I dispatch VT-HKC to Delhi?
```

**Component Analysis**:
```
Run component diagnosis for VT-AAF
```

**Maintenance Planning**:
```
Create a maintenance log for VT-AAF
Which aircraft need maintenance this week?
```

---

## 📁 Project Structure

```
udan-mro-control-tower/
├── dashboard/                      # React frontend
│   ├── src/
│   │   ├── components/            # React components
│   │   ├── services/              # API integration
│   │   ├── data/                  # Static data (airports)
│   │   └── types/                 # TypeScript types
│   ├── public/                    # Static assets
│   └── package.json
├── src/
│   ├── lambdas/                   # Lambda functions
│   │   ├── flight_data_ingestion.py
│   │   ├── degradation_prediction.py
│   │   └── component_diagnosis_engine.py
│   ├── ml/                        # ML models
│   └── infrastructure/            # CDK stacks
├── scripts/                       # Deployment scripts
│   ├── clean_deployment.py
│   ├── deploy_*.ps1
│   └── test_*.ps1
├── schemas/                       # OpenAPI schemas
│   ├── aircraft_status_schema.json
│   ├── dispatch_advisor_schema.json
│   └── maintenance_log_creator_schema.json
├── data/                          # Reference data
│   └── jasc_codes_reference.json
├── copilot_*.py                   # Bedrock Agent tools
├── dashboard_*.py                 # Dashboard APIs
└── docs/                          # Documentation
```

---

## 🧪 Testing

### Backend Tests

```bash
# Test flight data ingestion
./scripts/test_flight_ingestion.ps1

# Test component diagnosis
./scripts/test_component_diagnosis_local.py

# Test all Bedrock lambdas
./scripts/test_all_bedrock_lambdas.ps1
```

### Frontend Tests

```bash
cd dashboard
npm run test
npm run build  # Verify build works
```

### API Tests

```bash
# Test aircraft endpoint
Invoke-RestMethod -Uri "https://your-api-url/prod/aircraft"

# Test maintenance log API
./test-maintenance-log-api.ps1
```

---

## 🚢 Deployment

### Backend Deployment

```bash
# Clean deployment (resets all data)
python scripts/clean_deployment.py

# Deploy individual components
./scripts/deploy_flight_ingestion.ps1
./scripts/deploy_degradation_prediction.ps1
./scripts/deploy_component_diagnosis.ps1
./scripts/deploy_all_bedrock_lambdas.ps1
```

### Dashboard Deployment

```bash
cd dashboard
npm run build
./scripts/deploy_dashboard_to_s3.ps1
./scripts/setup_cloudfront.ps1
```

---

## 💰 Cost Breakdown

### Monthly AWS Costs (Estimated)

| Service | Cost |
|---------|------|
| DynamoDB (7 tables) | $1.75 |
| S3 Storage | $5.00 |
| Lambda (8 functions) | $10.00 |
| API Gateway | $3.00 |
| Bedrock Agent | $20.00 |
| EventBridge | $1.00 |
| **Total** | **~$40-50/month** |

### Cost Optimization
- On-demand DynamoDB pricing (no idle costs)
- Serverless Lambda (pay per invocation)
- S3 lifecycle policies for archival
- Consolidated to single region

---

## 🎯 Use Cases

### 1. Daily Fleet Health Check
- Monitor high-risk aircraft
- Generate maintenance logs
- Schedule maintenance at appropriate tier airports

### 2. Dispatch Decision Support
- AI-powered recommendations
- Risk-based analysis
- Airport capability matching

### 3. Component Failure Investigation
- Sensor deviation analysis
- ATA code mapping
- Targeted maintenance planning

### 4. Maintenance Planning
- Weekly maintenance schedules
- Spare parts optimization
- Cost forecasting

---

## 🔮 Future Enhancements

### Short-term (1-3 months)
- [ ] Automated PDF generation for maintenance logs
- [ ] Email notifications for critical alerts
- [ ] Charts and trend analysis
- [ ] Maintenance scheduling calendar
- [ ] Mobile app for field technicians

### Medium-term (3-6 months)
- [ ] Integration with airline maintenance systems (AMOS, TRAX)
- [ ] Cost analysis and ROI tracking
- [ ] Predictive spare parts ordering
- [ ] Advanced analytics and reporting

### Long-term (6-12 months)
- [ ] Multi-airline support with tenant isolation
- [ ] Integration with OEM maintenance manuals
- [ ] Blockchain-based maintenance records
- [ ] AR/VR maintenance guidance

---

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Team

Built for **AI for Bharat Hackathon 2026**

### Technologies Used
- AWS Services: Lambda, DynamoDB, S3, Bedrock, API Gateway, EventBridge
- AI/ML: Amazon Bedrock (Nova Premier), XGBoost, NASA CMAPSS dataset
- Frontend: React, TypeScript, Leaflet.js
- Backend: Python 3.11, Boto3
- Data: OpenSky Network API

### Special Thanks
- NASA for CMAPSS turbofan engine degradation dataset
- OpenSky Network for real-time flight tracking API
- AWS for cloud infrastructure and AI services
- AI for Bharat for organizing the hackathon

---

## 📞 Contact & Support

### Quick Links
- [System Overview](SYSTEM_OVERVIEW_AND_DASHBOARD_GUIDE.md)
- [API Documentation](docs/API.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)

### Issues
If you encounter any issues, please [open an issue](https://github.com/TheBuffer/udan-mro-control-tower/issues) on GitHub.

---

## 🏆 Key Differentiators

- ✨ First to combine OpenSky data with CMAPSS predictions
- ✨ Component-level diagnosis with automated ATA code mapping
- ✨ AI-powered maintenance log generation
- ✨ Interactive dashboard with real-time updates
- ✨ End-to-end automation from data ingestion to maintenance logs
- ✨ Cost-effective serverless architecture (~$50/month)

---

**Built with ❤️ for AI for Bharat Hackathon 2026**

*Transforming aircraft maintenance from reactive to predictive*
