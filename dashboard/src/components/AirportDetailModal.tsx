import { useState } from 'react';
import type { Airport, Aircraft } from '../types';
import { maintenanceLogService } from '../services/api';
import './AirportDetailModal.css';

interface AirportDetailModalProps {
  airport: Airport;
  aircraft: Aircraft[];
  onClose: () => void;
}

export default function AirportDetailModal({ airport, aircraft, onClose }: AirportDetailModalProps) {
  const [generatingLogs, setGeneratingLogs] = useState<Set<string>>(new Set());
  const [maintenanceUrls, setMaintenanceUrls] = useState<Map<string, string>>(new Map());

  const handleGenerateLog = async (aircraftReg: string) => {
    try {
      setGeneratingLogs(prev => new Set(prev).add(aircraftReg));

      const data = await maintenanceLogService.generateLog(aircraftReg);
      
      if (data.document_url) {
        setMaintenanceUrls(prev => new Map(prev).set(aircraftReg, data.document_url));
        window.open(data.document_url, '_blank');
      } else {
        alert('Maintenance log generated but URL not available');
      }
    } catch (error) {
      console.error('Error generating maintenance log:', error);
      alert(`Failed to generate maintenance log: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setGeneratingLogs(prev => {
        const newSet = new Set(prev);
        newSet.delete(aircraftReg);
        return newSet;
      });
    }
  };

  const needsMaintenance = (a: Aircraft) => {
    return a.rul_cycles < 100 || a.risk_score >= 70;
  };

  const getStatusColor = (a: Aircraft) => {
    if (a.risk_score >= 80) return '#dc2626';
    if (a.risk_score >= 70) return '#ea580c';
    if (a.risk_score >= 50) return '#f59e0b';
    return '#16a34a';
  };

  const getStatusLabel = (a: Aircraft) => {
    if (a.risk_score >= 80) return 'Critical';
    if (a.risk_score >= 70) return 'High Risk';
    if (a.risk_score >= 50) return 'Moderate';
    return 'Operational';
  };

  return (
    <div className="airport-modal-overlay" onClick={onClose}>
      <div className="airport-modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="airport-modal-header">
          <div>
            <h2>{airport.name}</h2>
            <div className="airport-modal-subtitle">
              {airport.city}, {airport.state} • {airport.icao_code} / {airport.iata_code}
            </div>
          </div>
          <button className="airport-modal-close" onClick={onClose}>×</button>
        </div>

        <div className="airport-modal-body">
          <div className="airport-info-section">
            <div className="airport-info-grid">
              <div className="airport-info-item">
                <span className="airport-info-label">Tier</span>
                <span className="airport-info-value">Tier {airport.tier}</span>
              </div>
              <div className="airport-info-item">
                <span className="airport-info-label">MRO Facility</span>
                <span className="airport-info-value">{airport.has_mro_facility ? 'Yes' : 'No'}</span>
              </div>
              {airport.is_udan_airport && (
                <div className="airport-info-item">
                  <span className="airport-badge">UDAN Airport</span>
                </div>
              )}
            </div>

            {airport.mro_capabilities.length > 0 && (
              <div className="airport-capabilities">
                <div className="airport-info-label">MRO Capabilities:</div>
                <div className="capability-tags">
                  {airport.mro_capabilities.map(cap => (
                    <span key={cap} className="capability-tag">
                      {cap.replace(/_/g, ' ')}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="aircraft-list-section">
            <h3>Aircraft at this Location ({aircraft.length})</h3>
            
            {aircraft.length === 0 ? (
              <div className="no-aircraft">No aircraft currently stationed at this airport</div>
            ) : (
              <div className="aircraft-list">
                {aircraft.map((a) => (
                  <div key={a.registration} className="aircraft-card">
                    <div className="aircraft-card-header">
                      <div className="aircraft-registration">
                        <span className="aircraft-icon">✈️</span>
                        {a.registration}
                      </div>
                      <div 
                        className="aircraft-status-badge"
                        style={{ backgroundColor: getStatusColor(a) }}
                      >
                        {getStatusLabel(a)}
                      </div>
                    </div>

                    <div className="aircraft-metrics">
                      <div className="aircraft-metric">
                        <span className="metric-label">Risk Score</span>
                        <span className="metric-value" style={{ color: getStatusColor(a) }}>
                          {a.risk_score.toFixed(1)}
                        </span>
                      </div>
                      <div className="aircraft-metric">
                        <span className="metric-label">RUL Cycles</span>
                        <span className="metric-value">{a.rul_cycles.toLocaleString()}</span>
                      </div>
                      <div className="aircraft-metric">
                        <span className="metric-label">Total Cycles</span>
                        <span className="metric-value">{a.total_cycles.toLocaleString()}</span>
                      </div>
                      <div className="aircraft-metric">
                        <span className="metric-label">Degradation</span>
                        <span className="metric-value">{a.degradation_score.toFixed(1)}%</span>
                      </div>
                    </div>

                    {needsMaintenance(a) && (
                      <div className="maintenance-warning">
                        ⚠️ Maintenance Required
                      </div>
                    )}

                    <div className="aircraft-actions">
                      <button
                        className="btn-generate-log"
                        onClick={() => handleGenerateLog(a.registration)}
                        disabled={generatingLogs.has(a.registration)}
                      >
                        {generatingLogs.has(a.registration) ? (
                          <>
                            <span className="spinner"></span>
                            Generating...
                          </>
                        ) : (
                          <>📋 Generate Maintenance Log</>
                        )}
                      </button>
                      
                      {maintenanceUrls.has(a.registration) && (
                        <a
                          href={maintenanceUrls.get(a.registration)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="btn-view-log"
                        >
                          View Log
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
