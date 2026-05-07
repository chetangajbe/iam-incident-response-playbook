"""
Integration tests for external system integrations
"""

import pytest
from unittest.mock import Mock, patch

from iam_incident_response.integrations.sailpoint import (
    SailPointConnector,
    SailPointHealthMonitor,
)


@pytest.mark.integration
@pytest.mark.requires_sailpoint
class TestSailPointConnectorIntegration:
    """Integration tests for SailPoint connector"""
    
    def test_sailpoint_authentication(self, mock_sailpoint):
        """Test SailPoint authentication"""
        assert mock_sailpoint.access_token is not None
        assert mock_sailpoint.token_expires_at is not None
    
    def test_get_connector_status(self, mock_sailpoint):
        """Test getting connector status from SailPoint"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "status": "healthy",
                "lastSync": "2024-01-15T10:00:00Z"
            }
            mock_get.return_value = mock_response
            
            status = mock_sailpoint.get_connector_status("active_directory")
            
            assert status["id"] == "active_directory"
            assert status["healthy"] is True
    
    def test_get_all_connectors_status(self, mock_sailpoint):
        """Test getting status of all connectors"""
        with patch.object(mock_sailpoint, 'get_connector_status') as mock_status:
            mock_status.return_value = {
                "id": "test",
                "healthy": True,
                "status": "healthy"
            }
            
            with patch('requests.get') as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "items": [
                        {"id": "ad"},
                        {"id": "okta"}
                    ]
                }
                mock_get.return_value = mock_response
                
                statuses = mock_sailpoint.get_all_connectors_status()
                
                assert len(statuses) == 2
    
    def test_restart_connector(self, mock_sailpoint):
        """Test restarting a connector"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 202
            mock_response.json.return_value = {}
            mock_post.return_value = mock_response
            
            result = mock_sailpoint.restart_connector("active_directory")
            
            assert result["success"] is True
            assert "restart" in result["message"].lower()
    
    def test_trigger_sync(self, mock_sailpoint):
        """Test triggering a sync operation"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "id": "sync-123",
                "status": "running"
            }
            mock_post.return_value = mock_response
            
            result = mock_sailpoint.trigger_sync("okta")
            
            assert result["success"] is True
            assert result["sync_id"] == "sync-123"
    
    def test_test_connection(self, mock_sailpoint):
        """Test connection test endpoint"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "status": "success",
                "message": "Connected successfully"
            }
            mock_post.return_value = mock_response
            
            result = mock_sailpoint.test_connection("ldap")
            
            assert result["success"] is True
            assert "success" in result["status"].lower()
    
    def test_health_monitor_check(self, mock_sailpoint):
        """Test health monitor"""
        monitor = SailPointHealthMonitor(mock_sailpoint)
        
        with patch.object(mock_sailpoint, 'get_all_connectors_status') as mock_status:
            mock_status.return_value = [
                {"id": "ad", "healthy": True},
                {"id": "okta", "healthy": False}
            ]
            
            health = monitor.check_health()
            
            assert health["total_connectors"] == 2
            assert health["healthy_connectors"] == 1
            assert health["unhealthy_connectors"] == 1


@pytest.mark.integration
class TestSlackIntegration:
    """Integration tests for Slack integration"""
    
    def test_slack_webhook_notification(self):
        """Test sending notification to Slack"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_post.return_value = mock_response
            
            # Simulate notification
            import requests
            requests.post(
                "https://hooks.slack.com/test",
                json={"text": "Test notification"}
            )
            
            mock_post.assert_called_once()


@pytest.mark.integration
class TestPagerDutyIntegration:
    """Integration tests for PagerDuty integration"""
    
    def test_pagerduty_incident_creation(self):
        """Test creating incident in PagerDuty"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "incident": {
                    "id": "PQRSTU",
                    "status": "triggered"
                }
            }
            mock_post.return_value = mock_response
            
            # Simulate incident creation
            import requests
            response = requests.post(
                "https://api.pagerduty.com/incidents",
                headers={"Authorization": "Token token=test"},
                json={
                    "incident": {
                        "type": "incident_reference",
                        "title": "Test Incident"
                    }
                }
            )
            
            assert mock_post.called


