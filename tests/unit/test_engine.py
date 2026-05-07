"""
Unit tests for the IncidentResponseEngine
"""

import pytest
from datetime import datetime

from iam_incident_response.core.engine import (
    IncidentResponseEngine,
    IncidentStatus,
    IncidentSeverity,
)


@pytest.mark.unit
class TestIncidentResponseEngine:
    """Test suite for IncidentResponseEngine"""
    
    def test_engine_initialization(self, incident_engine):
        """Test engine initialization"""
        assert incident_engine is not None
        assert len(incident_engine.incidents) == 0
        assert incident_engine.max_concurrent == 10
    
    def test_create_incident(self, incident_engine):
        """Test incident creation"""
        incident = incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Connection timeout",
            title="AD Connector Down",
            description="Active Directory connector is offline"
        )
        
        assert incident is not None
        assert incident.connector_id == "active_directory"
        assert incident.status == IncidentStatus.OPEN
        assert incident.error_message == "Connection timeout"
        assert incident.id in incident_engine.incidents
    
    def test_get_incident(self, incident_engine):
        """Test retrieving an incident"""
        incident = incident_engine.create_incident(
            connector_id="okta",
            error_message="Invalid credentials"
        )
        
        retrieved = incident_engine.get_incident(incident.id)
        
        assert retrieved is not None
        assert retrieved.id == incident.id
        assert retrieved.connector_id == "okta"
    
    def test_get_nonexistent_incident(self, incident_engine):
        """Test retrieving non-existent incident"""
        result = incident_engine.get_incident("INC-NONEXISTENT")
        assert result is None
    
    def test_list_incidents(self, incident_engine):
        """Test listing incidents"""
        # Create multiple incidents
        incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Connection timeout"
        )
        incident_engine.create_incident(
            connector_id="okta",
            error_message="Invalid credentials"
        )
        
        incidents = incident_engine.list_incidents()
        assert len(incidents) == 2
    
    def test_list_incidents_filter_by_connector(self, incident_engine):
        """Test filtering incidents by connector"""
        incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Error 1"
        )
        incident_engine.create_incident(
            connector_id="okta",
            error_message="Error 2"
        )
        
        incidents = incident_engine.list_incidents(connector_id="active_directory")
        assert len(incidents) == 1
        assert incidents[0].connector_id == "active_directory"
    
    def test_list_incidents_filter_by_status(self, incident_engine):
        """Test filtering incidents by status"""
        incident = incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Error"
        )
        
        # Change status
        incident_engine.update_incident_status(
            incident.id,
            IncidentStatus.RESOLVED
        )
        
        open_incidents = incident_engine.list_incidents(status=IncidentStatus.OPEN)
        assert len(open_incidents) == 0
        
        resolved_incidents = incident_engine.list_incidents(
            status=IncidentStatus.RESOLVED
        )
        assert len(resolved_incidents) == 1
    
    def test_update_incident_status(self, incident_engine):
        """Test updating incident status"""
        incident = incident_engine.create_incident(
            connector_id="okta",
            error_message="Test error"
        )
        
        updated = incident_engine.update_incident_status(
            incident.id,
            IncidentStatus.IN_PROGRESS,
            "Starting remediation"
        )
        
        assert updated.status == IncidentStatus.IN_PROGRESS
        assert len(updated.audit_trail) > 1
    
    def test_escalate_incident(self, incident_engine):
        """Test escalating an incident"""
        incident = incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Critical error"
        )
        
        escalated = incident_engine.escalate_incident(
            incident.id,
            "soc-team",
            "Unable to remediate automatically"
        )
        
        assert escalated.status == IncidentStatus.ESCALATED
        assert escalated.assigned_to == "soc-team"
    
    def test_close_incident(self, incident_engine):
        """Test closing an incident"""
        incident = incident_engine.create_incident(
            connector_id="okta",
            error_message="Test"
        )
        
        closed = incident_engine.close_incident(
            incident.id,
            "Issue resolved after restart"
        )
        
        assert closed.status == IncidentStatus.CLOSED
        assert closed.resolved_at is not None
    
    def test_execute_remediation(self, incident_engine):
        """Test executing remediation"""
        incident = incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Connection timeout"
        )
        
        result = incident_engine.execute_remediation(incident)
        
        assert result is not None
        assert "success" in result
        assert "incident_id" in result
        assert "steps" in result
    
    def test_get_metrics(self, incident_engine):
        """Test getting metrics"""
        # Create incidents
        incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Error 1"
        )
        incident_engine.create_incident(
            connector_id="okta",
            error_message="Error 2"
        )
        
        metrics = incident_engine.get_metrics()
        
        assert metrics["total_incidents"] == 2
        assert metrics["open_incidents"] == 2
        assert "avg_mttr_minutes" in metrics
        assert "resolution_rate" in metrics
    
    def test_audit_trail_created(self, incident_engine):
        """Test that audit trail is created"""
        incident = incident_engine.create_incident(
            connector_id="okta",
            error_message="Test"
        )
        
        assert len(incident.audit_trail) > 0
        assert incident.audit_trail[0]["action"] == "created"
    
    def test_audit_trail_updates(self, incident_engine):
        """Test that audit trail captures updates"""
        incident = incident_engine.create_incident(
            connector_id="okta",
            error_message="Test"
        )
        
        initial_trail_size = len(incident.audit_trail)
        
        incident_engine.update_incident_status(
            incident.id,
            IncidentStatus.IN_PROGRESS
        )
        
        updated_incident = incident_engine.get_incident(incident.id)
        assert len(updated_incident.audit_trail) > initial_trail_size


@pytest.mark.unit
class TestIncidentStatus:
    """Test IncidentStatus enum"""
    
    def test_status_values(self):
        """Test status enum values"""
        assert IncidentStatus.OPEN.value == "OPEN"
        assert IncidentStatus.IN_PROGRESS.value == "IN_PROGRESS"
        assert IncidentStatus.ESCALATED.value == "ESCALATED"
        assert IncidentStatus.RESOLVED.value == "RESOLVED"
        assert IncidentStatus.CLOSED.value == "CLOSED"


@pytest.mark.unit
class TestIncidentSeverity:
    """Test IncidentSeverity enum"""
    
    def test_severity_values(self):
        """Test severity enum values"""
        assert IncidentSeverity.P1.value == "P1"
        assert IncidentSeverity.P2.value == "P2"
        assert IncidentSeverity.P3.value == "P3"
        assert IncidentSeverity.P4.value == "P4"
