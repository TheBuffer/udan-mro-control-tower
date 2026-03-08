import { MapContainer, TileLayer, CircleMarker, Popup, Marker } from 'react-leaflet';
import { LatLngExpression, DivIcon } from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { AIRPORTS, getTierColor, getTierLabel } from '../data/airports';
import type { Airport, Aircraft } from '../types';

// India center coordinates
const INDIA_CENTER: LatLngExpression = [20.5937, 78.9629];
const INDIA_ZOOM = 5;

interface IndiaMapProps {
  selectedAirport?: string;
  onAirportClick?: (airport: Airport) => void;
  aircraft?: Aircraft[];
}

function MapLegend() {
  return (
    <div className="leaflet-bottom leaflet-right">
      <div className="leaflet-control leaflet-bar" style={{
        background: 'white',
        padding: '15px',
        borderRadius: '8px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
        fontSize: '14px',
        minWidth: '220px',
      }}>
        <div style={{ fontWeight: 'bold', marginBottom: '10px', color: '#1f2937' }}>Airport Tiers</div>
        {[1, 2, 3].map(tier => (
          <div key={tier} style={{ display: 'flex', alignItems: 'center', marginBottom: '8px' }}>
            <div style={{
              width: '16px',
              height: '16px',
              borderRadius: '50%',
              backgroundColor: getTierColor(tier),
              marginRight: '8px',
              border: '2px solid white',
              boxShadow: '0 0 4px rgba(0,0,0,0.3)',
              flexShrink: 0,
            }} />
            <span style={{ color: '#374151', fontSize: '13px' }}>{getTierLabel(tier)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function IndiaMap({ selectedAirport, onAirportClick, aircraft = [] }: IndiaMapProps) {
  const getAircraftAtAirport = (icaoCode: string) => {
    return aircraft.filter(a => a.current_airport === icaoCode);
  };

  const needsMaintenance = (a: Aircraft) => {
    return a.rul_cycles < 100 || a.risk_score >= 70;
  };

  const airportHasHighRiskAircraft = (icaoCode: string) => {
    const aircraftAtAirport = getAircraftAtAirport(icaoCode);
    return aircraftAtAirport.some(a => needsMaintenance(a));
  };

  // Create airplane icon for airports with aircraft
  const createAirplaneIcon = (hasHighRisk: boolean) => {
    return new DivIcon({
      html: `<div style="font-size: 24px; ${hasHighRisk ? 'filter: hue-rotate(120deg) saturate(2);' : ''}"}>✈️</div>`,
      className: '',
      iconSize: [28, 28],
      iconAnchor: [14, 14],
    });
  };

  return (
    <div style={{ height: '600px', width: '100%', position: 'relative' }}>
      <MapContainer
        center={INDIA_CENTER}
        zoom={INDIA_ZOOM}
        style={{ height: '100%', width: '100%', borderRadius: '8px' }}
        scrollWheelZoom={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        
        <MapLegend />
        
        {/* Airport markers as colored circles */}
        {AIRPORTS.map((airport) => {
          const aircraftAtAirport = getAircraftAtAirport(airport.icao_code);
          
          return (
            <CircleMarker
              key={airport.icao_code}
              center={[airport.latitude, airport.longitude]}
              radius={airport.tier === 1 ? 12 : airport.tier === 2 ? 10 : 8}
              fillColor={getTierColor(airport.tier)}
              color="white"
              weight={2}
              opacity={1}
              fillOpacity={selectedAirport === airport.icao_code ? 1 : 0.8}
              eventHandlers={{
                click: () => onAirportClick?.(airport),
              }}
            >
              <Popup>
                <div style={{ minWidth: '200px' }}>
                  <h3 style={{ margin: '0 0 10px 0', fontSize: '16px' }}>
                    {airport.name}
                  </h3>
                  <div style={{ fontSize: '13px', lineHeight: '1.6' }}>
                    <div><strong>ICAO:</strong> {airport.icao_code}</div>
                    <div><strong>IATA:</strong> {airport.iata_code}</div>
                    <div><strong>City:</strong> {airport.city}, {airport.state}</div>
                    <div><strong>Tier:</strong> {airport.tier}</div>
                    <div><strong>MRO Facility:</strong> {airport.has_mro_facility ? 'Yes' : 'No'}</div>
                    {airport.mro_capabilities.length > 0 && (
                      <div>
                        <strong>Capabilities:</strong>
                        <ul style={{ margin: '5px 0', paddingLeft: '20px' }}>
                          {airport.mro_capabilities.map(cap => (
                            <li key={cap}>{cap.replace(/_/g, ' ')}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {airport.is_udan_airport && (
                      <div style={{ 
                        marginTop: '8px', 
                        padding: '4px 8px', 
                        background: '#fef3c7', 
                        borderRadius: '4px',
                        fontSize: '12px'
                      }}>
                        UDAN Airport
                      </div>
                    )}
                    {aircraftAtAirport.length > 0 && (
                      <div style={{ marginTop: '10px', paddingTop: '10px', borderTop: '1px solid #e5e7eb' }}>
                        <strong>Aircraft at this location: {aircraftAtAirport.length}</strong>
                        <ul style={{ margin: '5px 0', paddingLeft: '20px', maxHeight: '150px', overflowY: 'auto' }}>
                          {aircraftAtAirport.map(a => (
                            <li key={a.registration} style={{ marginBottom: '4px' }}>
                              {a.registration} - Risk: {a.risk_score.toFixed(1)}
                              {needsMaintenance(a) && <span style={{ color: '#ef4444', marginLeft: '4px' }}>⚠️</span>}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
        
        {/* Single aircraft marker per airport (if aircraft present) */}
        {AIRPORTS.map((airport) => {
          const aircraftAtAirport = getAircraftAtAirport(airport.icao_code);
          if (aircraftAtAirport.length === 0) return null;
          
          const hasHighRisk = airportHasHighRiskAircraft(airport.icao_code);
          
          // Offset aircraft marker slightly from airport center
          const offset = 0.2;
          const lat = airport.latitude + offset;
          const lng = airport.longitude + offset;
          
          return (
            <Marker
              key={`aircraft-${airport.icao_code}`}
              position={[lat, lng]}
              icon={createAirplaneIcon(hasHighRisk)}
              eventHandlers={{
                click: () => onAirportClick?.(airport),
              }}
            >
              <Popup>
                <div style={{ minWidth: '180px' }}>
                  <h4 style={{ margin: '0 0 8px 0', fontSize: '14px' }}>
                    {airport.name}
                  </h4>
                  <div style={{ fontSize: '12px', lineHeight: '1.6' }}>
                    <div><strong>Aircraft at location:</strong> {aircraftAtAirport.length}</div>
                    {hasHighRisk && (
                      <div style={{ 
                        marginTop: '8px', 
                        padding: '4px 8px', 
                        background: '#fee2e2', 
                        borderRadius: '4px',
                        color: '#991b1b',
                        fontWeight: 'bold',
                        fontSize: '11px'
                      }}>
                        ⚠️ Has aircraft needing maintenance
                      </div>
                    )}
                    <div style={{ 
                      marginTop: '8px', 
                      padding: '4px 8px', 
                      background: '#dbeafe', 
                      borderRadius: '4px',
                      color: '#1e40af',
                      fontSize: '11px',
                      textAlign: 'center'
                    }}>
                      Click to view all aircraft
                    </div>
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}

      </MapContainer>
    </div>
  );
}
