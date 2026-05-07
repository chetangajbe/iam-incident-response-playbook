# Architecture

## System Overview

The Enterprise IAM Incident Response Playbook is a modular, scalable system designed to automate the detection, classification, and remediation of IAM incidents with minimal human intervention.

```
┌─────────────────────────────────────────────────────────────────┐
│                    Monitoring & Detection Layer                  │
├──────────────────────────────────────────────────────────────────┤
│  SailPoint Health Monitor → Slack/PagerDuty Alerts              │
│  Real-time Connector Status → Event Stream                      │
└──────────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────────┐
│                  Incident Response Engine (Core)                 │
├──────────────────────────────────────────────────────────────────┤
│  1. Incident Creation (ID, timestamp, metadata)                 │
│  2. Classification (Severity P1-P4, Type detection)             │
│  3. Assignment (Team routing, escalation)                       │
│  4. Execution (Runbook automation, validation)                  │
└──────────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────────┐
│                   Execution & Integration Layer                  │
├──────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  SailPoint API  │  │   Slack Bot  │  │  PagerDuty   │       │
│  │  - Connectors   │  │  - Alerts    │  │  - Escalate  │       │
│  │  - Sync         │  │  - Updates   │  │  - Incidents │       │
│  └─────────────────┘  └──────────────┘  └──────────────┘       │
│                                                                  │
│  ┌─────────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   ServiceNow    │  │   Splunk     │  │  PostgreSQL  │       │
│  │  - Tickets      │  │  - Events    │  │  - History   │       │
│  │  - Updates      │  │  - Metrics   │  │  - Audit     │       │
│  └─────────────────┘  └──────────────┘  └──────────────┘       │
└──────────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────────┐
│              User Interface & API Layer                          │
├──────────────────────────────────────────────────────────────────┤
│  REST API (FastAPI) | CLI | Metrics Dashboard | Slack Commands │
└──────────────────────────────────────────────────────────────────┘
```

## Component Architecture

### 1. Incident Response Engine (`core/engine.py`)

**Responsibilities:**
- Incident creation and lifecycle management
- Status tracking and transitions
- Audit trail maintenance
- Metrics and reporting

**Key Classes:**
- `IncidentResponseEngine`: Main orchestrator
- `Incident`: Data model for incidents
- `IncidentStatus`: Status enum (OPEN, IN_PROGRESS, ESCALATED, RESOLVED, CLOSED)
- `IncidentSeverity`: Severity enum (P1, P2, P3, P4)

**Workflow:**
```
User/System
    ↓
Create Incident → Classify → Execute Remediation → Resolve/Escalate → Close
    ↓
Audit Trail (every step logged)
```

### 2. Incident Classifier (`core/classifier.py`)

**Responsibilities:**
- Analyze error messages and patterns
- Determine severity level (P1-P4)
- Classify incident type
- Suggest remediation actions

**Classification Logic:**
```
Error Message
    ↓
Pattern Matching (Critical, High, Medium, Low)
    ↓
Connector Criticality Check
    ↓
Severity Adjustment (upgrade for critical connectors)
    ↓
Final Severity + Type + Suggested Action
```

**Severity Rules:**
- **P1**: Critical patterns + critical connectors
- **P2**: High patterns or critical connectors
- **P3**: Medium patterns or warnings
- **P4**: Low patterns or informational

### 3. Remediation Executor (`core/remediation.py`)

**Responsibilities:**
- Execute remediation steps in sequence
- Validate pre-conditions and post-conditions
- Rollback on failure
- Track execution history

**Step Execution Flow:**
```
Get Remediation Steps
    ↓
For Each Step:
  ├─ Pre-flight Check
  ├─ Execute Action
  ├─ Validate Result
  └─ On Failure: Rollback Previous Steps
    ↓
Generate Report
```

**Built-in Steps:**
1. Health Check
2. Credential Verification
3. Connection Test
4. Sync Trigger
5. Verification

### 4. SailPoint Integration (`integrations/sailpoint.py`)

