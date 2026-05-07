"""
Unit tests for RemediationExecutor
"""

import pytest
from datetime import datetime

from iam_incident_response.core.remediation import (
    RemediationExecutor,
    RemediationStep,
)


@pytest.mark.unit
class TestRemediationStep:
    """Test suite for RemediationStep"""
    
    def test_step_initialization(self):
        """Test remediation step initialization"""
        step = RemediationStep(
            name="Test Step",
            action="test_action",
            description="Test description"
        )
        
        assert step.name == "Test Step"
        assert step.action == "test_action"
        assert step.description == "Test description"
        assert step.status == "pending"
    
    def test_step_to_dict(self):
        """Test converting step to dictionary"""
        step = RemediationStep(
            name="Test Step",
            action="test_action",
            description="Test"
        )
        
        result = step.to_dict()
        
        assert result["name"] == "Test Step"
        assert result["action"] == "test_action"
        assert result["status"] == "pending"
    
    def test_step_with_rollback(self):
        """Test step with rollback action"""
        step = RemediationStep(
            name="Test Step",
            action="test_action",
            rollback_action="restore_config"
        )
        
        assert step.rollback_action == "restore_config"


@pytest.mark.unit
class TestRemediationExecutor:
    """Test suite for RemediationExecutor"""
    
    def test_executor_initialization(self, remediation_executor):
        """Test executor initialization"""
        assert remediation_executor is not None
        assert remediation_executor.max_retries == 3
        assert remediation_executor.auto_rollback is True
    
    def test_execute_remediation(self, remediation_executor, sample_incident):
        """Test executing remediation"""
        result = remediation_executor.execute(sample_incident)
        
        assert result is not None
        assert "success" in result
        assert "incident_id" in result
        assert "steps" in result
        assert "executed_steps" in result
        assert "failed_steps" in result
    
    def test_remediation_success(self, remediation_executor, sample_incident):
        """Test successful remediation"""
        result = remediation_executor.execute(sample_incident)
        
        assert result["success"] is True
        assert result["executed_steps"] > 0
    
    def test_remediation_has_steps(self, remediation_executor, sample_incident):
        """Test remediation returns steps"""
        result = remediation_executor.execute(sample_incident)
        
        assert len(result["steps"]) > 0
        
        for step in result["steps"]:
            assert "name" in step
            assert "action" in step
            assert "status" in step
    
    def test_get_remediation_steps(self, remediation_executor, sample_incident):
        """Test getting remediation steps for incident"""
        steps = remediation_executor._get_remediation_steps(sample_incident)
        
        assert len(steps) > 0
        assert all(isinstance(step, RemediationStep) for step in steps)
    
    def test_remediation_step_execution(self, remediation_executor):
        """Test individual step execution"""
        step = RemediationStep(
            name="Test Step",
            action="check_connector_health",
            description="Test"
        )
        
        result = remediation_executor._execute_step(step)
        
        assert result is not None
        assert isinstance(result, dict)
    
    def test_pre_flight_check(self, remediation_executor):
        """Test pre-flight check"""
        step = RemediationStep(
            name="Test",
            action="test"
        )
        
        result = remediation_executor._pre_flight_check(step)
        
        assert result is True
    
    def test_execute_action(self, remediation_executor):
        """Test action execution"""
        result = remediation_executor._execute_action("check_connector_health")
        
        assert result is not None
        assert isinstance(result, dict)
    
    def test_validate_result(self, remediation_executor):
        """Test result validation"""
        # Valid result
        valid_result = {"status": "healthy"}
        assert remediation_executor._validate_result(valid_result) is True
        
        # Another valid result
        valid_result2 = {"verified": True}
        assert remediation_executor._validate_result(valid_result2) is True
        
        # Invalid result
        invalid_result = {"status": "failed"}
        assert remediation_executor._validate_result(invalid_result) is False
    
    def test_remediation_result_structure(self, remediation_executor, sample_incident):
        """Test remediation result structure"""
        result = remediation_executor.execute(sample_incident)
        
        required_keys = [
            "success",
            "incident_id",
            "message",
            "steps",
            "executed_steps",
            "failed_steps"
        ]
        
        for key in required_keys:
            assert key in result
    
    def test_remediation_with_custom_steps(self, remediation_executor, sample_incident):
        """Test remediation with custom steps"""
        custom_steps = [
            RemediationStep(
                name="Custom Step 1",
                action="custom_action_1"
            ),
            RemediationStep(
                name="Custom Step 2",
                action="custom_action_2"
            )
        ]
        
        result = remediation_executor.execute(
            sample_incident,
            steps=custom_steps
        )
        
        assert result["success"] is True
        assert len(result["steps"]) == len(custom_steps)


@pytest.mark.unit
class TestRemediationStepExecution:
    """Test step execution flow"""
    
    def test_step_status_changes(self, remediation_executor):
        """Test step status changes during execution"""
        step = RemediationStep(
            name="Test",
            action="check_connector_health"
        )
        
        assert step.status == "pending"
        
        remediation_executor._execute_step(step)
        
        assert step.status == "completed"
    
    def test_step_timing(self, remediation_executor):
        """Test step timing is recorded"""
        step = RemediationStep(
            name="Test",
            action="check_connector_health"
        )
        
        assert step.started_at is None
        assert step.completed_at is None
        
        remediation_executor._execute_step(step)
        
        assert step.started_at is not None
        assert step.completed_at is not None
        assert step.completed_at >= step.started_at
