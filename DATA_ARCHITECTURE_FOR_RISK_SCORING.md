# Data Architecture for Aircraft Risk Scoring

## Overview

To generate maintenance risk scores and dispatch recommendations, we need to combine multiple data sources for each aircraft. This document outlines the complete data architecture.

---

## Data Sources

### 1. Flight Operations Data (OpenSky Network - Real-time)

**Source**: OpenSky Network API (Task 2.1 - COMPLETED)
**Update Frequency**: Every 15 minutes
**Storage**: DynamoDB `FlightOperations` table

```python
{
    "aircraft_registration": "VT-LBO",  # Derived from ICAO24
    "icao24": "800a3c",                 # Unique aircraft identifier
    "flight_number": "AI123",
    "origin_airport": "VIDP",           # Current location if grounded
    "status": "ARRIVED",                # ARRIVED = grounded
    "timestamp": "2026-03-04T10:30:00Z",
    "latitude": 28.5562,
    "longitude": 77.1025,
    "data_source": "opensky_network"
}
```

**Use for Risk Scoring**:
- Current location (which airport tier)
- Recent flight activity
- Grounded vs airborne status

---

### 2. Aircraft Master Data (DynamoDB - Static/Slowly Changing)

**Source**: Manual entry or airline database integration
**Update Frequency**: On aircraft registration or major changes
**Storage**: DynamoDB `Aircraft` table (already defined in `src/models/aircraft.py`)

```python
{
    "aircraft_registration": "VT-LBO",
    "icao24": "800a3c",                    # ADD THIS FIELD
    "aircraft_type": "ATR-72",
    "manufacturer": "ATR",
    "year_of_manufacture": 2018,
    "total_flight_hours": 12500.5,
    "total_cycles": 8200,
    "operator": "Alliance Air",
    "base_airport": "VIDP",
    "last_major_maintenance": "2024-01-15T10:30:00Z",
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2026-03-04T10:30:00Z"
}
```

**Use for Risk Scoring**:
- Aircraft age (year_of_manufacture)
- Utilization (total_flight_hours, total_cycles)
- Time since last major maintenance
- Aircraft type (different risk profiles)

---

### 3. Aircraft Health Data (NASA C-MAPSS - Task 2.4 TODO)

**Source**: NASA C-MAPSS Turbofan Engine Degradation Dataset
**Dataset**: https://data.nasa.gov/Aerospace/CMAPSS-Jet-Engine-Simulated-Data/ff5v-kuh6
**Update Frequency**: Daily or after each flight
**Storage**: 
- S3 `udan-mro-raw/aircraft-health/` (raw sensor data)
- DynamoDB `AircraftHealth` table (aggregated metrics)

```python
{
    "aircraft_registration": "VT-LBO",
    "timestamp": "2026-03-04T10:30:00Z",
    "engine_1": {
        "sensor_readings": {
            "T2": 642.35,      # Total temperature at fan inlet (°R)
            "T24": 1589.70,    # Total temperature at LPC outlet (°R)
            "T30": 1400.60,    # Total temperature at HPC outlet (°R)
            "T50": 1321.71,    # Total temperature at LPT outlet (°R)
            "P2": 518.67,      # Pressure at fan inlet (psia)
            "P15": 21.61,      # Total pressure in bypass-duct (psia)
            "P30": 553.90,     # Total pressure at HPC outlet (psia)
            "Nf": 2388.06,     # Physical fan speed (rpm)
            "Nc": 9046.19,     # Physical core speed (rpm)
            "epr": 1.30,       # Engine pressure ratio
            "Ps30": 47.47,     # Static pressure at HPC outlet (psia)
            "phi": 522.05,     # Ratio of fuel flow to Ps30 (pps/psi)
            "NRf": 2388.02,    # Corrected fan speed (rpm)
            "NRc": 8138.62,    # Corrected core speed (rpm)
            "BPR": 8.4195,     # Bypass Ratio
            "farB": 0.03,      # Burner fuel-air ratio
            "htBleed": 392,    # Bleed Enthalpy
            "Nf_dmd": 2388,    # Demanded fan speed (rpm)
            "PCNfR_dmd": 2388, # Demanded corrected fan speed (rpm)
            "W31": 39.06,      # HPT coolant bleed (lbm/s)
            "W32": 23.3216     # LPT coolant bleed (lbm/s)
        },
        "health_indicators": {
            "remaining_useful_life_cycles": 150,  # Predicted RUL
            "degradation_score": 0.35,            # 0-1 scale
            "anomaly_detected": false,
            "confidence": 0.87
        }
    },
    "engine_2": { /* similar structure */ },
    "data_source": "nasa_cmapss",
    "is_synthetic": true
}
```

