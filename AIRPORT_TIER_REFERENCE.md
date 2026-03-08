# Airport Tier Classification - Quick Reference

## Tier Definitions

### 🟢 Tier 1: Major Hubs
**Full MRO Capabilities**

**Characteristics**:
- ✅ Heavy maintenance facilities
- ✅ Engine overhaul capabilities
- ✅ Component repair shops
- ✅ 24/7 technical support
- ✅ Full spares inventory
- ✅ Multiple certified technicians
- ✅ Can handle AOG events

**Airports** (5):
- VIDP (Delhi)
- VABB (Mumbai)
- VOBL (Bangalore)
- VOMM (Chennai)
- VECC (Kolkata)

**Risk Implication**: LOW - Full support available

---

### 🟡 Tier 2: Regional Airports
**Limited MRO Capabilities**

**Characteristics**:
- ✅ Line maintenance only
- ✅ Routine inspections
- ✅ Minor repairs
- ⚠️ Limited spares inventory
- ⚠️ Daytime support only
- ❌ No heavy maintenance
- ❌ No engine overhaul

**Airports** (6):
- VAPO (Pune)
- VABP (Patna)
- VAGO (Goa)
- VABV (Vadodara)
- VOCI (Coimbatore)
- VOBZ (Visakhapatnam)

**Risk Implication**: MEDIUM - Basic support available

---

### 🔴 Tier 3: UDAN Airports
**Minimal/No MRO**

**Characteristics**:
- ❌ No MRO facilities
- ❌ No spares inventory
- ❌ No certified technicians
- ❌ Cannot handle AOG events
- ⚠️ Must ferry to Tier 1/2 for repairs
- ⚠️ High operational risk

**Airports** (10):
- VABM (Prayagraj)
- VARK (Rourkela)
- VAUD (Udaipur)
- VEJS (Jaisalmer)
- VAKE (Keshod)
- VABJ (Bhuj)
- VEKU (Kullu)
- VILD (Malda)
- VEKO (Silchar)

**Risk Implication**: HIGH - No support available

---

## Dispatch Decision Matrix

| Aircraft Risk | Current Tier | Recommendation |
|--------------|--------------|----------------|
| LOW (0-33) | Tier 1 | ✅ DISPATCH to any tier |
| LOW (0-33) | Tier 2 | ✅ DISPATCH to any tier |
| LOW (0-33) | Tier 3 | ✅ DISPATCH to Tier 2/3 |
| MEDIUM (34-66) | Tier 1 | ✅ DISPATCH to Tier 1/2 |
| MEDIUM (34-66) | Tier 2 | ⚠️ CAUTION DISPATCH to Tier 1/2 |
| MEDIUM (34-66) | Tier 3 | ❌ NO-DISPATCH → Ferry to Tier 1 |
| HIGH (67-100) | Tier 1 | ⚠️ CAUTION DISPATCH to Tier 1 only |
| HIGH (67-100) | Tier 2 | ❌ NO-DISPATCH → Ferry to Tier 1 |
| HIGH (67-100) | Tier 3 | ❌ NO-DISPATCH → Ferry to Tier 1 |

---

## Risk Scoring Impact

### Contextual Risk Component (10% of total risk)

```python
# Current location tier affects risk score
if current_airport_tier == 3:
    contextual_risk = 10.0  # Maximum contextual risk
elif current_airport_tier == 2:
    contextual_risk = 5.0   # Medium contextual risk
else:  # Tier 1
    contextual_risk = 0.0   # No contextual risk
```

### Operational Risk Component (30% of total risk)

```python
# Tier 3 exposure increases operational risk
tier_3_exposure_pct = (flights_to_tier_3 / total_flights) * 100

if tier_3_exposure_pct > 30:
    operational_risk += 9.0  # 30% of 30% = 9 points
elif tier_3_exposure_pct > 15:
    operational_risk += 4.5  # 15% of 30% = 4.5 points
```

---

## Geographic Distribution

### North India
- **Tier 1**: VIDP (Delhi)
- **Tier 2**: VABP (Patna)
- **Tier 3**: VABM (Prayagraj), VAUD (Udaipur), VEJS (Jaisalmer), VEKU (Kullu), VILD (Malda)

