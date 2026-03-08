# Design Document: Dynamic Aircraft-to-Engine Data Mapping

## Overview

The Dynamic Aircraft-to-Engine Data Mapping feature bridges the gap between real-time OpenSky flight data and the CMAPSS engine health dataset. Currently, when OpenSky detects a new aircraft, there's no mechanism to associate it with CMAPSS engine sensor data, causing prediction failures. This feature implements an intelligent, persistent mapping system that automatically assigns unused CMAPSS engine units to newly detected aircraft, enabling seamless predictive maintenance workflows.

The system operates as an event-driven middleware layer that intercepts new aircraft detections, performs intelligent CMAPSS engine assignment using a deterministic random algorithm, persists mappings for consistency, and ensures all downstream components (XGBoost predictions, risk scoring, dashboard) receive complete data. The design prioritizes minimal changes to existing Lambda functions, demo-friendly operations with reset capabilities, and cost-effective DynamoDB operations with caching strategies.

## Architecture

The mapping system integrates as a new Lambda function triggered by EventBridge events, sitting between flight data ingestion and health data consumption:

```mermaid
graph TB
    subgraph "Data Sources"
        A[OpenSky API]
        B[CMAPSS Dataset<br/>597 Engines]
    end
    
    subgraph "Ingestion Layer"
        C[flight_data_ingestion<br/>Lambda]
    end
    
    subgraph "Mapping Layer - NEW"
        D[aircraft_engine_mapper<br/>Lambda]
        E[AircraftEngineMapping<br/>DynamoDB Table]
    end
    
    subgraph "Processing Layer"
        F[aircraft_health_loader<br/>Lambda]
        G[predictive_maintenance_inference<br/>Lambda]
        H[risk_scoring_engine<br/>Lambda]
    end
    
    subgraph "Storage Layer"
        I[AircraftHealth<br/>DynamoDB]
        J[Predictions<br/>DynamoDB]
        K[RiskScores<br/>DynamoDB]
    end
    
    subgraph "Event Bus"
        L[EventBridge]
    end
    
    A -->|Fetch Aircraft| C
    C -->|Publish FlightDataUpdated| L
    L -->|Trigger on new aircraft| D
    D <-->|Query/Store Mapping| E
    D -->|Query Available Engines| B
    D -->|Publish MappingCreated| L
    L -->|Trigger Health Load| F
    F -->|Read Mapping| E
    F -->|Load CMAPSS Data| B
    F -->|Store Health Data| I
    I -->|Read Health| G
    G -->|Store Predictions| J
    J -->|Read Predictions| H
    H -->|Store Risk| K
