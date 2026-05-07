"""
Main Incident Response Engine

Central orchestration engine for managing the complete incident lifecycle:
- Incident creation and tracking
- Runbook execution
- Status monitoring
- Escalation management
"""

import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, field

from ..utils.logger import get_logger
from ..utils.exceptions import IncidentException, RemediationException
from .classifier import IncidentClassifier
from .remediation import RemediationExecutor

logger = get_logger(__name__)


class IncidentSeverity(str, Enum):
    """Incident severity levels"""
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class IncidentStatus(str, Enum):
    """Incident status states"""
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


@dataclass
class Incident:
    """Incident data model"""
    id: str = field(default_factory=lambda: f"INC-{uuid.uuid4().hex[:8].upper()}")
    connector_id: str = ""
    severity: IncidentSeverity = IncidentSeverity.P2
    status: IncidentStatus = IncidentStatus.OPEN
    title: str = ""
    description: str = ""
    error_message: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    remediation_steps: List[str] = field(default_factory=list)
    audit_trail: List[Dict[str, Any]] = field(default_factory=list)


class IncidentResponseEngine:
    """
    Central orchestration engine for incident response.
    
    Manages the complete incident lifecycle including creation, classification,
    remediation execution, and escalation.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the incident response engine.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.classifier = IncidentClassifier()
        self.remediation_executor = RemediationExecutor()
        self.incidents: Dict[str, Incident] = {}
        self.max_concurrent = self.config.get("max_concurrent_incidents", 10)
        
        logger.info("Incident Response Engine initialized")
    
    def create_incident(
        self,
        connector_id: str,
        error_message: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Incident:
        """
        Create a new incident.
        
        Args:
            connector_id: ID of the affected connector
            error_message: Error message or description
            title: Incident title (auto-generated if not provided)
            description: Detailed description
            metadata: Additional metadata
        
        Returns:
            Created incident object
        
        Raises:
            IncidentException: If incident creation fails
        """
        try:
            # Classify the incident
            classification = self.classifier.classify(
                connector_id=connector_id,
                error_message=error_message
            )
            
            # Create incident
            incident = Incident(
                connector_id=connector_id,
                severity=IncidentSeverity[classification["severity"]],
                title=title or f"{connector_id} - {classification['type']}",
                description=description or error_message,
                error_message=error_message,
                metadata=metadata or {}
            )
            
            # Add to tracking
            self.incidents[incident.id] = incident
            self._add_audit_entry(incident, "created", "Incident created")
            
            logger.info(
                f"Incident created: {incident.id}",
                extra={
                    "incident_id": incident.id,
                    "severity": incident.severity.value,
                    "connector": connector_id
                }
            )
            
            return incident
        
        except Exception as e:
            logger.error(f"Failed to create incident: {str(e)}")
            raise IncidentException(f"Incident creation failed: {str(e)}")
    
    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """
        Retrieve an incident by ID.
        
        Args:
            incident_id: Incident ID
        
        Returns:
            Incident object or None if not found
        """
        return self.incidents.get(incident_id)
    
    def list_incidents(
        self,
        status: Optional[IncidentStatus] = None,
        severity: Optional[IncidentSeverity] = None,
        connector_id: Optional[str] = None,
    ) -> List[Incident]:
        """
        List incidents with optional filtering.
        
        Args:
            status: Filter by status
            severity: Filter by severity
            connector_id: Filter by connector ID
        
        Returns:
            List of matching incidents
        """
        results = list(self.incidents.values())
        
        if status:
            results = [i for i in results if i.status == status]
        if severity:
            results = [i for i in results if i.severity == severity]
        if connector_id:
            results = [i for i in results if i.connector_id == connector_id]
        
        return sorted(results, key=lambda x: x.created_at, reverse=True)
    
    def execute_remediation(
        self,
        incident: Incident,
        auto_execute: bool = True
    ) -> Dict[str, Any]:
        """
        Execute remediation for an incident.
        
        Args:
            incident: Incident to remediate
            auto_execute: Whether to automatically execute all steps
        
        Returns:
            Remediation result with status and details
        
        Raises:
            RemediationException: If remediation fails
        """
        try:
            # Update incident status
            incident.status = IncidentStatus.IN_PROGRESS
            self._add_audit_entry(incident, "remediation_started", "Remediation execution started")
            
            # Execute remediation
            result = self.remediation_executor.execute(
                incident=incident,
                auto_execute=auto_execute
            )
            
            # Update incident based on result
            if result.get("success"):
                incident.status = IncidentStatus.RESOLVED
                incident.resolved_at = datetime.utcnow()
                self._add_audit_entry(incident, "resolved", f"Incident resolved: {result.get('message')}")
                logger.info(f"Incident {incident.id} resolved successfully")
            else:
                incident.status = IncidentStatus.ESCALATED
                self._add_audit_entry(incident, "escalated", f"Remediation failed: {result.get('error')}")
                logger.warning(f"Incident {incident.id} escalated due to remediation failure")
            
            incident.remediation_steps = result.get("steps", [])
            return result
        
        except Exception as e:
            incident.status = IncidentStatus.ESCALATED
            self._add_audit_entry(incident, "escalated", f"Exception during remediation: {str(e)}")
            logger.error(f"Remediation failed for {incident.id}: {str(e)}")
            raise RemediationException(f"Remediation execution failed: {str(e)}")
    
    def update_incident_status(
        self,
        incident_id: str,
        status: IncidentStatus,
        notes: str = ""
    ) -> Incident:
        """
        Update incident status.
        
        Args:
            incident_id: Incident ID
            status: New status
            notes: Status update notes
        
        Returns:
            Updated incident
        
        Raises:
            IncidentException: If incident not found
        """
        incident = self.get_incident(incident_id)
        if not incident:
            raise IncidentException(f"Incident {incident_id} not found")
        
        incident.status = status
        incident.updated_at = datetime.utcnow()
        self._add_audit_entry(incident, "status_updated", f"Status changed to {status.value}: {notes}")
        
        logger.info(f"Incident {incident_id} status updated to {status.value}")
        return incident
    
    def escalate_incident(
        self,
        incident_id: str,
        assigned_to: str,
        reason: str = ""
    ) -> Incident:
        """
        Escalate an incident.
        
        Args:
            incident_id: Incident ID
            assigned_to: Escalation assignee
            reason: Escalation reason
        
        Returns:
            Updated incident
        """
        incident = self.update_incident_status(
            incident_id,
            IncidentStatus.ESCALATED,
            f"Escalated to {assigned_to}: {reason}"
        )
        incident.assigned_to = assigned_to
        logger.info(f"Incident {incident_id} escalated to {assigned_to}")
        return incident
    
    def close_incident(
        self,
        incident_id: str,
        resolution: str = ""
    ) -> Incident:
        """
        Close a resolved incident.
        
        Args:
            incident_id: Incident ID
            resolution: Resolution details
        
        Returns:
            Closed incident
        """
        incident = self.update_incident_status(
            incident_id,
            IncidentStatus.CLOSED,
            f"Resolved: {resolution}"
        )
        logger.info(f"Incident {incident_id} closed")
        return incident
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get incident metrics and statistics.
        
        Returns:
            Dictionary containing various metrics
        """
        incidents = list(self.incidents.values())
        
        resolved_incidents = [i for i in incidents if i.status == IncidentStatus.RESOLVED]
        p1_incidents = [i for i in incidents if i.severity == IncidentSeverity.P1]
        
        # Calculate MTTR (Mean Time to Resolution)
        mttr_minutes = []
        for incident in resolved_incidents:
            if incident.resolved_at:
                delta = incident.resolved_at - incident.created_at
                mttr_minutes.append(delta.total_seconds() / 60)
        
        avg_mttr = sum(mttr_minutes) / len(mttr_minutes) if mttr_minutes else 0
        
        return {
            "total_incidents": len(incidents),
            "open_incidents": len([i for i in incidents if i.status == IncidentStatus.OPEN]),
            "resolved_incidents": len(resolved_incidents),
            "escalated_incidents": len([i for i in incidents if i.status == IncidentStatus.ESCALATED]),
            "p1_incidents": len(p1_incidents),
            "p2_incidents": len([i for i in incidents if i.severity == IncidentSeverity.P2]),
            "p3_incidents": len([i for i in incidents if i.severity == IncidentSeverity.P3]),
            "p4_incidents": len([i for i in incidents if i.severity == IncidentSeverity.P4]),
            "avg_mttr_minutes": round(avg_mttr, 2),
            "resolution_rate": round(
                (len(resolved_incidents) / len(incidents) * 100) if incidents else 0, 2
            ),
        }
    
    def _add_audit_entry(
        self,
        incident: Incident,
        action: str,
        details: str,
        user: str = "system"
    ) -> None:
        """
        Add an entry to the incident's audit trail.
        
        Args:
            incident: Incident to update
            action: Action type
            details: Action details
            user: User performing the action
        """
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "details": details,
            "user": user
        }
        incident.audit_trail.append(entry)
        incident.updated_at = datetime.utcnow()
