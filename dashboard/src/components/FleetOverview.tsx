import { useState, useMemo } from 'react';
import type { Aircraft } from '../types';
import AircraftDetailModal from './AircraftDetailModal';
import './FleetOverview.css';

interface FleetOverviewProps {
  aircraft: Aircraft[];
  onAircraftSelect?: (aircraft: Aircraft) => void;
}

type RiskFilter = 'all' | 'low' | 'medium' | 'high';

const getRiskLevel = (riskScore: number): 'low' | 'medium' | 'high' => {
  if (riskScore < 50) return 'low';
  if (riskScore < 70) return 'medium';
  return 'high';
};

const getRiskColor = (riskScore: number): string => {
  if (riskScore < 50) return '#22c55e';
  if (riskScore < 70) return '#eab308';
  return '#ef4444';
};

export default function FleetOverview({ aircraft, onAircraftSelect }: FleetOverviewProps) {
  const [riskFilter, setRiskFilter] = useState<RiskFilter>('all');
  const [locationFilter, setLocationFilter] = useState<string>('all');
  const [selectedAircraft, setSelectedAircraft] = useState<Aircraft | null>(null);

  const stats = useMemo(() => {
    const total = aircraft.length;
    const highRisk = aircraft.filter(a => a.risk_score >= 70).length;
    const maintenanceDue = aircraft.filter(a => a.degradation_score >= 0.7).length;
    
    return { total, highRisk, maintenanceDue };
  }, [aircraft]);

  const locations = useMemo(() => {
    const uniqueLocations = new Set(aircraft.map(a => a.current_airport));
    return Array.from(uniqueLocations).sort();
  }, [aircraft]);

  const filteredAircraft = useMemo(() => {
    return aircraft.filter(a => {
      const riskLevel = getRiskLevel(a.risk_score);
      const matchesRisk = riskFilter === 'all' || riskLevel === riskFilter;
      const matchesLocation = locationFilter === 'all' || a.current_airport === locationFilter;
      return matchesRisk && matchesLocation;
    });
  }, [aircraft, riskFilter, locationFilter]);

  return (
    <div className="fleet-overview">
      <div className="fleet-header">
        <h2>Fleet Overview</h2>
        <div className="fleet-stats">
          <div className="fleet-stat">
            <div className="stat-value">{stats.total}</div>
            <div className="stat-label">Total Aircraft</div>
          </div>
          <div className="fleet-stat high-risk">
            <div className="stat-value">{stats.highRisk}</div>
            <div className="stat-label">High Risk</div>
          </div>
          <div className="fleet-stat maintenance">
            <div className="stat-value">{stats.maintenanceDue}</div>
            <div className="stat-label">Maintenance Due</div>
          </div>
        </div>
      </div>

      <div className="fleet-filters">
        <div className="filter-group">
          <label>Risk Level:</label>
          <div className="filter-buttons">
            <button
              className={`filter-btn ${riskFilter === 'all' ? 'active' : ''}`}
              onClick={() => setRiskFilter('all')}
            >
              All
            </button>
            <button
              className={`filter-btn ${riskFilter === 'low' ? 'active' : ''}`}
              onClick={() => setRiskFilter('low')}
            >
              Low
            </button>
            <button
              className={`filter-btn ${riskFilter === 'medium' ? 'active' : ''}`}
              onClick={() => setRiskFilter('medium')}
            >
              Medium
            </button>
            <button
              className={`filter-btn ${riskFilter === 'high' ? 'active' : ''}`}
              onClick={() => setRiskFilter('high')}
            >
              High
            </button>
          </div>
        </div>

        <div className="filter-group">
          <label>Location:</label>
          <select
            className="location-select"
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
          >
            <option value="all">All Locations</option>
            {locations.map(loc => (
              <option key={loc} value={loc}>{loc}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="aircraft-list">
        {filteredAircraft.length === 0 ? (
          <div className="no-aircraft">No aircraft match the selected filters</div>
        ) : (
          filteredAircraft.map(a => (
            <div
              key={a.registration}
              className="aircraft-card"
              onClick={() => {
                setSelectedAircraft(a);
                onAircraftSelect?.(a);
              }}
            >
              <div className="aircraft-header">
                <div className="aircraft-registration">{a.registration}</div>
                <div
                  className="risk-badge"
                  style={{ backgroundColor: getRiskColor(a.risk_score) }}
                >
                  Risk: {a.risk_score.toFixed(1)}
                </div>
              </div>
              <div className="aircraft-details">
                <div className="detail-row">
                  <span className="detail-label">Location:</span>
                  <span className="detail-value">{a.current_airport}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Total Cycles:</span>
                  <span className="detail-value">{a.total_cycles.toLocaleString()}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">RUL Cycles:</span>
                  <span className="detail-value">{a.rul_cycles.toLocaleString()}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Degradation:</span>
                  <span className="detail-value">{a.degradation_score.toFixed(2)}</span>
                </div>
                {a.ata_codes && a.ata_codes.length > 0 && (
                  <div className="detail-row" style={{ marginTop: '8px' }}>
                    <span className="detail-label">ATA Codes:</span>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginTop: '4px' }}>
                      {a.ata_codes.map(code => (
                        <span
                          key={code}
                          style={{
                            backgroundColor: '#ef4444',
                            color: 'white',
                            padding: '2px 8px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: 'bold',
                          }}
                        >
                          {code}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
      </div>

      {selectedAircraft && (
        <AircraftDetailModal
          aircraft={selectedAircraft}
          onClose={() => setSelectedAircraft(null)}
        />
      )}
    </div>
  );
}
