"""
Basic usage examples for the IAM Incident Response Playbook
"""

from iam_incident_response import IncidentResponseEngine, SailPointConnector
from iam_incident_response.core.classifier import IncidentClassifier


def example_1_create_and_manage_incident():
    """Example 1: Create and manage an incident"""
    print("=" * 60)
    print("Example 1: Create and Manage an Incident")
    print("=" * 60)
    
    # Initialize engine
    engine = IncidentResponseEngine()
    
    # Create an incident
    incident = engine.create_incident(
        connector_id="active_directory",
        error_message="Connection timeout after 30 seconds",
        title="Active Directory Connector Down",
        description="AD connector failed to connect to domain controller"
    )
    
    print(f"Created Incident: {incident.id}")
    print(f"Severity: {incident.severity.value}")
    print(f"Status: {incident.status.value}")
    print()


def example_2_classify_incidents():
    """Example 2: Classify incidents"""
    print("=" * 60)
    print("Example 2: Classify Incidents")
    print("=" * 60)
    
    classifier = IncidentClassifier()
    
    test_cases = [
        ("active_directory", "Connection timeout"),
        ("okta", "Invalid credentials"),
        ("ldap", "Permission denied for target system"),
    ]
    
    for connector, error in test_cases:
        result = classifier.classify(
            connector_id=connector,
            error_message=error
        )
        
        print(f"\nConnector: {connector}")
        print(f"Error: {error}")
        print(f"Type: {result['type']}")
        print(f"Severity: {result['severity']}")
        print(f"Suggested Action: {result['suggested_action']}")


def example_3_check_sailpoint_status():
    """Example 3: Check SailPoint connector status"""
    print("=" * 60)
    print("Example 3: Check SailPoint Connector Status")
    print("=" * 60)
    
    # Initialize SailPoint connector
    # Note: Requires proper credentials in environment
    sailpoint = SailPointConnector(
        api_url="https://your-instance.api.identitynow.com",
        client_id="YOUR_CLIENT_ID",
        client_secret="YOUR_CLIENT_SECRET"
    )
    
    # Get connector status
    try:
        status = sailpoint.get_connector_status("active_directory")
        
        print(f"Connector: {status['id']}")
        print(f"Healthy: {'✓' if status['healthy'] else '✗'}")
        print(f"Status: {status['status']}")
        
        if status.get('last_sync'):
            print(f"Last Sync: {status['last_sync']}")
        
        if status.get('error'):
            print(f"Error: {status['error']}")
    
    except Exception as e:
        print(f"Error checking connector status: {str(e)}")
        print("(This is expected if SailPoint credentials are not configured)")


def example_4_execute_remediation():
    """Example 4: Execute remediation"""
    print("=" * 60)
    print("Example 4: Execute Remediation")
    print("=" * 60)
    
    engine = IncidentResponseEngine()
    
    # Create an incident
    incident = engine.create_incident(
        connector_id="okta",
        error_message="Sync failure - permission denied"
    )
    
    print(f"Created Incident: {incident.id}\n")
    
    # Execute remediation
    print("Executing remediation steps...")
    result = engine.execute_remediation(incident, auto_execute=True)
    
    print(f"\nRemediation Result:")
    print(f"Success: {result['success']}")
    print(f"Message: {result['message']}")
    print(f"Steps Executed: {result['executed_steps']}")
    print(f"Steps Failed: {result['failed_steps']}")
    
    print("\nStep Details:")
    for step in result['steps']:
        status_icon = '✓' if step['status'] == 'completed' else '✗'
        print(f"  {status_icon} {step['name']}: {step['status']}")


def example_5_list_and_filter_incidents():
    """Example 5: List and filter incidents"""
    print("=" * 60)
    print("Example 5: List and Filter Incidents")
    print("=" * 60)
    
    engine = IncidentResponseEngine()
    
    # Create multiple incidents
    for i in range(3):
        engine.create_incident(
            connector_id="active_directory",
            error_message=f"Test error {i+1}"
        )
    
    # List all incidents
    all_incidents = engine.list_incidents()
    print(f"Total Incidents: {len(all_incidents)}\n")
    
    # List with filters
    ad_incidents = engine.list_incidents(connector_id="active_directory")
    print(f"Active Directory Incidents: {len(ad_incidents)}")
    
    for incident in ad_incidents:
        print(f"  - {incident.id}: {incident.title}")


