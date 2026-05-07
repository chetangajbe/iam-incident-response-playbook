"""
Monitoring and Alerting Module

Provides continuous monitoring, alerting, and metrics collection for incidents.
"""

import logging
from typing import Dict, Any, List, Callable, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from enum import Enum

from ..utils.logger import get_logger

logger = get_logger(__name__)


class AlertSeverity(str, Enum):
    """Alert severity levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class Alert:
    """Represents an alert"""
    
    def __init__(
        self,
        alert_id: str,
        title: str,
        description: str,
        severity: AlertSeverity,
        source: str,
        metadata: Dict[str, Any] = None,
    ):
        """
        Initialize alert.
        
        Args:
            alert_id: Unique alert ID
            title: Alert title
            description: Alert description
            severity: Alert severity level
            source: Alert source system
            metadata: Additional metadata
        """
        self.alert_id = alert_id
        self.title = title
        self.description = description
        self.severity = severity
        self.source = source
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.acknowledged = False
        self.acknowledged_at = None
        self.acknowledged_by = None
    
    def acknowledge(self, user: str = "system") -> None:
        """Acknowledge the alert"""
        self.acknowledged = True
        self.acknowledged_at = datetime.utcnow()
        self.acknowledged_by = user
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "alert_id": self.alert_id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity.value,
            "source": self.source,
            "created_at": self.created_at.isoformat(),
            "acknowledged": self.acknowledged,
            "metadata": self.metadata,
        }


class HealthMonitor:
    """Monitors system health and generates alerts"""
    
    def __init__(self, check_interval_seconds: int = 300):
        """
        Initialize health monitor.
        
        Args:
            check_interval_seconds: Interval between health checks
        """
        self.check_interval = check_interval_seconds
        self.last_check = None
        self.health_checks: Dict[str, Callable] = {}
        self.health_status: Dict[str, bool] = {}
        self.alerts: List[Alert] = []
        
        logger.info(f"Health Monitor initialized with {check_interval_seconds}s interval")
    
    def register_health_check(self, name: str, check_func: Callable) -> None:
        """Register a health check function"""
        self.health_checks[name] = check_func
        logger.debug(f"Health check '{name}' registered")
    
    def run_health_check(self) -> Dict[str, Any]:
        """
        Run all health checks.
        
        Returns:
            Health status report
        """
        self.last_check = datetime.utcnow()
        unhealthy = []
        
        for check_name, check_func in self.health_checks.items():
            try:
                is_healthy = check_func()
                self.health_status[check_name] = is_healthy
                
                if not is_healthy:
                    unhealthy.append(check_name)
            
            except Exception as e:
                logger.error(f"Health check '{check_name}' failed: {str(e)}")
                self.health_status[check_name] = False
                unhealthy.append(check_name)
        
        # Generate alerts for unhealthy components
        for component in unhealthy:
            self._create_alert(
                title=f"{component} Health Check Failed",
                description=f"Component '{component}' failed health check",
                severity=AlertSeverity.HIGH,
                source="health_monitor",
                metadata={"component": component},
            )
        
        return {
            "timestamp": self.last_check.isoformat(),
            "total_checks": len(self.health_checks),
            "healthy": len(self.health_status) - len(unhealthy),
            "unhealthy": len(unhealthy),
            "status": {k: v for k, v in self.health_status.items()},
            "unhealthy_components": unhealthy,
        }
    
    def _create_alert(
        self,
        title: str,
        description: str,
        severity: AlertSeverity,
        source: str,
        metadata: Dict[str, Any] = None,
    ) -> Alert:
        """Create and register an alert"""
        alert = Alert(
            alert_id=f"ALT-{len(self.alerts):05d}",
            title=title,
            description=description,
            severity=severity,
            source=source,
            metadata=metadata,
        )
        self.alerts.append(alert)
        logger.warning(f"Alert created: {alert.alert_id} - {title}")
        return alert


class MetricsCollector:
    """Collects and aggregates metrics"""
    
    def __init__(self):
        """Initialize metrics collector"""
        self.metrics: Dict[str, List[float]] = defaultdict(list)
        self.timestamps: Dict[str, List[datetime]] = defaultdict(list)
        logger.info("Metrics Collector initialized")
    
    def record_metric(self, metric_name: str, value: float) -> None:
        """Record a metric value"""
        self.metrics[metric_name].append(value)
        self.timestamps[metric_name].append(datetime.utcnow())
    
    def get_metric_stats(self, metric_name: str, minutes: int = 60) -> Dict[str, Any]:
        """
        Get statistics for a metric.
        
        Args:
            metric_name: Name of the metric
            minutes: Number of minutes to look back
        
        Returns:
            Metric statistics
        """
        if metric_name not in self.metrics:
            return {"error": f"Metric '{metric_name}' not found"}
        
        # Filter by time window
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        values = [
            v for v, t in zip(self.metrics[metric_name], self.timestamps[metric_name])
            if t >= cutoff
        ]
        
        if not values:
            return {"count": 0, "values": []}
        
        return {
            "metric_name": metric_name,
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "latest": values[-1],
            "time_window_minutes": minutes,
        }
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all metrics"""
        return {
            name: self.get_metric_stats(name)
            for name in self.metrics.keys()
        }


