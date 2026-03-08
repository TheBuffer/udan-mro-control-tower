export interface Airport {
  icao_code: string;
  iata_code: string;
  name: string;
  city: string;
  state: string;
  latitude: number;
  longitude: number;
  tier: number;
  has_mro_facility: boolean;
  mro_capabilities: string[];
  is_international: boolean;
  is_udan_airport: boolean;
}

export interface Aircraft {
  registration: string;
  current_airport: string;
  total_cycles: number;
  degradation_score: number;
  rul_cycles: number;
  risk_score: number;
  last_updated: string;
  ata_codes?: string[];
}

export interface ComponentHealth {
  component_id: string;
  component_name: string;
  health_score: number;
  status: 'healthy' | 'elevated' | 'maintenance_required' | 'critical';
  concerning_sensors: Array<{
    sensor_name: string;
    deviation_pct: number;
    concern_level: string;
  }>;
}

export interface ComponentDiagnosis {
  aircraft_registration: string;
  timestamp: string;
  component_health: Record<string, ComponentHealth>;
  affected_ata_codes: Array<{
    jasc_code: string;
    jasc_description: string;
    status: string;
    components: string[];
  }>;
  summary: {
    total_components: number;
    healthy_components: number;
    elevated_components: number;
    maintenance_required: number;
    critical_components: number;
  };
}

export interface MaintenanceLog {
  aircraft_registration: string;
  date: string;
  timestamp: string;
  maintenance_type: string;
  ata_codes: string;
  work_description: string;
  current_airport: string;
  airport_tier: string;
  document_url: string;
}

export interface FleetOverview {
  total_aircraft: number;
  high_risk_count: number;
  maintenance_due_count: number;
  aircraft: Aircraft[];
}
