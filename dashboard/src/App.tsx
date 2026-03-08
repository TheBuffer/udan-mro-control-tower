import { useState, useEffect } from 'react';
import IndiaMap from './components/IndiaMap';
import AICopilotChat from './components/AICopilotChat';
import FleetOverview from './components/FleetOverview';
import AirportDetailModal from './components/AirportDetailModal';
import { fleetService } from './services/api';
import type { Airport, Aircraft } from './types';
import './App.css';

function App() {
  const [selectedAirport, setSelectedAirport] = useState<Airport | null>(null);
  const [aircraft, setAircraft] = useState<Aircraft[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchFleetData = async () => {
      try {
        setLoading(true);
        const aircraftData = await fleetService.getAircraft();
        setAircraft(aircraftData);
        setError(null);
      } catch (err) {
        console.error('Error fetching fleet data:', err);
        setError('Failed to load fleet data');
      } finally {
        setLoading(false);
      }
    };

    fetchFleetData();
  }, []);

  const stats = {
    totalAircraft: aircraft.length,
    highRisk: aircraft.filter(a => a.risk_score >= 70).length,
    maintenanceDue: aircraft.filter(a => a.rul_cycles < 100).length,
  };

  return (
    <div className="app">
      <header className="header">
        <h1>UDAN MRO Control Tower</h1>
        <p>Predictive Maintenance & Fleet Management Dashboard</p>
      </header>

      <main className="main-content">
        {loading ? (
          <div className="loading-state">Loading fleet data...</div>
        ) : error ? (
          <div className="error-state">{error}</div>
        ) : (
          <>
            {/* Summary Cards */}
            <div className="summary-cards">
              <div className="card">
                <h3>Total Aircraft</h3>
                <div className="stat">{stats.totalAircraft}</div>
                <div className="stat-label">In Fleet</div>
              </div>
              <div className="card">
                <h3>High Risk</h3>
                <div className="stat high-risk">{stats.highRisk}</div>
                <div className="stat-label">Requires Attention</div>
              </div>
              <div className="card">
                <h3>Maintenance Due</h3>
                <div className="stat maintenance">{stats.maintenanceDue}</div>
                <div className="stat-label">RUL &lt; 100 Cycles</div>
              </div>
              <div className="card">
                <h3>Total Airports</h3>
                <div className="stat">21</div>
                <div className="stat-label">Across India</div>
              </div>
            </div>

            {/* Two-column layout: Map + AI Chat */}
            <div className="two-column-layout">
              <div className="map-section">
                <h2>Fleet & Airport Map</h2>
                <IndiaMap
                  selectedAirport={selectedAirport?.icao_code}
                  onAirportClick={setSelectedAirport}
                  aircraft={aircraft}
                />
              </div>

              <div className="chat-section">
                <AICopilotChat />
              </div>
            </div>

            {/* Fleet Overview Section */}
            <FleetOverview aircraft={aircraft} />

            {/* Airport Detail Modal */}
            {selectedAirport && (
              <AirportDetailModal
                airport={selectedAirport}
                aircraft={aircraft.filter(a => a.current_airport === selectedAirport.icao_code)}
                onClose={() => setSelectedAirport(null)}
              />
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default App;
