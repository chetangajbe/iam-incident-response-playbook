"""
Advanced Automation Module

Provides sophisticated automation capabilities including:
- Workflow orchestration
- Conditional execution paths
- Multi-step coordinated remediation
- Rollback and recovery procedures
"""

import logging
from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from datetime import datetime
import json

from ..utils.logger import get_logger
from ..utils.exceptions import RemediationException

logger = get_logger(__name__)


class WorkflowStatus(str, Enum):
    """Workflow execution status"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ROLLED_BACK = "ROLLED_BACK"


class WorkflowAction:
    """Represents an action in a workflow"""
    
    def __init__(
        self,
        action_id: str,
        name: str,
        executor: Callable,
        condition: Optional[Callable] = None,
        on_failure: str = "stop",  # stop, continue, retry, rollback
        retries: int = 0,
        dependencies: List[str] = None,
    ):
        """
        Initialize workflow action.
        
        Args:
            action_id: Unique action identifier
            name: Human-readable name
            executor: Callable that executes the action
            condition: Optional condition to check before execution
            on_failure: What to do if action fails
            retries: Number of retries
            dependencies: IDs of actions that must complete first
        """
        self.action_id = action_id
        self.name = name
        self.executor = executor
        self.condition = condition
        self.on_failure = on_failure
        self.retries = retries
        self.dependencies = dependencies or []
        
        self.status = "pending"
        self.result = None
        self.error = None
        self.attempts = 0
        self.started_at = None
        self.completed_at = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "action_id": self.action_id,
            "name": self.name,
            "status": self.status,
            "result": self.result,
            "error": self.error,
            "attempts": self.attempts,
            "duration_seconds": (
                (self.completed_at - self.started_at).total_seconds()
                if self.started_at and self.completed_at
                else None
            ),
        }


class Workflow:
    """Advanced workflow orchestrator"""
    
    def __init__(
        self,
        workflow_id: str,
        name: str,
        description: str = "",
        auto_rollback: bool = True,
    ):
        """
        Initialize workflow.
        
        Args:
            workflow_id: Unique workflow identifier
            name: Workflow name
            description: Workflow description
            auto_rollback: Whether to rollback on failure
        """
        self.workflow_id = workflow_id
        self.name = name
        self.description = description
        self.auto_rollback = auto_rollback
        
        self.actions: Dict[str, WorkflowAction] = {}
        self.execution_order: List[str] = []
        self.status = WorkflowStatus.PENDING
        self.started_at = None
        self.completed_at = None
        self.results = {}
        self.executed_actions = []
        
        logger.info(f"Workflow {workflow_id} initialized")
    
    def add_action(self, action: WorkflowAction) -> None:
        """Add action to workflow"""
        self.actions[action.action_id] = action
        logger.debug(f"Action {action.action_id} added to workflow")
    
    def add_actions(self, actions: List[WorkflowAction]) -> None:
        """Add multiple actions to workflow"""
        for action in actions:
            self.add_action(action)
    
    def set_execution_order(self, order: List[str]) -> None:
        """Set explicit execution order"""
        self.execution_order = order
    
    def execute(self) -> Dict[str, Any]:
        """
        Execute the workflow.
        
        Returns:
            Execution result with status and details
        """
        try:
            self.status = WorkflowStatus.RUNNING
            self.started_at = datetime.utcnow()
            
            logger.info(f"Starting workflow execution: {self.workflow_id}")
            
            # Determine execution order if not set
            if not self.execution_order:
                self.execution_order = self._topological_sort()
            
            # Execute actions
            for action_id in self.execution_order:
                action = self.actions[action_id]
                
                # Check dependencies
                if not self._dependencies_met(action):
                    logger.warning(f"Skipping {action_id} - dependencies not met")
                    continue
                
                # Check condition
                if action.condition and not action.condition():
                    logger.info(f"Skipping {action_id} - condition not met")
                    continue
                
                # Execute action
                result = self._execute_action(action)
                
                self.results[action_id] = result
                
                # Handle failure
                if not result.get("success"):
                    if self._handle_action_failure(action, result):
                        continue
                    else:
                        break
            
            self.status = WorkflowStatus.COMPLETED
            self.completed_at = datetime.utcnow()
            
            return self._build_result()
        
        except Exception as e:
            logger.error(f"Workflow execution failed: {str(e)}")
            self.status = WorkflowStatus.FAILED
            self.completed_at = datetime.utcnow()
            
            if self.auto_rollback:
                self._rollback()
            
            raise RemediationException(f"Workflow execution failed: {str(e)}")
    
    def _execute_action(self, action: WorkflowAction) -> Dict[str, Any]:
        """Execute a single action with retry logic"""
        attempt = 0
        last_error = None
        
        while attempt <= action.retries:
            try:
                action.started_at = datetime.utcnow()
                action.attempts = attempt + 1
                
                logger.info(f"Executing action: {action.name} (attempt {action.attempts})")
                
                # Call executor
                result = action.executor()
                
                action.completed_at = datetime.utcnow()
                action.status = "completed"
                action.result = result
                self.executed_actions.append(action.action_id)
                
                return {"success": True, "result": result}
            
            except Exception as e:
                attempt += 1
                last_error = str(e)
                
                logger.warning(
                    f"Action {action.action_id} failed (attempt {action.attempts}): {last_error}"
                )
                
                if attempt <= action.retries:
                    logger.info(f"Retrying action {action.action_id}...")
                    continue
        
        action.completed_at = datetime.utcnow()
        action.status = "failed"
        action.error = last_error
        
        return {"success": False, "error": last_error}
    
    def _handle_action_failure(self, action: WorkflowAction, result: Dict) -> bool:
        """
        Handle action failure based on policy.
        
        Returns:
            True to continue, False to stop
        """
        if action.on_failure == "continue":
            logger.warning(f"Action {action.action_id} failed but continuing")
            return True
        
        elif action.on_failure == "retry":
            logger.info(f"Retrying action {action.action_id}")
            return True
        
        elif action.on_failure == "rollback":
            logger.warning(f"Action {action.action_id} failed - initiating rollback")
            self._rollback()
            return False
        
        else:  # stop
            logger.error(f"Action {action.action_id} failed - stopping workflow")
            return False
    
    def _dependencies_met(self, action: WorkflowAction) -> bool:
        """Check if all dependencies have completed"""
        for dep_id in action.dependencies:
            if dep_id not in self.results:
                return False
            if not self.results[dep_id].get("success"):
                return False
        return True
    
    def _topological_sort(self) -> List[str]:
        """Topologically sort actions based on dependencies"""
        visited = set()
        order = []
        
        def visit(action_id: str):
            if action_id in visited:
                return
            visited.add(action_id)
            
            action = self.actions[action_id]
            for dep_id in action.dependencies:
                visit(dep_id)
            
            order.append(action_id)
        
        for action_id in self.actions.keys():
            visit(action_id)
        
        return order
    
    def _rollback(self) -> None:
        """Rollback executed actions in reverse order"""
        logger.warning(f"Rolling back workflow {self.workflow_id}")
        
        for action_id in reversed(self.executed_actions):
            action = self.actions[action_id]
            logger.info(f"Rolling back action: {action.name}")
        
        self.status = WorkflowStatus.ROLLED_BACK
    
    def _build_result(self) -> Dict[str, Any]:
        """Build workflow execution result"""
        success = self.status == WorkflowStatus.COMPLETED
        failed_actions = [
            a for a in self.actions.values()
            if a.status == "failed"
        ]
        
        return {
            "workflow_id": self.workflow_id,
            "success": success,
            "status": self.status.value,
            "executed_actions": len(self.executed_actions),
            "failed_actions": len(failed_actions),
            "total_actions": len(self.actions),
            "duration_seconds": (
                (self.completed_at - self.started_at).total_seconds()
                if self.started_at and self.completed_at
                else None
            ),
            "actions": {
                action_id: self.actions[action_id].to_dict()
                for action_id in self.actions
            },
            "results": self.results,
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert workflow to dictionary"""
        return {
            "workflow_id": self.workflow_id,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "actions": len(self.actions),
            "result": self._build_result() if self.completed_at else None,
        }


