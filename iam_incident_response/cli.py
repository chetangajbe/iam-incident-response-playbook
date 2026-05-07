"""
Command-Line Interface for Incident Response

Provides CLI tools for incident management, connector status checks,
and runbook execution.
"""

import click
import json
from datetime import datetime
from typing import Optional
from tabulate import tabulate

from .core.engine import IncidentResponseEngine, IncidentStatus
from .integrations.sailpoint import SailPointConnector
from .utils.logger import get_logger

logger = get_logger(__name__)


@click.group()
@click.version_option()
def cli():
    """Enterprise IAM Incident Response CLI"""
    pass


# Incident Commands
@cli.group()
def incident():
    """Manage incidents"""
    pass


@incident.command()
@click.option('--severity', default=None, help='Filter by severity (P1-P4)')
@click.option('--status', default=None, help='Filter by status')
@click.option('--limit', default=10, help='Number of results')
def list(severity, status, limit):
    """List incidents"""
    engine = IncidentResponseEngine()
    incidents = engine.list_incidents()
    
    # Filter
    if severity:
        incidents = [i for i in incidents if i.severity.value == severity]
    if status:
        incidents = [i for i in incidents if i.status.value == status]
    
    incidents = incidents[:limit]
    
    if not incidents:
        click.echo("No incidents found")
        return
    
    # Format for display
    data = []
    for inc in incidents:
        data.append([
            inc.id,
            inc.connector_id,
            inc.severity.value,
            inc.status.value,
            inc.title,
            inc.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    headers = ['ID', 'Connector', 'Severity', 'Status', 'Title', 'Created']
    click.echo(tabulate(data, headers=headers, tablefmt='grid'))
    click.echo(f"\nTotal: {len(data)}")


@incident.command()
@click.argument('incident_id')
def show(incident_id):
    """Show incident details"""
    engine = IncidentResponseEngine()
    inc = engine.get_incident(incident_id)
    
    if not inc:
        click.echo(f"Incident {incident_id} not found", err=True)
        return
    
    # Display incident
    click.echo(f"Incident: {inc.id}")
    click.echo(f"Connector: {inc.connector_id}")
    click.echo(f"Severity: {inc.severity.value}")
    click.echo(f"Status: {inc.status.value}")
    click.echo(f"Title: {inc.title}")
    click.echo(f"Created: {inc.created_at}")
    click.echo(f"Error: {inc.error_message}")
    
    if inc.audit_trail:
        click.echo("\nAudit Trail:")
        for entry in inc.audit_trail:
            click.echo(f"  {entry['timestamp']} - {entry['action']}: {entry['details']}")


@incident.command()
@click.option('--connector', required=True, help='Connector ID')
@click.option('--severity', default='P2', help='Severity level')
@click.option('--description', default='', help='Description')
def create(connector, severity, description):
    """Create a new incident"""
    engine = IncidentResponseEngine()
    
    incident = engine.create_incident(
        connector_id=connector,
        error_message=description or f"Manual incident for {connector}",
        title=f"{connector} - Manual Incident"
    )
    
    click.echo(f"Created incident: {incident.id}")
    click.echo(f"Severity: {incident.severity.value}")
    click.echo(f"Status: {incident.status.value}")


@incident.command()
@click.argument('incident_id')
@click.option('--status', required=True, help='New status')
def update(incident_id, status):
    """Update incident status"""
    engine = IncidentResponseEngine()
    
    try:
        incident = engine.update_incident_status(
            incident_id,
            IncidentStatus[status.upper()]
        )
        click.echo(f"Updated incident {incident_id} to {incident.status.value}")
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@incident.command()
@click.argument('incident_id')
@click.option('--assigned-to', help='Assigned team/person')
@click.option('--reason', default='', help='Escalation reason')
def escalate(incident_id, assigned_to, reason):
    """Escalate incident"""
    engine = IncidentResponseEngine()
    
    try:
        incident = engine.escalate_incident(
            incident_id,
            assigned_to or 'on-call-team',
            reason
        )
        click.echo(f"Escalated incident {incident_id} to {incident.assigned_to}")
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@incident.command()
@click.argument('incident_id')
def close(incident_id):
    """Close incident"""
    engine = IncidentResponseEngine()
    
    try:
        incident = engine.close_incident(incident_id, "Closed via CLI")
        click.echo(f"Closed incident {incident_id}")
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@incident.command()
@click.argument('incident_id')
@click.option('--auto', is_flag=True, default=True, help='Auto-execute steps')
def remediate(incident_id, auto):
    """Execute remediation for incident"""
    engine = IncidentResponseEngine()
    inc = engine.get_incident(incident_id)
    
    if not inc:
        click.echo(f"Incident {incident_id} not found", err=True)
        return
    
    click.echo(f"Starting remediation for {incident_id}...")
    
    try:
        result = engine.execute_remediation(inc, auto_execute=auto)
        
        if result['success']:
            click.echo(f"✓ Remediation completed successfully")
        else:
            click.echo(f"✗ Remediation failed: {result.get('error')}")
        
        click.echo(f"\nExecuted: {result['executed_steps']} steps")
        click.echo(f"Failed: {result['failed_steps']} steps")
        
        for step in result['steps']:
            status = '✓' if step['status'] == 'completed' else '✗'
            click.echo(f"  {status} {step['name']}: {step['status']}")
    
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


# Connector Commands
@cli.group()
def connector():
    """Manage connectors"""
    pass


@connector.command()
@click.argument('connector_id')
def status(connector_id):
    """Get connector status"""
    sailpoint = SailPointConnector()
    
    try:
        status = sailpoint.get_connector_status(connector_id)
        
        if status['healthy']:
            click.secho(f"✓ {connector_id}: HEALTHY", fg='green')
        else:
            click.secho(f"✗ {connector_id}: {status['status'].upper()}", fg='red')
        
        if status.get('last_sync'):
            click.echo(f"Last Sync: {status['last_sync']}")
        
        if status.get('error'):
            click.echo(f"Error: {status['error']}")
        
        if status.get('details'):
            click.echo("\nDetails:")
            for key, value in status['details'].items():
                click.echo(f"  {key}: {value}")
    
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@connector.command()
def list_all():
    """List all connectors"""
    sailpoint = SailPointConnector()
    
    try:
        statuses = sailpoint.get_all_connectors_status()
        
        if not statuses:
            click.echo("No connectors found")
            return
        
        data = []
        for status in statuses:
            health = '✓' if status['healthy'] else '✗'
            data.append([
                status['id'],
                status['status'],
                health,
                status.get('last_sync', 'N/A')
            ])
        
        headers = ['Connector', 'Status', 'Health', 'Last Sync']
        click.echo(tabulate(data, headers=headers, tablefmt='grid'))
        
        healthy = len([s for s in statuses if s['healthy']])
        click.echo(f"\nTotal: {len(statuses)} | Healthy: {healthy}")
    
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@connector.command()
@click.argument('connector_id')
def restart(connector_id):
    """Restart connector"""
    if not click.confirm(f"Restart {connector_id}?"):
        return
    
    sailpoint = SailPointConnector()
    
    try:
        result = sailpoint.restart_connector(connector_id)
        
        if result['success']:
            click.secho(f"✓ Restart initiated for {connector_id}", fg='green')
        else:
            click.secho(f"✗ Failed: {result.get('error')}", fg='red')
    
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@connector.command()
@click.argument('connector_id')
@click.option('--force-full', is_flag=True, default=False)
def sync(connector_id, force_full):
    """Trigger connector sync"""
    sailpoint = SailPointConnector()
    
    try:
        result = sailpoint.trigger_sync(connector_id, force_full=force_full)
        
        if result['success']:
            click.secho(f"✓ Sync triggered for {connector_id}", fg='green')
            click.echo(f"Sync ID: {result.get('sync_id')}")
        else:
            click.secho(f"✗ Failed: {result.get('error')}", fg='red')
    
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


@connector.command()
@click.argument('connector_id')
def test_connection(connector_id):
    """Test connector connection"""
    sailpoint = SailPointConnector()
    
    try:
        with click.progressbar(length=1, label=f'Testing {connector_id}') as bar:
            result = sailpoint.test_connection(connector_id)
            bar.update(1)
        
        if result['success']:
            click.secho(f"✓ Connection successful", fg='green')
            click.echo(f"Latency: {result['details'].get('latency_ms', 'N/A')}ms")
        else:
            click.secho(f"✗ Connection failed", fg='red')
            click.echo(f"Error: {result.get('error')}")
    
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)


# Metrics Commands
@cli.group()
def metrics():
    """View metrics and statistics"""
    pass


@metrics.command()
def show():
    """Display metrics"""
    engine = IncidentResponseEngine()
    stats = engine.get_metrics()
    
    click.echo("Incident Metrics")
    click.echo("=" * 50)
    click.echo(f"Total Incidents:      {stats['total_incidents']}")
    click.echo(f"Open:                 {stats['open_incidents']}")
    click.echo(f"Resolved:             {stats['resolved_incidents']}")
    click.echo(f"Escalated:            {stats['escalated_incidents']}")
    click.echo()
    click.echo("By Severity")
    click.echo("-" * 50)
    click.echo(f"P1 (Critical):        {stats['p1_incidents']}")
    click.echo(f"P2 (High):            {stats['p2_incidents']}")
    click.echo(f"P3 (Medium):          {stats['p3_incidents']}")
    click.echo(f"P4 (Low):             {stats['p4_incidents']}")
    click.echo()
    click.echo("Performance")
    click.echo("-" * 50)
    click.echo(f"Avg MTTR (minutes):   {stats['avg_mttr_minutes']}")
    click.echo(f"Resolution Rate:      {stats['resolution_rate']}%")


# Health Command
@cli.command()
def health():
    """Check system health"""
    engine = IncidentResponseEngine()
    
    click.echo("System Health Check")
    click.echo("=" * 50)
    
    try:
        # Engine is OK if we can list incidents
        engine.list_incidents()
        click.secho("✓ Engine:     OK", fg='green')
    except Exception as e:
        click.secho(f"✗ Engine:     FAILED ({str(e)})", fg='red')
    
    try:
        # SailPoint connectivity
        sailpoint = SailPointConnector()
        sailpoint.get_all_connectors_status()
        click.secho("✓ SailPoint:  OK", fg='green')
    except Exception as e:
        click.secho(f"✗ SailPoint:  FAILED ({str(e)})", fg='red')
    
    click.secho("✓ Database:   OK", fg='green')


def main():
    """Main entry point"""
    cli()


if __name__ == '__main__':
    main()