**Responsibilities:**
- OAuth authentication
- Connector health monitoring
- Sync triggering
- Configuration management
- Log retrieval

**Key Features:**
- Automatic token refresh
- Connection timeout handling
- Error message mapping
- Health monitor background task

**API Endpoints Used:**
```
GET  /api/connectors                          - List all connectors
GET  /api/connectors/{id}/health              - Connector health
POST /api/connectors/{id}/restart             - Restart connector
POST /api/connectors/{id}/sync                - Trigger sync
GET  /api/connectors/{id}/logs                - Retrieve logs
PUT  /api/connectors/{id}/config              - Update config
POST /api/connectors/{id}/test                - Test connection
```

## Data Models

### Incident Model
```python
@dataclass
class Incident:
    id: str                      # INC-XXXXXXXX
    connector_id: str            # Connector name
    severity: IncidentSeverity   # P1-P4
    status: IncidentStatus       # OPEN, IN_PROGRESS, etc.
    title: str                   # Human-readable title
    description: str             # Detailed description
    error_message: str           # Raw error message
    created_at: datetime         # Creation timestamp
    updated_at: datetime         # Last update timestamp
    resolved_at: Optional[datetime]  # Resolution timestamp
    assigned_to: Optional[str]   # Assigned team/person
    tags: List[str]             # Classification tags
    metadata: Dict              # Additional context
    remediation_steps: List[str] # Executed steps
    audit_trail: List[Dict]      # Complete action history
```

### Remediation Step Model
```python
@dataclass
class RemediationStep:
    name: str                    # Step name
    action: str                  # Action type
    description: str             # Step description
    rollback_action: Optional[str]  # Rollback action
    timeout_seconds: int         # Execution timeout
    status: str                  # pending, completed, failed
    result: Dict                 # Execution result
    error: Optional[str]         # Error message if failed
    started_at: datetime         # Execution start
    completed_at: datetime       # Execution end
```

## Integration Points

### 1. Slack Integration
- Real-time incident notifications
- Status updates in channels
- Incident command interface
- Automated escalation alerts

### 2. PagerDuty Integration
- Incident creation for P1/P2
- Automatic escalation policies
- On-call rotation integration
- Incident resolution confirmation

### 3. ServiceNow Integration
- CMDB connector mapping
- Incident ticket creation
- Change management workflow
- SLA tracking

### 4. SIEM Integration (Splunk/ELK)
- Event forwarding
- Log aggregation
- Metrics collection
- Dashboard queries

### 5. Database Integration
- Incident persistence
- Audit log storage
- Historical trending
- Compliance reporting

## Workflow Examples

### Scenario 1: Connector Failure Detection

```
1. SailPoint Health Monitor (every 5 minutes)
   └─> Detects: Active Directory connector offline

2. Incident Response Engine
   ├─> Creates: Incident INC-A1B2C3D4
   ├─> Classifies: P1 (Critical + Critical Connector)
   └─> Suggests: Restart connector, check network

3. Slack Notification
   └─> Posts: P1 incident in #iam-incidents

4. Auto-Remediation (if enabled)
   ├─> Health Check → PASS
   ├─> Credential Verification → PASS
   ├─> Connection Test → PASS
   ├─> Trigger Sync → SUCCESS
   └─> Verification → SUCCESS

5. Incident Resolution
   └─> Status: RESOLVED, closed automatically

6. Audit Trail
   └─> Logs: All steps, timings, who triggered, etc.
```

### Scenario 2: Permission Sync Failure with Escalation

```
1. Error Detected
   └─> "Permission denied for target system"

2. Classification
   ├─> Type: PERMISSION_SYNC_FAILURE
   ├─> Severity: P2
   └─> Suggested Action: Review permissions

3. Remediation Attempt
   ├─> Credential Verification → PASS
   ├─> Connection Test → PASS
   ├─> Sync Trigger → FAIL (Permission error)
   └─> Rollback: Previous config restored

4. Escalation
   ├─> PagerDuty: Create incident
   ├─> ServiceNow: Create ticket
   └─> Slack: Escalation notification

5. Manual Resolution
   ├─> Team investigates permission issue
   ├─> Updates ServiceNow ticket
   └─> Closes incident after confirmation
```

