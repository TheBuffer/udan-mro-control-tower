import { Aircraft } from '../types';
import { maintenanceLogService } from '../services/api';
import './AircraftDetailModal.css';
import React from 'react';

interface AircraftDetailModalProps {
  aircraft: Aircraft;
  onClose: () => void;
}

const getRiskColor = (riskScore: number): string => {
  if (riskScore < 50) return '#22c55e';
  if (riskScore < 70) return '#eab308';
  return '#ef4444';
};

const getMaintenanceStatus = (degradation: number): { status: string; color: string } => {
  if (degradation < 0.5) return { status: 'Healthy', color: '#22c55e' };
  if (degradation < 0.7) return { status: 'Monitor', color: '#eab308' };
  if (degradation < 0.85) return { status: 'Maintenance Required', color: '#f97316' };
  return { status: 'Critical', color: '#ef4444' };
};

const getRecommendedAirportTier = (degradation: number): { tier: string; description: string; color: string } => {
  if (degradation >= 0.85) {
    return {
      tier: 'Tier 1',
      description: 'Major MRO hub with full maintenance capabilities required for critical condition',
      color: '#ef4444'
    };
  }
  if (degradation >= 0.7) {
    return {
      tier: 'Tier 1 or Tier 2',
      description: 'Airport with comprehensive maintenance facilities for scheduled repairs',
      color: '#f97316'
    };
  }
  if (degradation >= 0.5) {
    return {
      tier: 'Tier 2 or Tier 3',
      description: 'Regional airport with basic maintenance for monitoring and inspections',
      color: '#eab308'
    };
  }
  return {
    tier: 'Any Tier',
    description: 'Aircraft is healthy and can operate from any airport',
    color: '#22c55e'
  };
};

const getComponentAnalysis = (degradation: number, ataCodes: string[]): string => {
  if (ataCodes && ataCodes.length > 0) {
    return `Component-level issues detected in ${ataCodes.length} system(s). ATA codes: ${ataCodes.join(', ')}. Detailed inspection recommended.`;
  }
  if (degradation >= 0.85) {
    return 'Critical degradation detected. Comprehensive component inspection required immediately.';
  }
  if (degradation >= 0.7) {
    return 'Elevated degradation levels. Component-level diagnostics recommended to identify specific issues.';
  }
  if (degradation >= 0.5) {
    return 'Moderate wear detected. Continue monitoring component health trends.';
  }
  return 'All components operating within normal parameters. No immediate concerns.';
};

export default function AircraftDetailModal({ aircraft, onClose }: AircraftDetailModalProps) {
  const [maintenanceLogUrl, setMaintenanceLogUrl] = React.useState<string | null>(null);
  const [isGenerating, setIsGenerating] = React.useState(false);
  
  const maintenanceStatus = getMaintenanceStatus(aircraft.degradation_score);
  const recommendedTier = getRecommendedAirportTier(aircraft.degradation_score);
  const componentAnalysis = getComponentAnalysis(aircraft.degradation_score, aircraft.ata_codes || []);

  const handleGenerateMaintenanceLog = async () => {
    try {
      setIsGenerating(true);
      setMaintenanceLogUrl(null);

      const data = await maintenanceLogService.generateLog(aircraft.registration);
      
      console.log('Maintenance log response:', data);
      console.log('Response keys:', Object.keys(data));
      console.log('document_url value:', data.document_url);
      console.log('document_url type:', typeof data.document_url);
      
      if (data.document_url) {
        console.log('Setting maintenance log URL:', data.document_url);
        setMaintenanceLogUrl(data.document_url);
      } else {
        console.error('No document_url found in response!');
        console.error('Full response:', JSON.stringify(data, null, 2));
        alert('Maintenance log generated but URL not available. Check browser console for details.');
      }
    } catch (error) {
      console.error('Error generating maintenance log:', error);
      alert(`Failed to generate maintenance log: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{aircraft.registration}</h2>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>

        <div className="modal-body">
          <div className="detail-section">
            <h3>Health Status</h3>
            <div className="status-grid">
              <div className="status-item">
                <span className="status-label">Estimated Degradation</span>
                <span 
                  className="status-value large"
                  style={{ color: getRiskColor(aircraft.risk_score) }}
                >
                  {(aircraft.degradation_score * 100).toFixed(1)}%
                </span>
              </div>
              <div className="status-item">
                <span className="status-label">Maintenance Status</span>
                <span 
                  className="status-badge"
                  style={{ backgroundColor: maintenanceStatus.color }}
                >
                  {maintenanceStatus.status}
                </span>
              </div>
            </div>
          </div>

          <div className="detail-section">
            <h3>Operational Data</h3>
            <div className="info-grid">
              <div className="info-item">
                <span className="info-label">Current Location</span>
                <span className="info-value">{aircraft.current_airport}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Total Cycles</span>
                <span className="info-value">{aircraft.total_cycles.toLocaleString()}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Estimated RUL Cycles</span>
                <span className="info-value">{aircraft.rul_cycles.toLocaleString()}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Last Updated</span>
                <span className="info-value">
                  {new Date(aircraft.last_updated).toLocaleString()}
                </span>
              </div>
            </div>
          </div>

          {aircraft.ata_codes && aircraft.ata_codes.length > 0 && (
            <div className="detail-section">
              <h3>Component Issues</h3>
              <div className="ata-codes-list">
                {aircraft.ata_codes.map(code => (
                  <div key={code} className="ata-code-badge">
                    ATA {code}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="detail-section">
            <h3>Aircraft Status & Recommendations</h3>
            
            <div className="status-summary">
              <div className="summary-item">
                <span className="summary-label">Overall Status:</span>
                <span className="summary-text">{maintenanceStatus.status}</span>
              </div>
              
              <div className="summary-item">
                <span className="summary-label">Component Analysis:</span>
                <span className="summary-text">{componentAnalysis}</span>
              </div>
              
              <div className="summary-item">
                <span className="summary-label">Recommended Airport:</span>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
                  <span 
                    className="tier-badge"
                    style={{ backgroundColor: recommendedTier.color }}
                  >
                    {recommendedTier.tier}
                  </span>
                  <span className="summary-text" style={{ fontSize: '14px' }}>
                    {recommendedTier.description}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="modal-actions">
            <button 
              className="generate-log-btn"
              onClick={handleGenerateMaintenanceLog}
              disabled={isGenerating}
            >
              {isGenerating ? '⏳ Generating...' : '📋 Generate Maintenance Log'}
            </button>
            
            {maintenanceLogUrl && (
              <div style={{ marginTop: '12px', padding: '12px', backgroundColor: '#f0f9ff', borderRadius: '8px', border: '1px solid #0ea5e9' }}>
                <p style={{ margin: '0 0 8px 0', fontSize: '14px', fontWeight: '500', color: '#0c4a6e' }}>
                  ✅ Maintenance Log Generated
                </p>
                <a 
                  href={maintenanceLogUrl} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  style={{ 
                    display: 'inline-block',
                    padding: '8px 16px',
                    backgroundColor: '#0ea5e9',
                    color: 'white',
                    textDecoration: 'none',
                    borderRadius: '6px',
                    fontSize: '14px',
                    fontWeight: '500'
                  }}
                >
                  🔗 Open Maintenance Log
                </a>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