class SLAMonitor:
    """Monitors Service Level Agreements (SLAs)"""
    
    def __init__(self):
        """Initialize SLA monitor"""
        self.sla_definitions: Dict[str, Dict[str, Any]] = {
            "P1": {"response_minutes": 15, "resolution_minutes": 120},
            "P2": {"response_minutes": 30, "resolution_minutes": 480},
            "P3": {"response_minutes": 60, "resolution_minutes": 1440},
            "P4": {"response_minutes": 480, "resolution_minutes": 2880},
        }
        self.sla_violations: List[Dict[str, Any]] = []
        logger.info("SLA Monitor initialized")
    
    def check_sla(
        self,
        incident_id: str,
        severity: str,
        created_at: datetime,
        resolved_at: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Check SLA compliance for an incident.
        
        Args:
            incident_id: Incident ID
            severity: Severity level (P1-P4)
            created_at: Creation timestamp
            resolved_at: Resolution timestamp (if resolved)
        
        Returns:
            SLA status
        """
        sla_def = self.sla_definitions.get(severity, {})
        if not sla_def:
            return {"error": f"Unknown severity: {severity}"}
        
        now = datetime.utcnow()
        response_time = (now - created_at).total_seconds() / 60
        
        # Check response SLA
        response_breached = response_time > sla_def["response_minutes"]
        
        # Check resolution SLA if resolved
        resolution_breached = False
        resolution_time = None
        if resolved_at:
            resolution_time = (resolved_at - created_at).total_seconds() / 60
            resolution_breached = resolution_time > sla_def["resolution_minutes"]
        
        result = {
            "incident_id": incident_id,
            "severity": severity,
            "response_sla_minutes": sla_def["response_minutes"],
            "response_time_minutes": round(response_time, 2),
            "response_breached": response_breached,
            "resolution_sla_minutes": sla_def["resolution_minutes"],
            "resolution_time_minutes": resolution_time,
            "resolution_breached": resolution_breached,
            "compliant": not (response_breached or resolution_breached),
        }
        
        # Track violation
        if response_breached or resolution_breached:
            self.sla_violations.append(result)
            logger.warning(f"SLA violation: {incident_id}")
        
        return result
    
    def get_sla_report(self) -> Dict[str, Any]:
        """Get SLA compliance report"""
        total_violations = len(self.sla_violations)
        by_severity = defaultdict(int)
        
        for violation in self.sla_violations:
            by_severity[violation["severity"]] += 1
        
        return {
            "total_violations": total_violations,
            "by_severity": dict(by_severity),
            "violations": self.sla_violations[-100:],  # Last 100
        }


class EventStream:
    """Event stream for real-time incident tracking"""
    
    def __init__(self, max_events: int = 10000):
        """
        Initialize event stream.
        
        Args:
            max_events: Maximum events to keep in memory
        """
        self.events: List[Dict[str, Any]] = []
        self.max_events = max_events
        self.subscribers: List[Callable] = []
        logger.info(f"Event Stream initialized with {max_events} max events")
    
    def publish_event(
        self,
        event_type: str,
        source: str,
        data: Dict[str, Any],
        severity: str = "INFO",
    ) -> None:
        """Publish an event"""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": event_type,
            "source": source,
            "severity": severity,
            "data": data,
        }
        
        self.events.append(event)
        
        # Trim old events
        if len(self.events) > self.max_events:
            self.events = self.events[-self.max_events:]
        
        # Notify subscribers
        for subscriber in self.subscribers:
            try:
                subscriber(event)
            except Exception as e:
                logger.error(f"Error notifying subscriber: {str(e)}")
        
        logger.debug(f"Event published: {event_type} from {source}")
    
    def subscribe(self, callback: Callable) -> None:
        """Subscribe to events"""
        self.subscribers.append(callback)
        logger.info(f"Subscriber registered (total: {len(self.subscribers)})")
    
    def get_events(
        self,
        event_type: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get events with optional filtering"""
        events = self.events
        
        if event_type:
            events = [e for e in events if e["type"] == event_type]
        
        if source:
            events = [e for e in events if e["source"] == source]
        
        return events[-limit:]