## Performance Characteristics

### Latencies
- Incident Detection: 2-3 minutes (monitoring interval)
- Classification: < 100ms
- Remediation: 2-5 minutes (typical)
- Notification: < 10 seconds
- Full Resolution: 15-30 minutes (P1, automated)

### Throughput
- Concurrent Incidents: 10-100 (configurable)
- Connector Monitoring: 1000+ connectors
- Event Processing: 10,000+ events/minute

### Storage
- Incident History: 90 days (configurable)
- Audit Logs: 1 year (configurable)
- Database Size: ~100MB per 10,000 incidents

## Security Architecture

### Authentication & Authorization
- OAuth 2.0 for SailPoint
- JWT tokens for API
- RBAC for incident access
- Service account isolation

### Data Protection
- TLS 1.2+ for all communications
- Environment variables for secrets
- Vault integration (optional)
- Encrypted credential storage

### Audit & Compliance
- Complete action audit trail
- Immutable event logs
- Compliance report generation
- GDPR/HIPAA ready

### Network Security
- Firewall rules for API access
- IP whitelisting (optional)
- VPN tunnel support
- Network isolation

## Deployment Architectures

### Architecture 1: Single Server
```
┌────────────────────────────┐
│    Application Server      │
├────────────────────────────┤
│  Engine + All Components   │
│  (All integrations inline) │
├────────────────────────────┤
│   Local SQLite Database    │
└────────────────────────────┘
```

### Architecture 2: Distributed
```
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  API Server  │  │ Worker Pool  │  │  Scheduler   │
│  (FastAPI)   │  │  (Celery)    │  │ (Monitoring) │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └─────────────────┴─────────────────┘
                    │
            ┌───────┴────────┐
            │                │
       ┌────▼────┐     ┌────▼────┐
       │ Redis   │     │PostgreSQL│
       └─────────┘     └──────────┘
```

### Architecture 3: Kubernetes
```
┌─────────────────────────────────────────────┐
│            Kubernetes Cluster               │
├─────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ API Pod  │  │ Worker   │  │ Monitor  │  │
│  │          │  │ Pod      │  │ Pod      │  │
│  └──────────┘  └──────────┘  └──────────┘  │
│       │              │             │        │
│       └──────────────┴─────────────┘        │
│              │                              │
│    ┌─────────┴──────────┐                   │
│    │                    │                   │
│  ┌─▼────────┐    ┌─────▼────┐             │
│  │ ConfigMap│    │ Secrets   │             │
│  └──────────┘    └───────────┘             │
│                                             │
│  ┌──────────────────────────────────┐     │
│  │  Persistent Volume (Database)    │     │
│  └──────────────────────────────────┘     │
└─────────────────────────────────────────────┘
```

## Extension Points

The framework is designed to be extended:

### Adding New Incident Types
1. Update `IncidentType` enum in classifier
2. Add pattern detection rules
3. Create remediation steps

### Adding New Integrations
1. Create integration module in `integrations/`
2. Implement base integration interface
3. Add to incident engine workflow

### Custom Remediation Steps
1. Extend `RemediationStep` class
2. Implement custom action logic
3. Add to step repository

### Custom Classification Rules
1. Override `IncidentClassifier.classify()`
2. Add domain-specific logic
3. Integrate with existing patterns

## Monitoring & Observability

### Key Metrics
- MTTR (Mean Time to Resolution)
- MTTD (Mean Time to Detection)
- Success Rate %
- Incident Volume
- SLA Compliance %

### Logging Strategy
- JSON structured logs
- Log aggregation to SIEM
- Real-time alerting
- Historical trend analysis

### Health Checks
- API endpoint: `/health`
- SailPoint connectivity: every 5 minutes
- Database connectivity: every minute
- Redis connectivity: on demand
