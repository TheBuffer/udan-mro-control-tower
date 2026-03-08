"""
Lambda function for aircraft risk scoring.

This function:
1. Calculates risk scores based on aircraft health data (degradation, RUL)
2. Generates explainable risk factors with importance weights
3. Maps risk scores to severity levels (Low/Medium/High)
4. Stores risk scores to DynamoDB
5. Publishes alerts for high-risk aircraft (≥67)
"""

import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Any, Tuple
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

from src.utils import get_logger, get_dynamodb_resource, get_sns_client

logger = get_logger(__name__)

# Environment variables
RISK_SCORES_TABLE = os.getenv("RISK_SCORES_TABLE", "RiskScores")
AIRCRAFT_HEALTH_TABLE = os.getenv("AIRCRAFT_HEALTH_TABLE", "AircraftHealth")
FLIGHT_OPS_TABLE = os.getenv("FLIGHT_OPERATIONS_TABLE", "FlightOperations")
ALERT_SNS_TOPIC = os.getenv("ALERT_SNS_TOPIC", "")

# Risk scoring thresholds
HIGH_RISK_THRESHOLD = 67  # ≥67 is high risk
MEDIUM_RISK_THRESHOLD = 34  # 34-66 is medium risk
# <34 is low risk

# Component weights for risk calculation
PREDICTIVE_WEIGHT = 0.40  # 40% - Based on degradation and RUL
OPERATIONAL_WEIGHT = 0.30  # 30% - Based on recent flight operations
HISTORICAL_WEIGHT = 0.20  # 20% - Based on maintenance history
CONTEXTUAL_WEIGHT = 0.10  # 10% - Based on route and airport context


class RiskScoringError(Exception):
    """Custom exception for risk scoring errors."""
    pass


