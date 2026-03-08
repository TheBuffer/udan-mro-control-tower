import axios from 'axios';
import type { Airport, Aircraft, ComponentDiagnosis, FleetOverview } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const airportService = {
  getAll: async (): Promise<Airport[]> => {
    const response = await api.get('/airports');
    return response.data;
  },
};

export const fleetService = {
  getOverview: async (): Promise<FleetOverview> => {
    const response = await api.get('/fleet/overview');
    return response.data;
  },
  
  getAircraft: async (): Promise<Aircraft[]> => {
    const response = await api.get('/aircraft');
    return response.data;
  },
  
  getAircraftDetails: async (registration: string): Promise<Aircraft> => {
    const response = await api.get(`/aircraft/${registration}/details`);
    return response.data;
  },
};

export const diagnosticsService = {
  getComponentDiagnosis: async (registration: string): Promise<ComponentDiagnosis> => {
    const response = await api.get(`/aircraft/${registration}/diagnosis`);
    return response.data;
  },
};

export const maintenanceLogService = {
  generateLog: async (registration: string): Promise<{ document_url: string }> => {
    const response = await api.post('/maintenance-log', {
      aircraft_registration: registration,
    });
    return response.data;
  },
};

export default api;
