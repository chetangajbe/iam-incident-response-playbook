"""
Remediation Execution Module

Executes automated remediation steps with validation, rollback capabilities,
and comprehensive error handling.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from ..utils.logger import get_logger
from ..utils.exceptions import RemediationException

logger = get_logger(__name__)


class RemediationStep:
    """Represents a single remediation step"""
    
    def __init__(
        self,
        name: str,
        action: str,
        description: str = "",
        rollback_action: Optional[str] = None,
        timeout_seconds: int = 300,
    ):
        """
        Initialize remediation step.
        
        Args:
            name: Step name
            action: Action to execute
            description: Step description
            rollback_action: Rollback action if needed
            timeout_seconds: Step timeout in seconds
        """
        self.name = name
        self.action = action
        self.description = description
        self.rollback_action = rollback_action
        self.timeout_seconds = timeout_seconds
        self.status = "pending"
        self.result = None
        self.error = None
        self.started_at = None
        self.completed_at = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "action": self.action,
            "description": self.description,
            "status": self.status,
            "result": self.result,
            "error": self.error,
            "duration_seconds": (
                (self.completed_at - self.started_at).total_seconds()
                if self.started_at and self.completed_at
                else None
            ),
        }


class RemediationExecutor:
    """
    Executes remediation steps for incidents.
    
    Handles:
    - Step execution with timeouts
    - Pre-flight validation
    - Rollback on failure
    - Comprehensive logging and audit trail
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the remediation executor.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.timeout = self.config.get("remediation_timeout", 300)
        self.max_retries = self.config.get("remediation_retries", 3)
        self.auto_rollback = self.config.get("rollback_on_failure", True)
        logger.info("Remediation Executor initialized")
    
    def execute(
        self,
        incident: Any,
        auto_execute: bool = True,
        steps: Optional[List[RemediationStep]] = None,
    ) -> Dict[str, Any]:
        """
        Execute remediation for an incident.
        
        Args:
            incident: Incident object
            auto_execute: Whether to automatically execute steps
            steps: Optional custom remediation steps
        
        Returns:
            Result dictionary with execution details
        """
        try:
            # Get remediation steps for this incident
            if steps is None:
                steps = self._get_remediation_steps(incident)
            
            logger.info(
                f"Starting remediation for {incident.id}",
                extra={"incident_id": incident.id, "step_count": len(steps)}
            )
            
            executed_steps = []
            failed_steps = []
            
            for idx, step in enumerate(steps):
                logger.info(f"Executing step {idx + 1}/{len(steps)}: {step.name}")
                
                try:
                    # Execute step
                    step.started_at = datetime.utcnow()
                    result = self._execute_step(step)
                    step.completed_at = datetime.utcnow()
                    step.result = result
                    step.status = "completed"
                    executed_steps.append(step)
                    
                    logger.info(f"Step '{step.name}' completed successfully")
                
                except Exception as e:
                    step.completed_at = datetime.utcnow()
                    step.error = str(e)
                    step.status = "failed"
                    failed_steps.append(step)
                    
                    logger.error(f"Step '{step.name}' failed: {str(e)}")
                    
                    # Decide whether to continue or rollback
                    if self.auto_rollback:
                        logger.warning(f"Rolling back executed steps...")
                        self._rollback(executed_steps)
                        break
            
            # Determine overall success
            success = len(failed_steps) == 0
            
            return {
                "success": success,
                "incident_id": incident.id,
                "steps": [step.to_dict() for step in steps],
                "executed_steps": len(executed_steps),
                "failed_steps": len(failed_steps),
                "message": (
                    "Remediation completed successfully"
                    if success
                    else f"Remediation failed at step {len(executed_steps) + 1}"
                ),
                "error": (
                    failed_steps[0].error if failed_steps else None
                ),
            }
        
        except Exception as e:
            logger.error(f"Remediation execution error: {str(e)}")
            return {
                "success": False,
                "incident_id": incident.id,
                "message": "Remediation execution failed",
                "error": str(e),
                "steps": [],
            }
    
    def _get_remediation_steps(self, incident: Any) -> List[RemediationStep]:
        """
        Get remediation steps based on incident type.
        
        Args:
            incident: Incident object
        
        Returns:
            List of remediation steps
        """
        connector_id = incident.connector_id
        
        # Define default remediation steps
        steps = [
            RemediationStep(
                name="Health Check",
                action="check_connector_health",
                description=f"Verify health status of {connector_id}",
                timeout_seconds=60,
            ),
            RemediationStep(
                name="Credential Verification",
                action="verify_credentials",
                description="Verify connector credentials and permissions",
                timeout_seconds=90,
            ),
            RemediationStep(
                name="Connection Test",
                action="test_connection",
                description="Test connection to target system",
                timeout_seconds=120,
                rollback_action="restore_previous_config",
            ),
            RemediationStep(
                name="Sync Trigger",
                action="trigger_sync",
                description="Trigger connector sync operation",
                timeout_seconds=300,
                rollback_action="stop_sync",
            ),
            RemediationStep(
                name="Verification",
                action="verify_remediation",
                description="Verify remediation was successful",
                timeout_seconds=120,
            ),
        ]
        
        return steps
    
    def _execute_step(self, step: RemediationStep) -> Dict[str, Any]:
        """
        Execute a single remediation step.
        
        Args:
            step: Remediation step to execute
        
        Returns:
            Step execution result
        
        Raises:
            RemediationException: If step execution fails
        """
        # Validate step
        if not step.action:
            raise RemediationException("Step action not defined")
        
        # Simulate step execution
        # In production, this would call actual remediation actions
        logger.info(f"Executing action: {step.action}")
        
        # Pre-flight checks
        if not self._pre_flight_check(step):
            raise RemediationException(f"Pre-flight check failed for {step.name}")
        
        # Execute action
        result = self._execute_action(step.action)
        
        # Post-execution validation
        if not self._validate_result(result):
            raise RemediationException(f"Result validation failed for {step.name}")
        
        return result
    
    def _pre_flight_check(self, step: RemediationStep) -> bool:
        """
        Perform pre-flight checks before step execution.
        
        Args:
            step: Remediation step
        
        Returns:
            True if checks pass, False otherwise
        """
        logger.info(f"Pre-flight check for {step.name}")
        # In production, check system status, permissions, etc.
        return True
    
    def _execute_action(self, action: str) -> Dict[str, Any]:
        """
        Execute a remediation action.
        
        Args:
            action: Action to execute
        
        Returns:
            Action result
        """
        # Simulate action execution
        logger.info(f"Executing action: {action}")
        
        action_results = {
            "check_connector_health": {"status": "healthy", "last_sync": "2 minutes ago"},
            "verify_credentials": {"valid": True, "permissions": "sufficient"},
            "test_connection": {"connected": True, "latency_ms": 45},
            "trigger_sync": {"sync_id": "sync-123", "status": "running"},
            "verify_remediation": {"verified": True, "errors": 0},
            "restore_previous_config": {"restored": True},
            "stop_sync": {"stopped": True},
        }
        
        return action_results.get(
            action,
            {"status": "unknown", "message": f"Action {action} executed"}
        )
    
    def _validate_result(self, result: Dict[str, Any]) -> bool:
        """
        Validate step execution result.
        
        Args:
            result: Execution result
        
        Returns:
            True if result is valid, False otherwise
        """
        # Check for success indicators
        success_indicators = ["status", "verified", "valid", "connected", "healthy"]
        
        for indicator in success_indicators:
            if indicator in result:
                return result[indicator] not in [False, None, "failed"]
        
        return True
    
    def _rollback(self, executed_steps: List[RemediationStep]) -> None:
        """
        Rollback executed steps in reverse order.
        
        Args:
            executed_steps: List of executed steps to rollback
        """
        for step in reversed(executed_steps):
            if step.rollback_action:
                try:
                    logger.info(f"Rolling back step: {step.name}")
                    self._execute_action(step.rollback_action)
                except Exception as e:
                    logger.error(f"Rollback failed for {step.name}: {str(e)}")