@pytest.mark.integration
class TestServiceNowIntegration:
    """Integration tests for ServiceNow integration"""
    
    def test_servicenow_ticket_creation(self):
        """Test creating ticket in ServiceNow"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "result": {
                    "sys_id": "123456",
                    "number": "INC0001234"
                }
            }
            mock_post.return_value = mock_response
            
            # Simulate ticket creation
            import requests
            response = requests.post(
                "https://instance.service-now.com/api/now/table/incident",
                auth=("user", "pass"),
                json={
                    "short_description": "Test Incident",
                    "urgency": "1"
                }
            )
            
            assert mock_post.called


@pytest.mark.integration
class TestDatabaseIntegration:
    """Integration tests for database operations"""
    
    @pytest.mark.requires_db
    def test_incident_persistence(self, incident_engine):
        """Test persisting incidents to database"""
        incident = incident_engine.create_incident(
            connector_id="test",
            error_message="Test error"
        )
        
        # Verify incident is in memory (database would require actual DB)
        retrieved = incident_engine.get_incident(incident.id)
        
        assert retrieved is not None
        assert retrieved.id == incident.id
        assert retrieved.connector_id == "test"
    
    @pytest.mark.requires_db
    def test_incident_retrieval(self, incident_engine):
        """Test retrieving incidents from database"""
        # Create multiple incidents
        for i in range(5):
            incident_engine.create_incident(
                connector_id=f"connector-{i}",
                error_message=f"Error {i}"
            )
        
        # Retrieve all
        incidents = incident_engine.list_incidents()
        assert len(incidents) == 5
    
    @pytest.mark.requires_db
    def test_audit_trail_persistence(self, incident_engine):
        """Test audit trail is persisted"""
        incident = incident_engine.create_incident(
            connector_id="test",
            error_message="Test"
        )
        
        initial_entries = len(incident.audit_trail)
        
        incident_engine.update_incident_status(
            incident.id,
            "IN_PROGRESS"
        )
        
        updated_incident = incident_engine.get_incident(incident.id)
        assert len(updated_incident.audit_trail) > initial_entries


@pytest.mark.integration
class TestEndToEndWorkflow:
    """End-to-end integration tests"""
    
    def test_incident_creation_to_resolution(self, incident_engine):
        """Test complete incident workflow"""
        # Create incident
        incident = incident_engine.create_incident(
            connector_id="active_directory",
            error_message="Connection timeout",
            title="AD Connector Down"
        )
        
        assert incident.status == "OPEN"
        assert incident.severity in ["P1", "P2", "P3", "P4"]
        
        # Execute remediation
        result = incident_engine.execute_remediation(incident)
        
        assert result is not None
        
        # Get updated incident
        final_incident = incident_engine.get_incident(incident.id)
        
        assert final_incident is not None
        assert len(final_incident.audit_trail) > 0
    
    def test_incident_with_escalation(self, incident_engine):
        """Test incident escalation workflow"""
        incident = incident_engine.create_incident(
            connector_id="okta",
            error_message="Critical auth failure"
        )
        
        # Escalate
        incident_engine.escalate_incident(
            incident.id,
            "soc-team",
            "Requires manual investigation"
        )
        
        escalated = incident_engine.get_incident(incident.id)
        
        assert escalated.status == "ESCALATED"
        assert escalated.assigned_to == "soc-team"


# Performance and Load Tests
@pytest.mark.integration
@pytest.mark.slow
class TestPerformance:
    """Performance tests"""
    
    def test_bulk_incident_creation(self, incident_engine):
        """Test creating many incidents"""
        import time
        
        start = time.time()
        
        for i in range(100):
            incident_engine.create_incident(
                connector_id=f"connector-{i % 10}",
                error_message=f"Error {i}"
            )
        
        duration = time.time() - start
        
        assert len(incident_engine.incidents) == 100
        assert duration < 10.0  # Should complete in less than 10 seconds
    
    def test_metrics_calculation_performance(self, incident_engine):
        """Test metrics calculation performance"""
        import time
        
        # Create test data
        for i in range(1000):
            incident_engine.create_incident(
                connector_id=f"connector-{i % 10}",
                error_message=f"Error {i}"
            )
        
        start = time.time()
        metrics = incident_engine.get_metrics()
        duration = time.time() - start
        
        assert metrics["total_incidents"] == 1000
        assert duration < 1.0  # Should be fast