**Use for Risk Scoring**:
- Engine health degradation
- Remaining Useful Life (RUL)
- Anomaly detection
- Sensor trend analysis

---

### 4. Maintenance History (Synthetic ATA Logs - Task 2.6 TODO)

**Source**: Synthetically generated based on ATA standards
**Update Frequency**: After each maintenance event
**Storage**: DynamoDB `MaintenanceLogs` table

```python
{
    "log_id": "ML-2026-03-04-001",
    "aircraft_registration": "VT-LBO",
    "timestamp": "2026-03-04T10:30:00Z",
    "ata_chapter": "72",                    # Engine (ATA Chapter 72)
    "ata_section": "72-21",                 # Engine - Air Inlet
    "event_type": "INSPECTION",             # INSPECTION, REPLACEMENT, REPAIR, DEFECT
    "description": "Routine engine inspection - fan blade wear detected",
    "action_taken": "Replaced 3 fan blades, balanced engine",
    "components_replaced": [
        {
            "part_number": "ATR-72-FAN-BLADE-001",
            "serial_number": "SN123456",
            "quantity": 3
        }
    ],
    "labor_hours": 8.5,
    "downtime_hours": 12.0,
    "severity": "MEDIUM",                   # LOW, MEDIUM, HIGH, CRITICAL
    "technician_id": "TECH-001",
    "airport": "VIDP",
    "is_synthetic": true,
    "data_source": "synthetic_ata"
}
```

**Use for Risk Scoring**:
- Time since last maintenance by ATA chapter
- Frequency of defects
- Component replacement patterns
- Maintenance severity trends

---

### 5. Operational History (Derived from Flight Operations)

**Source**: Aggregated from FlightOperations table
**Update Frequency**: Daily batch job
**Storage**: DynamoDB `AircraftOperationalHistory` table (NEW)

```python
{
    "aircraft_registration": "VT-LBO",
    "period": "2026-03",                    # Monthly aggregation
    "metrics": {
        "total_flights": 120,
        "total_flight_hours": 180.5,
        "total_cycles": 120,
        "airports_visited": {
            "tier_1": ["VIDP", "VABB", "VOBL"],      # Major hubs with full MRO
            "tier_2": ["VAPO", "VABP"],              # Regional with limited MRO
            "tier_3": ["VABM", "VARK", "VAUD"]       # UDAN airports, minimal MRO
        },
        "tier_1_exposure_pct": 60.0,        # % of flights to Tier 1 airports
        "tier_2_exposure_pct": 25.0,
        "tier_3_exposure_pct": 15.0,
        "harsh_environment_exposure": {
            "high_temperature_hours": 45.2,  # Hours in >40°C
            "dusty_conditions_hours": 30.5,  # Hours in dusty regions
            "high_humidity_hours": 20.0      # Hours in coastal/humid areas
        },
        "utilization_intensity": "HIGH",     # LOW, MEDIUM, HIGH
        "average_turnaround_time_minutes": 45
    },
    "updated_at": "2026-03-31T23:59:59Z"
}
```

**Use for Risk Scoring**:
- Tier 3 airport exposure (higher risk due to limited MRO)
- Harsh environment exposure
- Utilization intensity
- Maintenance accessibility patterns

---

## Airport Tier Classification

### Tier 1: Major Hubs (Full MRO Capabilities)
- **VIDP** (Delhi) - Full MRO, 24/7 support
- **VABB** (Mumbai) - Full MRO, 24/7 support
- **VOBL** (Bangalore) - Full MRO, 24/7 support
- **VOMM** (Chennai) - Full MRO, 24/7 support
- **VECC** (Kolkata) - Full MRO, 24/7 support

**Characteristics**:
- Comprehensive maintenance facilities
- Full spares inventory
- Certified technicians available 24/7
- Can handle complex repairs

### Tier 2: Regional Airports (Limited MRO)
- **VAPO** (Pune)
- **VABP** (Patna)
- **VAGO** (Goa)
- **VABV** (Vadodara)

**Characteristics**:
- Basic maintenance capabilities
- Limited spares inventory
- Daytime technician availability
- Can handle routine maintenance only

### Tier 3: UDAN Airports (Minimal/No MRO)
- **VABM** (Prayagraj)
- **VARK** (Rourkela)
- **VAUD** (Udaipur)
- **VEJS** (Jaisalmer)
- **VARK** (Rourkela)

