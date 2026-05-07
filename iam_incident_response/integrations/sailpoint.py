"""
SailPoint Integration Module

Complete integration with SailPoint IdentityIQ and IdentityNow APIs
for connector management, health monitoring, and remediation.
"""

import logging
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from ..utils.logger import get_logger
from ..utils.exceptions import SailPointException

logger = get_logger(__name__)


class SailPointConnector:
    """
    SailPoint API integration for IAM operations.
    
    Provides:
    - Connector health monitoring
    - Account and identity management
    - Certification operations
    - Audit event retrieval
    """
    
    def __init__(
        self,
        api_url: str = "",
        client_id: str = "",
        client_secret: str = "",
        tenant_id: str = "",
    ):
        """
        Initialize SailPoint connector.
        
        Args:
            api_url: SailPoint API URL
            client_id: OAuth client ID
            client_secret: OAuth client secret
            tenant_id: Tenant ID
        """
        self.api_url = api_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.tenant_id = tenant_id
        self.access_token = None
        self.token_expires_at = None
        
        # Try to authenticate immediately
        if self.client_id and self.client_secret:
            try:
                self._authenticate()
            except Exception as e:
                logger.warning(f"Initial SailPoint authentication failed: {str(e)}")
        
        logger.info("SailPoint Connector initialized")
    
    def _authenticate(self) -> None:
        """
        Authenticate with SailPoint API.
        
        Raises:
            SailPointException: If authentication fails
        """
        try:
            auth_url = f"{self.api_url}/oauth/authorize"
            
            response = requests.post(
                auth_url,
                auth=(self.client_id, self.client_secret),
                data={"grant_type": "client_credentials"},
                timeout=10,
            )
            
            if response.status_code != 200:
                raise SailPointException(f"Authentication failed: {response.text}")
            
            data = response.json()
            self.access_token = data.get("access_token")
            expires_in = data.get("expires_in", 3600)
            self.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            
            logger.info("Successfully authenticated with SailPoint")
        
        except Exception as e:
            raise SailPointException(f"SailPoint authentication error: {str(e)}")
    
    def _ensure_authenticated(self) -> None:
        """Ensure access token is valid, refresh if needed."""
        if not self.access_token or (
            self.token_expires_at and datetime.utcnow() >= self.token_expires_at
        ):
            self._authenticate()
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers with authentication."""
        self._ensure_authenticated()
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
    
    def get_connector_status(
        self,
        connector_name: str,
    ) -> Dict[str, Any]:
        """
        Get connector health status.
        
        Args:
            connector_name: Connector name or ID
        
        Returns:
            Connector status information
        
        Raises:
            SailPointException: If API call fails
        """
        try:
            endpoint = f"{self.api_url}/api/connectors/{connector_name}/health"
            
            response = requests.get(
                endpoint,
                headers=self._get_headers(),
                timeout=10,
            )
            
            if response.status_code == 404:
                logger.warning(f"Connector not found: {connector_name}")
                return {
                    "id": connector_name,
                    "healthy": False,
                    "error": "Connector not found",
                    "status": "unknown",
                }
            
            if response.status_code != 200:
                raise SailPointException(f"API error: {response.text}")
            
            data = response.json()
            
            return {
                "id": connector_name,
                "healthy": data.get("status") == "healthy",
                "status": data.get("status", "unknown"),
                "last_sync": data.get("lastSync"),
                "error": data.get("error"),
                "details": data.get("details", {}),
            }
        
        except requests.RequestException as e:
            logger.error(f"Failed to get connector status: {str(e)}")
            return {
                "id": connector_name,
                "healthy": False,
                "error": str(e),
                "status": "unreachable",
            }
    
    def get_all_connectors_status(self) -> List[Dict[str, Any]]:
        """
        Get status of all connectors.
        
        Returns:
            List of connector status dictionaries
        """
        try:
            endpoint = f"{self.api_url}/api/connectors"
            
            response = requests.get(
                endpoint,
                headers=self._get_headers(),
                timeout=15,
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to get connectors: {response.text}")
                return []
            
            connectors = response.json().get("items", [])
            
            statuses = []
            for connector in connectors:
                status = self.get_connector_status(connector.get("id"))
                statuses.append(status)
            
            return statuses
        
        except Exception as e:
            logger.error(f"Error getting all connectors: {str(e)}")
            return []
    
    def restart_connector(self, connector_name: str) -> Dict[str, Any]:
        """
        Restart a connector.
        
        Args:
            connector_name: Connector name or ID
        
        Returns:
            Restart result
        """
        try:
            endpoint = f"{self.api_url}/api/connectors/{connector_name}/restart"
            
            response = requests.post(
                endpoint,
                headers=self._get_headers(),
                timeout=30,
            )
            
            if response.status_code not in [200, 202]:
                raise SailPointException(f"API error: {response.text}")
            
            logger.info(f"Connector {connector_name} restart initiated")
            
            return {
                "success": True,
                "connector": connector_name,
                "message": "Connector restart initiated",
            }
        
        except Exception as e:
            logger.error(f"Failed to restart connector: {str(e)}")
            return {
                "success": False,
                "connector": connector_name,
                "error": str(e),
            }
    
    def trigger_sync(
        self,
        connector_name: str,
        force_full: bool = False,
    ) -> Dict[str, Any]:
        """
        Trigger a sync operation.
        
        Args:
            connector_name: Connector name or ID
            force_full: Force full sync instead of incremental
        
        Returns:
            Sync trigger result
        """
        try:
            endpoint = f"{self.api_url}/api/connectors/{connector_name}/sync"
            
            payload = {
                "force_full_sync": force_full,
            }
            
            response = requests.post(
                endpoint,
                headers=self._get_headers(),
                json=payload,
                timeout=10,
            )
            
            if response.status_code not in [200, 202]:
                raise SailPointException(f"API error: {response.text}")
            
            data = response.json()
            
            logger.info(f"Sync triggered for {connector_name}")
            
            return {
                "success": True,
                "connector": connector_name,
                "sync_id": data.get("id"),
                "status": data.get("status"),
            }
        
        except Exception as e:
            logger.error(f"Failed to trigger sync: {str(e)}")
            return {
                "success": False,
                "connector": connector_name,
                "error": str(e),
            }
    
    def get_connector_logs(
        self,
        connector_name: str,
        hours: int = 1,
    ) -> List[Dict[str, Any]]:
        """
        Get connector logs.
        
        Args:
            connector_name: Connector name or ID
            hours: Number of hours of logs to retrieve
        
        Returns:
            List of log entries
        """
        try:
            endpoint = f"{self.api_url}/api/connectors/{connector_name}/logs"
            
            params = {
                "limit": 100,
                "since": datetime.utcnow() - timedelta(hours=hours),
            }
            
            response = requests.get(
                endpoint,
                headers=self._get_headers(),
                params=params,
                timeout=15,
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to get logs for {connector_name}")
                return []
            
            return response.json().get("items", [])
        
        except Exception as e:
            logger.error(f"Error retrieving connector logs: {str(e)}")
            return []
    
    def update_connector_config(
        self,
        connector_name: str,
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Update connector configuration.
        
        Args:
            connector_name: Connector name or ID
            config: Configuration dictionary
        
        Returns:
            Update result
        """
        try:
            endpoint = f"{self.api_url}/api/connectors/{connector_name}/config"
            
            response = requests.put(
                endpoint,
                headers=self._get_headers(),
                json=config,
                timeout=10,
            )
            
            if response.status_code not in [200, 202]:
                raise SailPointException(f"API error: {response.text}")
            
            logger.info(f"Configuration updated for {connector_name}")
            
            return {
                "success": True,
                "connector": connector_name,
                "message": "Configuration updated",
            }
        
        except Exception as e:
            logger.error(f"Failed to update connector config: {str(e)}")
            return {
                "success": False,
                "connector": connector_name,
                "error": str(e),
            }
    
    def test_connection(self, connector_name: str) -> Dict[str, Any]:
        """
        Test connector connection.
        
        Args:
            connector_name: Connector name or ID
        
        Returns:
            Connection test result
        """
        try:
            endpoint = f"{self.api_url}/api/connectors/{connector_name}/test"
            
            response = requests.post(
                endpoint,
                headers=self._get_headers(),
                timeout=30,
            )
            
            if response.status_code != 200:
                raise SailPointException(f"API error: {response.text}")
            
            data = response.json()
            
            return {
                "success": data.get("status") == "success",
                "connector": connector_name,
                "status": data.get("status"),
                "message": data.get("message"),
                "details": data.get("details", {}),
            }
        
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return {
                "success": False,
                "connector": connector_name,
                "error": str(e),
            }


class SailPointHealthMonitor:
    """Monitors SailPoint connector health continuously."""
    
    def __init__(self, connector: SailPointConnector, check_interval_seconds: int = 300):
        """
        Initialize health monitor.
        
        Args:
            connector: SailPointConnector instance
            check_interval_seconds: Check interval in seconds
        """
        self.connector = connector
        self.check_interval = check_interval_seconds
        self.last_check = None
        self.last_statuses = {}
        
        logger.info(f"SailPoint Health Monitor initialized with {check_interval_seconds}s interval")
    
    def check_health(self) -> Dict[str, Any]:
        """
        Check health of all connectors.
        
        Returns:
            Health status summary
        """
        statuses = self.connector.get_all_connectors_status()
        unhealthy = [s for s in statuses if not s.get("healthy")]
        
        self.last_check = datetime.utcnow()
        self.last_statuses = {s["id"]: s for s in statuses}
        
        return {
            "timestamp": self.last_check.isoformat(),
            "total_connectors": len(statuses),
            "healthy_connectors": len(statuses) - len(unhealthy),
            "unhealthy_connectors": len(unhealthy),
            "unhealthy_details": unhealthy,
        }