def example_6_update_incident_status():
    """Example 6: Update incident status"""
    print("=" * 60)
    print("Example 6: Update Incident Status")
    print("=" * 60)
    
    from iam_incident_response.core.engine import IncidentStatus
    
    engine = IncidentResponseEngine()
    
    # Create incident
    incident = engine.create_incident(
        connector_id="okta",
        error_message="Test error"
    )
    
    print(f"Initial Status: {incident.status.value}")
    
    # Update to IN_PROGRESS
    incident = engine.update_incident_status(
        incident.id,
        IncidentStatus.IN_PROGRESS,
        "Starting automated remediation"
    )
    
    print(f"Updated Status: {incident.status.value}\n")
    
    # Close incident
    incident = engine.close_incident(
        incident.id,
        "Issue resolved after remediation"
    )
    
    print(f"Final Status: {incident.status.value}")


def example_7_get_metrics():
    """Example 7: Get metrics and statistics"""
    print("=" * 60)
    print("Example 7: Get Metrics and Statistics")
    print("=" * 60)
    
    engine = IncidentResponseEngine()
    
    # Create some incidents
    for i in range(5):
        engine.create_incident(
            connector_id="active_directory",
            error_message=f"Test error {i}"
        )
    
    # Get metrics
    metrics = engine.get_metrics()
    
    print("Incident Metrics:")
    print(f"  Total: {metrics['total_incidents']}")
    print(f"  Open: {metrics['open_incidents']}")
    print(f"  Resolved: {metrics['resolved_incidents']}")
    print(f"  Escalated: {metrics['escalated_incidents']}\n")
    
    print("By Severity:")
    print(f"  P1: {metrics['p1_incidents']}")
    print(f"  P2: {metrics['p2_incidents']}")
    print(f"  P3: {metrics['p3_incidents']}")
    print(f"  P4: {metrics['p4_incidents']}\n")
    
    print("Performance:")
    print(f"  Avg MTTR: {metrics['avg_mttr_minutes']} minutes")
    print(f"  Resolution Rate: {metrics['resolution_rate']}%")


def example_8_audit_trail():
    """Example 8: View audit trail"""
    print("=" * 60)
    print("Example 8: View Audit Trail")
    print("=" * 60)
    
    from iam_incident_response.core.engine import IncidentStatus
    
    engine = IncidentResponseEngine()
    
    # Create and update incident
    incident = engine.create_incident(
        connector_id="okta",
        error_message="Test error"
    )
    
    engine.update_incident_status(
        incident.id,
        IncidentStatus.IN_PROGRESS,
        "Starting remediation"
    )
    
    # Get incident to view audit trail
    incident = engine.get_incident(incident.id)
    
    print(f"Incident: {incident.id}\n")
    print("Audit Trail:")
    
    for entry in incident.audit_trail:
        print(f"\n  Time: {entry['timestamp']}")
        print(f"  Action: {entry['action']}")
        print(f"  Details: {entry['details']}")
        print(f"  User: {entry['user']}")


if __name__ == "__main__":
    # Run examples
    print("\n" + "=" * 60)
    print("IAM Incident Response Playbook - Usage Examples")
    print("=" * 60 + "\n")
    
    example_1_create_and_manage_incident()
    print("\n")
    
    example_2_classify_incidents()
    print("\n")
    
    example_3_check_sailpoint_status()
    print("\n")
    
    example_4_execute_remediation()
    print("\n")
    
    example_5_list_and_filter_incidents()
    print("\n")
    
    example_6_update_incident_status()
    print("\n")
    
    example_7_get_metrics()
    print("\n")
    
    example_8_audit_trail()
    
    print("\n" + "=" * 60)
    print("Examples completed!")
    print("=" * 60 + "\n")
