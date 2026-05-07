"""
Incident Classification Module

Intelligent incident severity and type classification based on error patterns,
connector criticality, and custom rules.
"""

import logging
from typing import Dict, Any, List
from enum import Enum

from ..utils.logger import get_logger

logger = get_logger(__name__)


class IncidentType(str, Enum):
    """Incident types"""
    CONNECTOR_FAILURE = "CONNECTOR_FAILURE"
    PERMISSION_SYNC_FAILURE = "PERMISSION_SYNC_FAILURE"
    AUTH_FAILURE = "AUTH_FAILURE"
    TIMEOUT = "TIMEOUT"
    CAPACITY = "CAPACITY"
    DATA_QUALITY = "DATA_QUALITY"
    UNKNOWN = "UNKNOWN"


class IncidentClassifier:
    """
    Classifies incidents based on error patterns and rules.
    
    Determines severity level (P1-P4) and incident type based on:
    - Error message patterns
    - Connector criticality
    - System health metrics
    - Custom rule matching
    """
    
    # Pattern-based classification rules
    CRITICAL_PATTERNS = [
        "connection timeout",
        "authentication failed",
        "invalid credentials",
        "certificate error",
        "ssl error",
        "service unavailable",
    ]
    
    HIGH_PATTERNS = [
        "sync failure",
        "permission denied",
        "rate limit",
        "partial failure",
        "missing data",
    ]
    
    MEDIUM_PATTERNS = [
        "warning",
        "slow performance",
        "retry",
        "timeout",
    ]
    
    CRITICAL_CONNECTORS = {
        "active_directory",
        "okta",
        "azure_ad",
        "ldap",
    }
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the classifier.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        logger.info("Incident Classifier initialized")
    
    def classify(
        self,
        connector_id: str,
        error_message: str,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Classify an incident.
        
        Args:
            connector_id: ID of the affected connector
            error_message: Error message text
            metadata: Additional context metadata
        
        Returns:
            Dictionary with classification results:
            - severity: P1, P2, P3, or P4
            - type: Incident type
            - reasoning: Explanation of classification
            - suggested_action: Recommended first action
        """
        metadata = metadata or {}
        error_lower = error_message.lower()
        
        # Determine incident type
        incident_type = self._determine_type(error_message)
        
        # Determine severity
        base_severity = self._determine_base_severity(error_lower)
        
        # Adjust for connector criticality
        is_critical_connector = connector_id.lower() in self.CRITICAL_CONNECTORS
        if is_critical_connector and base_severity >= 3:
            base_severity -= 1  # Upgrade severity
        
        severity_map = {0: "P1", 1: "P2", 2: "P3", 3: "P4"}
        severity = severity_map.get(base_severity, "P3")
        
        # Determine suggested action
        suggested_action = self._suggest_action(incident_type, severity)
        
        # Build reasoning
        reasoning = self._build_reasoning(
            connector_id,
            incident_type,
            is_critical_connector,
            error_message
        )
        
        result = {
            "severity": severity,
            "type": incident_type.value,
            "reasoning": reasoning,
            "suggested_action": suggested_action,
            "is_critical_connector": is_critical_connector,
            "incident_type_enum": incident_type,
        }
        
        logger.info(
            f"Incident classified: {incident_type.value} - {severity}",
            extra={"connector": connector_id, "classification": result}
        )
        
        return result
    
    def _determine_type(self, error_message: str) -> IncidentType:
        """
        Determine incident type based on error message.
        
        Args:
            error_message: Error message text
        
        Returns:
            IncidentType enum value
        """
        error_lower = error_message.lower()
        
        if any(pattern in error_lower for pattern in [
            "connector", "connection", "connect", "offline"
        ]):
            return IncidentType.CONNECTOR_FAILURE
        
        elif any(pattern in error_lower for pattern in [
            "permission", "denied", "forbidden", "access", "authorization"
        ]):
            return IncidentType.PERMISSION_SYNC_FAILURE
        
        elif any(pattern in error_lower for pattern in [
            "auth", "credential", "password", "login", "token", "oauth"
        ]):
            return IncidentType.AUTH_FAILURE
        
        elif any(pattern in error_lower for pattern in [
            "timeout", "timed out", "time out", "hanging"
        ]):
            return IncidentType.TIMEOUT
        
        elif any(pattern in error_lower for pattern in [
            "memory", "cpu", "disk", "capacity", "limit", "quota"
        ]):
            return IncidentType.CAPACITY
        
        elif any(pattern in error_lower for pattern in [
            "invalid", "corrupt", "malformed", "format", "schema"
        ]):
            return IncidentType.DATA_QUALITY
        
        return IncidentType.UNKNOWN
    
    def _determine_base_severity(self, error_lower: str) -> int:
        """
        Determine base severity level (0=P1, 1=P2, 2=P3, 3=P4).
        
        Args:
            error_lower: Lowercase error message
        
        Returns:
            Severity index (0-3)
        """
        # Check critical patterns
        for pattern in self.CRITICAL_PATTERNS:
            if pattern in error_lower:
                return 0  # P1
        
        # Check high patterns
        for pattern in self.HIGH_PATTERNS:
            if pattern in error_lower:
                return 1  # P2
        
        # Check medium patterns
        for pattern in self.MEDIUM_PATTERNS:
            if pattern in error_lower:
                return 2  # P3
        
        # Default
        return 3  # P4
    
    def _suggest_action(
        self,
        incident_type: IncidentType,
        severity: str
    ) -> str:
        """
        Suggest initial action based on incident type and severity.
        
        Args:
            incident_type: Type of incident
            severity: Severity level
        
        Returns:
            Suggested action string
        """
        action_map = {
            IncidentType.CONNECTOR_FAILURE: (
                "Run connector health check and restart if needed. "
                "Check network connectivity and authentication credentials."
            ),
            IncidentType.PERMISSION_SYNC_FAILURE: (
                "Verify target system permissions and sync configuration. "
                "Check error logs for permission-related errors."
            ),
            IncidentType.AUTH_FAILURE: (
                "Verify connector credentials and API tokens. "
                "Check if credentials have expired or been rotated."
            ),
            IncidentType.TIMEOUT: (
                "Check system performance and network latency. "
                "Verify target system is responsive. Increase timeout if needed."
            ),
            IncidentType.CAPACITY: (
                "Check system resource utilization. "
                "Optimize database or increase capacity if needed."
            ),
            IncidentType.DATA_QUALITY: (
                "Review data validation rules and error details. "
                "Correct malformed data or schema mismatches."
            ),
            IncidentType.UNKNOWN: "Investigate error logs for root cause.",
        }
        
        base_action = action_map.get(incident_type, "Investigate error logs.")
        
        if severity == "P1":
            return f"CRITICAL: {base_action} Escalate immediately if not resolved."
        elif severity == "P2":
            return f"HIGH: {base_action} Monitor closely."
        
        return base_action
    
    def _build_reasoning(
        self,
        connector_id: str,
        incident_type: IncidentType,
        is_critical: bool,
        error_message: str
    ) -> str:
        """
        Build human-readable reasoning for the classification.
        
        Args:
            connector_id: Connector ID
            incident_type: Incident type
            is_critical: Whether connector is critical
            error_message: Original error message
        
        Returns:
            Reasoning string
        """
        parts = [f"Incident type: {incident_type.value}"]
        
        if is_critical:
            parts.append(f"Connector '{connector_id}' is critical infrastructure")
        
        parts.append(f"Error pattern: {self._extract_pattern(error_message)}")
        
        return " | ".join(parts)
    
    def _extract_pattern(self, error_message: str) -> str:
        """
        Extract the primary error pattern from message.
        
        Args:
            error_message: Error message
        
        Returns:
            Pattern description
        """
        error_lower = error_message.lower()
        
        for pattern in self.CRITICAL_PATTERNS:
            if pattern in error_lower:
                return pattern
        
        for pattern in self.HIGH_PATTERNS:
            if pattern in error_lower:
                return pattern
        
        # Return first 50 chars of error
        return error_message[:50]