**Characteristics**:
- No dedicated MRO facilities
- No spares inventory
- Limited or no certified technicians
- AOG events require ferry to Tier 1/2

---

## Risk Scoring Formula (Conceptual)

```python
def calculate_maintenance_risk(aircraft_data):
    """
    Calculate maintenance risk score (0-100)
    
    Components:
    1. Predictive Risk (40%): Based on health data and RUL
    2. Operational Risk (30%): Based on utilization and environment
    3. Historical Risk (20%): Based on maintenance history
    4. Contextual Risk (10%): Based on current location tier
    """
    
    # 1. Predictive Risk (from health data)
    predictive_risk = (
        engine_degradation_score * 0.5 +
        (1 - remaining_useful_life_ratio) * 0.3 +
        anomaly_score * 0.2
    ) * 40
    
    # 2. Operational Risk (from operational history)
    operational_risk = (
        utilization_intensity_score * 0.4 +
        tier_3_exposure_pct * 0.3 +
        harsh_environment_score * 0.3
    ) * 30
    
    # 3. Historical Risk (from maintenance logs)
    historical_risk = (
        time_since_last_maintenance_score * 0.5 +
        defect_frequency_score * 0.3 +
        component_replacement_frequency * 0.2
    ) * 20
    
    # 4. Contextual Risk (from current location)
    contextual_risk = (
        current_airport_tier_risk * 0.6 +  # Tier 3 = high risk
        distance_to_nearest_mro * 0.4
    ) * 10
    
    total_risk = (
        predictive_risk +
        operational_risk +
        historical_risk +
        contextual_risk
    )
    
    return min(100, max(0, total_risk))
```

---

## Implementation Roadmap

### Phase 1: Data Collection (Current)
- ✅ Flight operations data (OpenSky)
- ✅ Airport database with tier classification
- ⏳ Aircraft master data (manual entry for demo)

### Phase 2: Health & Maintenance Data (Task 2.4, 2.6)
- ⏳ Load NASA C-MAPSS dataset
- ⏳ Generate synthetic maintenance logs
- ⏳ Create operational history aggregation

### Phase 3: Risk Scoring Engine (Task 4.1)
- ⏳ Implement risk calculation logic
- ⏳ Create explainable risk factors
- ⏳ Generate alerts for high-risk aircraft

### Phase 4: Dispatch Recommendations (Task 9.1)
- ⏳ Evaluate grounded aircraft risk
- ⏳ Recommend Tier 1/2/3 destinations
- ⏳ Consider MRO capabilities and spares

---

## Data Flow for Dispatch Decision

```
Grounded Aircraft (VT-LBO at VABM - Tier 3)
           ↓
    Gather Data:
    ├─ Flight Operations: Current location, recent flights
    ├─ Aircraft Master: Age, utilization, last maintenance
    ├─ Health Data: Engine degradation, RUL
    ├─ Maintenance History: Recent defects, component replacements
    └─ Operational History: Tier 3 exposure, harsh environment
           ↓
    Calculate Risk Score: 75/100 (HIGH)
           ↓
    Risk Factors:
    ├─ Engine 1 RUL: 150 cycles (30% weight)
    ├─ Time since last maintenance: 45 days (25% weight)
    ├─ Current location: Tier 3 airport (20% weight)
    └─ High utilization: 180 hours/month (25% weight)
           ↓
    Dispatch Recommendation:
    ├─ Option 1: NO-DISPATCH → Ferry to VIDP (Tier 1, 200km, 45min)
    │            Reason: High risk + Tier 3 location + Limited MRO
    │
    ├─ Option 2: CAUTION DISPATCH → VAPO (Tier 2, 150km, 35min)
    │            Reason: Medium risk acceptable for Tier 2 destination
    │            Alternate: VABB (Tier 1, 250km, 55min)
    │
    └─ Option 3: DISPATCH → VABP (Tier 2, 180km, 40min)
                 Reason: Acceptable risk for short flight to Tier 2
                 Advisory: Schedule maintenance at destination
```

---

## Recommended Next Steps

1. **Add ICAO24 field to Aircraft model** for linking with OpenSky data
2. **Create AircraftOperationalHistory table** for tier exposure tracking
3. **Implement Task 2.4** (Aircraft health data loader)
4. **Implement Task 2.6** (Maintenance log processor)
5. **Create airport tier classification** in AirportMetadata table
6. **Implement risk scoring engine** (Task 4.1)
7. **Build dispatch advisor** (Task 9.1) using all data sources

Would you like me to start implementing any of these components?
