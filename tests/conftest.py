"""
Pytest configuration and shared fixtures for testing
"""

import pytest
from unittest.mock import Mock, patch

from iam_incident_response.core.engine import (
    IncidentResponseEngine,
    Incident,
    IncidentStatus,
    IncidentSeverity,
)
from iam_incident_response.core.classifier import IncidentClassifier
from iam_incident_response.core.remediation import RemediationExecutor
from iam_incident_response.integrations.sailpoint import SailPointConnector


@pytest.fixture
def incident_engine():
    """Provide an IncidentResponseEngine instance"""
    return IncidentResponseEngine()


@pytest.fixture
def classifier():
    """Provide an IncidentClassifier instance"""
    return IncidentClassifier()


@pytest.fixture
def remediation_executor():
    """Provide a RemediationExecutor instance"""
    return RemediationExecutor()


@pytest.fixture
def sample_incident():
    """Provide a sample incident"""
    return Incident(
        id="INC-TEST123",
        connector_id="active_directory",
        severity=IncidentSeverity.P1,
        status=IncidentStatus.OPEN,
        title="Test Connector Failure",
        description="Test incident for unit testing",
        error_message="Connection timeout",
    )


@pytest.fixture
def mock_sailpoint():
    """Provide a mocked SailPointConnector"""
    with patch.object(SailPointConnector, '_authenticate'):
        connector = SailPointConnector(
            api_url="https://test.api.identitynow.com",
            client_id="test_client",
            client_secret="test_secret",
        )
        connector.access_token = "test_token"
        return connector


@pytest.fixture
def mock_requests(monkeypatch):
    """Mock requests library"""
    mock = Mock()
    monkeypatch.setattr("requests.post", mock)
    monkeypatch.setattr("requests.get", mock)
    return mock


# Test markers
def pytest_configure(config):
    """Register custom markers"""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "mock_sailpoint: test mocking SailPoint API"
    )
    config.addinivalue_line(
        "markers", "requires_db: test requiring database"
    )