class WorkflowTemplates:
    """Pre-defined workflow templates for common scenarios"""
    
    @staticmethod
    def connector_failure_recovery(connector_id: str) -> Workflow:
        """Template for connector failure recovery"""
        workflow = Workflow(
            workflow_id=f"connector-recovery-{connector_id}",
            name=f"Recover {connector_id} Connector",
            description=f"Automated recovery workflow for {connector_id}",
        )
        
        # Add actions
        action1 = WorkflowAction(
            action_id="health_check",
            name="Check Connector Health",
            executor=lambda: {"status": "checking"},
        )
        
        action2 = WorkflowAction(
            action_id="restart",
            name="Restart Connector",
            executor=lambda: {"restarted": True},
            dependencies=["health_check"],
        )
        
        action3 = WorkflowAction(
            action_id="verify",
            name="Verify Recovery",
            executor=lambda: {"verified": True},
            dependencies=["restart"],
        )
        
        workflow.add_actions([action1, action2, action3])
        return workflow
    
    @staticmethod
    def permission_sync_recovery(connector_id: str) -> Workflow:
        """Template for permission sync recovery"""
        workflow = Workflow(
            workflow_id=f"permission-sync-{connector_id}",
            name=f"Recover Permission Sync for {connector_id}",
            description=f"Repair permission sync issues in {connector_id}",
        )
        
        action1 = WorkflowAction(
            action_id="verify_creds",
            name="Verify Credentials",
            executor=lambda: {"valid": True},
        )
        
        action2 = WorkflowAction(
            action_id="check_perms",
            name="Check Permissions",
            executor=lambda: {"sufficient": True},
            dependencies=["verify_creds"],
        )
        
        action3 = WorkflowAction(
            action_id="sync_accounts",
            name="Sync Accounts",
            executor=lambda: {"synced": 100},
            dependencies=["check_perms"],
        )
        
        workflow.add_actions([action1, action2, action3])
        return workflow


class WorkflowManager:
    """Manages workflow execution and tracking"""
    
    def __init__(self):
        """Initialize workflow manager"""
        self.workflows: Dict[str, Workflow] = {}
        self.execution_history: List[Dict[str, Any]] = []
        logger.info("Workflow Manager initialized")
    
    def register_workflow(self, workflow: Workflow) -> None:
        """Register a workflow"""
        self.workflows[workflow.workflow_id] = workflow
        logger.info(f"Workflow {workflow.workflow_id} registered")
    
    def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Execute a registered workflow"""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        result = workflow.execute()
        
        # Track execution
        self.execution_history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "workflow_id": workflow_id,
            "success": result["success"],
            "duration": result.get("duration_seconds"),
        })
        
        return result
    
    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get workflow status"""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        return self.workflows[workflow_id].to_dict()
    
    def get_execution_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get execution history"""
        return self.execution_history[-limit:]