def calculate_predictive_risk(health_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
    """
    Calculate predictive risk component based on aircraft health data.
    
    Args:
        health_data: Aircraft health data with degradation_score and RUL
    
    Returns:
        Tuple of (risk_score, risk_factors)
    """
    risk_factors = []
    
    degradation_score = float(health_data.get("degradation_score", 0))
    rul = health_data.get("remaining_useful_life")
    anomaly_detected = health_data.get("anomaly_detected", False)
    
    # Degradation-based risk (0-100 scale)
    # degradation_score is 0.0-1.0, convert to 0-100
    degradation_risk = degradation_score * 100
    
    risk_factors.append({
        "factor": "Engine Degradation",
        "value": f"{degradation_score:.2%}",
        "impact": degradation_risk,
        "importance": 0.5
    })
    
    # RUL-based risk
    rul_risk = 0
    if rul is not None:
        rul = float(rul)
        if rul < 20:
            rul_risk = 90  # Critical
        elif rul < 50:
            rul_risk = 70  # High
        elif rul < 100:
            rul_risk = 40  # Medium
        else:
            rul_risk = 10  # Low
        
        risk_factors.append({
            "factor": "Remaining Useful Life",
            "value": f"{rul:.0f} cycles",
            "impact": rul_risk,
            "importance": 0.3
        })
    
    # Anomaly detection flag
    anomaly_risk = 80 if anomaly_detected else 0
    if anomaly_detected:
        risk_factors.append({
            "factor": "Anomaly Detected",
            "value": "Yes",
            "impact": anomaly_risk,
            "importance": 0.2
        })
    
    # Calculate weighted predictive risk
    total_weight = 0.5  # degradation
    predictive_risk = degradation_risk * 0.5
    
    if rul is not None:
        predictive_risk += rul_risk * 0.3
        total_weight += 0.3
    
    if anomaly_detected:
        predictive_risk += anomaly_risk * 0.2
        total_weight += 0.2
    
    # Normalize if not all factors present
    if total_weight > 0:
        predictive_risk = predictive_risk / total_weight
    
    return predictive_risk, risk_factors


def calculate_operational_risk(flight_data: List[Dict[str, Any]]) -> Tuple[float, List[Dict[str, Any]]]:
    """
    Calculate operational risk based on recent flight operations.
    
    Args:
        flight_data: List of recent flight operations
    
    Returns:
        Tuple of (risk_score, risk_factors)
    """
    risk_factors = []
    
    if not flight_data:
        return 0, risk_factors
    
    # Count grounded aircraft
    grounded_count = sum(1 for f in flight_data if f.get("status") == "grounded")
    grounded_ratio = grounded_count / len(flight_data) if flight_data else 0
    
    # Grounded aircraft is high risk
    grounded_risk = grounded_ratio * 100
    
    if grounded_count > 0:
        risk_factors.append({
            "factor": "Aircraft Grounded",
            "value": f"{grounded_count}/{len(flight_data)} recent flights",
            "impact": grounded_risk,
            "importance": 0.6
        })
    
    # Check for maintenance-related delays
    maintenance_delays = sum(1 for f in flight_data if f.get("is_maintenance_related", False))
    delay_ratio = maintenance_delays / len(flight_data) if flight_data else 0
    delay_risk = delay_ratio * 60
    
    if maintenance_delays > 0:
        risk_factors.append({
            "factor": "Maintenance-Related Delays",
            "value": f"{maintenance_delays}/{len(flight_data)} flights",
            "impact": delay_risk,
            "importance": 0.4
        })
    
    # Calculate weighted operational risk
    operational_risk = (grounded_risk * 0.6) + (delay_risk * 0.4)
    
    return operational_risk, risk_factors


def calculate_risk_score(
    aircraft_registration: str,
    dynamodb_resource
) -> Dict[str, Any]:
    """
    Calculate comprehensive risk score for an aircraft.
    
    Args:
        aircraft_registration: Aircraft registration (e.g., "VT-ABC")
        dynamodb_resource: Boto3 DynamoDB resource
    
    Returns:
        Dictionary with risk score and details
    """
    # Fetch aircraft health data
    health_table = dynamodb_resource.Table(AIRCRAFT_HEALTH_TABLE)
    
    try:
        # Get latest health record for this aircraft
        response = health_table.query(
            KeyConditionExpression="aircraft_registration = :reg",
            ExpressionAttributeValues={":reg": aircraft_registration},
            ScanIndexForward=False,  # Sort descending by timestamp
            Limit=1
        )
        
        health_data = response["Items"][0] if response["Items"] else None
        
    except ClientError as e:
        logger.warning(f"Could not fetch health data for {aircraft_registration}: {e}")
        health_data = None
    
    # Fetch recent flight operations
    flight_table = dynamodb_resource.Table(FLIGHT_OPS_TABLE)
    
    try:
        # Use scan with filter instead of GSI query
        # Note: This works for current dataset size but may need GSI optimization if table grows significantly
        response = flight_table.scan(
            FilterExpression="aircraft_registration = :reg",
            ExpressionAttributeValues={":reg": aircraft_registration},
            Limit=10  # Last 10 flights
        )
        
        flight_data = response["Items"]
        
    except ClientError as e:
        logger.warning(f"Could not fetch flight data for {aircraft_registration}: {e}")
        flight_data = []
    
    # Calculate risk components
    all_risk_factors = []
    
    # 1. Predictive risk (40%)
    if health_data:
        predictive_risk, predictive_factors = calculate_predictive_risk(health_data)
        all_risk_factors.extend(predictive_factors)
    else:
        predictive_risk = 50  # Default medium risk if no health data
        all_risk_factors.append({
            "factor": "No Health Data Available",
            "value": "Unknown",
            "impact": 50,
            "importance": 1.0
        })
    
    # 2. Operational risk (30%)
    operational_risk, operational_factors = calculate_operational_risk(flight_data)
    all_risk_factors.extend(operational_factors)
    
    # 3. Historical risk (20%) - Placeholder for now
    historical_risk = 20  # Default low risk
    
    # 4. Contextual risk (10%) - Placeholder for now
    contextual_risk = 10  # Default low risk
    
    # Calculate weighted total risk score (0-100)
    total_risk_score = (
        predictive_risk * PREDICTIVE_WEIGHT +
        operational_risk * OPERATIONAL_WEIGHT +
        historical_risk * HISTORICAL_WEIGHT +
        contextual_risk * CONTEXTUAL_WEIGHT
    )
    
    # Map to severity level
    if total_risk_score >= HIGH_RISK_THRESHOLD:
        severity = "High"
    elif total_risk_score >= MEDIUM_RISK_THRESHOLD:
        severity = "Medium"
    else:
        severity = "Low"
    
    # Sort risk factors by impact (descending)
    all_risk_factors.sort(key=lambda x: x["impact"], reverse=True)
    
    return {
        "aircraft_registration": aircraft_registration,
        "risk_score": round(total_risk_score, 2),
        "severity": severity,
        "risk_factors": all_risk_factors,
        "components": {
            "predictive": round(predictive_risk, 2),
            "operational": round(operational_risk, 2),
            "historical": round(historical_risk, 2),
            "contextual": round(contextual_risk, 2)
        },
        "health_data_available": health_data is not None,
        "flight_data_count": len(flight_data)
    }


def store_risk_score(
    risk_score_data: Dict[str, Any],
    dynamodb_resource
) -> None:
    """
    Store risk score to DynamoDB.
    
    Args:
        risk_score_data: Risk score data to store
        dynamodb_resource: Boto3 DynamoDB resource
    """
    table = dynamodb_resource.Table(RISK_SCORES_TABLE)
    
    # Convert floats to Decimal for DynamoDB
    def convert_floats(obj):
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: convert_floats(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_floats(item) for item in obj]
        return obj
    
    timestamp = datetime.now(timezone.utc).isoformat()
    
    item = {
        "aircraft_registration": risk_score_data["aircraft_registration"],
        "timestamp": timestamp,
        "risk_score": convert_floats(risk_score_data["risk_score"]),
        "severity": risk_score_data["severity"],
        "risk_factors": convert_floats(risk_score_data["risk_factors"]),
        "components": convert_floats(risk_score_data["components"]),
        "health_data_available": risk_score_data["health_data_available"],
        "flight_data_count": risk_score_data["flight_data_count"],
        "ttl": int((datetime.now(timezone.utc).timestamp() + 90 * 24 * 3600))  # 90 days TTL
    }
    
    try:
        table.put_item(Item=item)
        logger.info(f"Stored risk score for {risk_score_data['aircraft_registration']}: "
                   f"{risk_score_data['risk_score']} ({risk_score_data['severity']})")
    except ClientError as e:
        logger.error(f"Failed to store risk score: {e}")
        raise RiskScoringError(f"DynamoDB storage failed: {e}")


def publish_high_risk_alert(
    risk_score_data: Dict[str, Any],
    sns_client
) -> None:
    """
    Publish alert for high-risk aircraft.
    
    Args:
        risk_score_data: Risk score data
        sns_client: Boto3 SNS client
    """
    if not ALERT_SNS_TOPIC:
        logger.warning("ALERT_SNS_TOPIC not configured, skipping alert")
        return
    
    aircraft_reg = risk_score_data["aircraft_registration"]
    risk_score = risk_score_data["risk_score"]
    severity = risk_score_data["severity"]
    
    # Get top 3 risk factors
    top_factors = risk_score_data["risk_factors"][:3]
    factors_text = "\n".join([
        f"  - {f['factor']}: {f['value']} (Impact: {f['impact']:.1f})"
        for f in top_factors
    ])
    
    # Generate recommended actions based on risk factors
    recommended_actions = []
    for factor in top_factors:
        if "Degradation" in factor["factor"]:
            recommended_actions.append("Schedule engine inspection")
        if "Remaining Useful Life" in factor["factor"]:
            recommended_actions.append("Plan maintenance within recommended timeframe")
        if "Anomaly" in factor["factor"]:
            recommended_actions.append("Perform detailed diagnostic check")
        if "Grounded" in factor["factor"]:
            recommended_actions.append("Investigate grounding cause immediately")
    
    actions_text = "\n".join([f"  - {action}" for action in recommended_actions]) if recommended_actions else "  - Review aircraft status"
    
    message = f"""
HIGH RISK ALERT - Aircraft Maintenance Required

Aircraft: {aircraft_reg}
Risk Score: {risk_score:.2f}/100
Severity: {severity}

Top Risk Factors:
{factors_text}

Recommended Actions:
{actions_text}

Timestamp: {datetime.now(timezone.utc).isoformat()}

This is an automated alert from the UDAN MRO Control Tower system.
Please review the aircraft status and take appropriate action.
"""
    
    try:
        response = sns_client.publish(
            TopicArn=ALERT_SNS_TOPIC,
            Subject=f"HIGH RISK ALERT: {aircraft_reg} - Risk Score {risk_score:.0f}",
            Message=message
        )
        logger.info(f"Published high-risk alert for {aircraft_reg}, MessageId: {response['MessageId']}")
    except ClientError as e:
        logger.error(f"Failed to publish alert: {e}")
        # Don't raise exception - alerting failure shouldn't stop risk scoring


def lambda_handler(event, context):
    """
    Lambda handler for risk scoring.
    
    Event structure:
    {
        "aircraft_registration": "VT-ABC"  # Optional, if not provided, score all aircraft
    }
    """
    logger.info("Starting risk scoring")
    
    try:
        # Initialize AWS clients
        dynamodb = get_dynamodb_resource()
        sns_client = get_sns_client()
        
        # Get aircraft to score
        aircraft_registration = event.get("aircraft_registration")
        
        if aircraft_registration:
            # Score single aircraft
            aircraft_list = [aircraft_registration]
        else:
            # Score all aircraft with health data
            health_table = dynamodb.Table(AIRCRAFT_HEALTH_TABLE)
            response = health_table.scan(
                ProjectionExpression="aircraft_registration"
            )
            
            # Get unique aircraft registrations
            aircraft_list = list(set(item["aircraft_registration"] for item in response["Items"]))
            logger.info(f"Scoring {len(aircraft_list)} aircraft")
        
        scored_count = 0
        high_risk_count = 0
        
        for aircraft_reg in aircraft_list:
            try:
                # Calculate risk score
                risk_score_data = calculate_risk_score(aircraft_reg, dynamodb)
                
                # Store risk score
                store_risk_score(risk_score_data, dynamodb)
                
                scored_count += 1
                
                # Publish alert if high risk
                if risk_score_data["risk_score"] >= HIGH_RISK_THRESHOLD:
                    publish_high_risk_alert(risk_score_data, sns_client)
                    high_risk_count += 1
                
                if scored_count % 10 == 0:
                    logger.info(f"Scored {scored_count}/{len(aircraft_list)} aircraft")
                    
            except Exception as e:
                logger.error(f"Failed to score aircraft {aircraft_reg}: {e}")
                continue
        
        logger.info("Risk scoring completed successfully")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Risk scoring completed",
                "aircraft_scored": scored_count,
                "high_risk_aircraft": high_risk_count
            })
        }
        
    except Exception as e:
        logger.error(f"Risk scoring error: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "RiskScoringError",
                "message": str(e)
            })
        }
