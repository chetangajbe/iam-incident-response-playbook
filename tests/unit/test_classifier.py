"""
Unit tests for IncidentClassifier
"""

import pytest
from iam_incident_response.core.classifier import (
    IncidentClassifier,
    IncidentType,
)


@pytest.mark.unit
class TestIncidentClassifier:
    """Test suite for IncidentClassifier"""
    
    def test_classifier_initialization(self, classifier):
        """Test classifier initialization"""
        assert classifier is not None
        assert len(classifier.CRITICAL_PATTERNS) > 0
        assert len(classifier.CRITICAL_CONNECTORS) > 0
    
    def test_classify_connector_failure(self, classifier):
        """Test classification of connector failure"""
        result = classifier.classify(
            connector_id="active_directory",
            error_message="Connection timeout"
        )
        
        assert result["type"] == IncidentType.CONNECTOR_FAILURE.value
        assert result["severity"] in ["P1", "P2", "P3", "P4"]
    
    def test_classify_auth_failure(self, classifier):
        """Test classification of authentication failure"""
        result = classifier.classify(
            connector_id="okta",
            error_message="Invalid credentials"
        )
        
        assert result["type"] == IncidentType.AUTH_FAILURE.value
    
    def test_classify_permission_failure(self, classifier):
        """Test classification of permission failure"""
        result = classifier.classify(
            connector_id="ldap",
            error_message="Permission denied for target system"
        )
        
        assert result["type"] == IncidentType.PERMISSION_SYNC_FAILURE.value
    
    def test_classify_timeout(self, classifier):
        """Test classification of timeout"""
        result = classifier.classify(
            connector_id="okta",
            error_message="Request timed out after 30 seconds"
        )
        
        assert result["type"] == IncidentType.TIMEOUT.value
    
    def test_classify_capacity_issue(self, classifier):
        """Test classification of capacity issue"""
        result = classifier.classify(
            connector_id="active_directory",
            error_message="Memory limit exceeded"
        )
        
        assert result["type"] == IncidentType.CAPACITY.value
    
    def test_classify_data_quality(self, classifier):
        """Test classification of data quality issue"""
        result = classifier.classify(
            connector_id="okta",
            error_message="Invalid JSON format in response"
        )
        
        assert result["type"] == IncidentType.DATA_QUALITY.value
    
    def test_classify_critical_connector_p1(self, classifier):
        """Test P1 classification for critical connector"""
        result = classifier.classify(
            connector_id="active_directory",
            error_message="Connection timeout"
        )
        
        # AD is critical, so timeout should be P1
        assert result["severity"] == "P1"
        assert result["is_critical_connector"] is True
    
    def test_classify_non_critical_connector_p3(self, classifier):
        """Test lower severity for non-critical connector"""
        result = classifier.classify(
            connector_id="custom_app",
            error_message="Connection timeout"
        )
        
        # Non-critical connector with same error gets lower severity
        assert result["severity"] in ["P2", "P3", "P4"]
    
    def test_classify_p1_critical_pattern(self, classifier):
        """Test P1 severity for critical pattern"""
        result = classifier.classify(
            connector_id="test_connector",
            error_message="Service unavailable"
        )
        
        assert result["severity"] == "P1"
    
    def test_classify_p2_high_pattern(self, classifier):
        """Test P2 severity for high priority pattern"""
        result = classifier.classify(
            connector_id="test_connector",
            error_message="Partial sync failure occurred"
        )
        
        assert result["severity"] == "P2"
    
    def test_classification_has_reasoning(self, classifier):
        """Test that classification includes reasoning"""
        result = classifier.classify(
            connector_id="okta",
            error_message="Connection timeout"
        )
        
        assert "reasoning" in result
        assert len(result["reasoning"]) > 0
    
    def test_classification_has_suggested_action(self, classifier):
        """Test that classification includes suggested action"""
        result = classifier.classify(
            connector_id="okta",
            error_message="Connection timeout"
        )
        
        assert "suggested_action" in result
        assert len(result["suggested_action"]) > 0
    
    def test_determine_type_unknown(self, classifier):
        """Test unknown incident type"""
        result = classifier.classify(
            connector_id="test",
            error_message="Some random error message"
        )
        
        assert result["type"] == IncidentType.UNKNOWN.value
    
    def test_classification_result_structure(self, classifier):
        """Test classification result has expected structure"""
        result = classifier.classify(
            connector_id="okta",
            error_message="Test error"
        )
        
        required_keys = [
            "severity",
            "type",
            "reasoning",
            "suggested_action",
            "is_critical_connector"
        ]
        
        for key in required_keys:
            assert key in result


@pytest.mark.unit
class TestIncidentType:
    """Test IncidentType enum"""
    
    def test_incident_type_values(self):
        """Test incident type enum values"""
        assert IncidentType.CONNECTOR_FAILURE.value == "CONNECTOR_FAILURE"
        assert IncidentType.PERMISSION_SYNC_FAILURE.value == "PERMISSION_SYNC_FAILURE"
        assert IncidentType.AUTH_FAILURE.value == "AUTH_FAILURE"
        assert IncidentType.TIMEOUT.value == "TIMEOUT"
        assert IncidentType.CAPACITY.value == "CAPACITY"
        assert IncidentType.DATA_QUALITY.value == "DATA_QUALITY"
        assert IncidentType.UNKNOWN.value == "UNKNOWN"