### West India
- **Tier 1**: VABB (Mumbai)
- **Tier 2**: VAPO (Pune), VAGO (Goa), VABV (Vadodara)
- **Tier 3**: VAKE (Keshod), VABJ (Bhuj)

### South India
- **Tier 1**: VOBL (Bangalore), VOMM (Chennai)
- **Tier 2**: VOCI (Coimbatore), VOBZ (Visakhapatnam)
- **Tier 3**: None

### East India
- **Tier 1**: VECC (Kolkata)
- **Tier 2**: None
- **Tier 3**: VARK (Rourkela), VEKO (Silchar)

---

## Distance to Nearest Tier 1 (Approximate)

### From Tier 3 Airports

| Airport | Nearest Tier 1 | Distance | Flight Time |
|---------|----------------|----------|-------------|
| VABM (Prayagraj) | VIDP (Delhi) | 600 km | 1h 15m |
| VARK (Rourkela) | VECC (Kolkata) | 350 km | 50m |
| VAUD (Udaipur) | VIDP (Delhi) | 650 km | 1h 20m |
| VEJS (Jaisalmer) | VIDP (Delhi) | 750 km | 1h 30m |
| VAKE (Keshod) | VABB (Mumbai) | 450 km | 1h |
| VABJ (Bhuj) | VABB (Mumbai) | 550 km | 1h 10m |
| VEKU (Kullu) | VIDP (Delhi) | 450 km | 1h |
| VILD (Malda) | VECC (Kolkata) | 350 km | 50m |
| VEKO (Silchar) | VECC (Kolkata) | 550 km | 1h 10m |

---

## MRO Capability Comparison

| Capability | Tier 1 | Tier 2 | Tier 3 |
|------------|--------|--------|--------|
| Line Maintenance | ✅ | ✅ | ❌ |
| Routine Inspections | ✅ | ✅ | ❌ |
| Minor Repairs | ✅ | ✅ | ❌ |
| Component Replacement | ✅ | ⚠️ Limited | ❌ |
| Heavy Maintenance | ✅ | ❌ | ❌ |
| Engine Overhaul | ✅ | ❌ | ❌ |
| 24/7 Support | ✅ | ❌ | ❌ |
| Spares Inventory | Full | Limited | None |
| AOG Handling | ✅ | ⚠️ Limited | ❌ |

---

## Usage in Code

### Query Airports by Tier

```python
import boto3

dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
table = dynamodb.Table('AirportMetadata')

# Get all Tier 1 airports
response = table.query(
    IndexName='TierIndex',
    KeyConditionExpression='tier = :tier',
    ExpressionAttributeValues={':tier': 1}
)

tier_1_airports = response['Items']
```

### Find Nearest Tier 1 Airport

```python
from src.lambdas.flight_data_ingestion import find_nearest_airport

# Aircraft grounded at VABM (Tier 3)
current_lat = 25.4401
current_lon = 81.7339

# Filter for Tier 1 airports only
tier_1_airports = {
    code: data for code, data in airport_database.items()
    if data['tier'] == 1
}

nearest_tier_1 = find_nearest_airport(
    current_lat, current_lon, tier_1_airports, max_distance_km=1000
)
# Returns: VIDP (Delhi)
```

### Calculate Distance to MRO

```python
from math import radians, sin, cos, sqrt, atan2

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance in kilometers."""
    R = 6371  # Earth radius in km
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c

# Distance from VABM to VIDP
distance_km = haversine_distance(25.4401, 81.7339, 28.5562, 77.1000)
# Returns: ~600 km
```

---

## Key Takeaways

1. **Tier 1 airports** are the safest for high-risk aircraft
2. **Tier 3 airports** significantly increase operational risk
3. **Distance to Tier 1** is critical for dispatch decisions
4. **MRO capabilities** directly impact maintenance turnaround time
5. **Tier exposure** should be tracked for risk scoring

---

## References

- Airport coordinates: OurAirports.com (public domain)
- MRO facilities: Industry knowledge and public information
- UDAN airports: Ministry of Civil Aviation, Government of India
