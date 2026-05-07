# API Reference

## REST API Endpoints

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
All endpoints require a JWT token in the Authorization header:
```
Authorization: Bearer <your_jwt_token>
```

---

## Incident Management

### List Incidents

**Endpoint:** `GET /incidents`

**Query Parameters:**
- `status` (optional): Filter by status (OPEN, IN_PROGRESS, ESCALATED, RESOLVED, CLOSED)
- `severity` (optional): Filter by severity (P1, P2, P3, P4)
- `connector_id` (optional): Filter by connector ID
- `limit` (optional): Number of results (default: 50, max: 500)
- `offset` (optional): Pagination offset (default: 0)

**Example Request:**
```bash
curl -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/incidents?severity=P1&status=OPEN&limit=10"
```

**Response:**
```json
{
  "data": [
    {
      "id": "INC-A1B2C3D4",
      "connector_id": "active_directory",
      "severity": "P1",
      "status": "OPEN",
      "title": "Active Directory Connector Offline",
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:35:00Z",
      "assigned_to": null,
      "tags": ["connector", "critical"]
    }
  ],
  "total": 15,
  "limit": 10,
  "offset": 0
}
```

---

### Get Incident Details

**Endpoint:** `GET /incidents/{incident_id}`

**Path Parameters:**
- `incident_id`: Incident ID (e.g., INC-A1B2C3D4)

**Example Request:**
```bash
curl -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/incidents/INC-A1B2C3D4"
```

**Response:**
```json
{
  "id": "INC-A1B2C3D4",
  "connector_id": "active_directory",
  "severity": "P1",
  "status": "OPEN",
  "title": "Active Directory Connector Offline",
  "description": "Active Directory connector is not responding",
  "error_message": "Connection timeout after 30 seconds",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:35:00Z",
  "resolved_at": null,
  "assigned_to": null,
  "tags": ["connector", "critical"],
  "metadata": {
    "last_sync": "2024-01-15T09:45:00Z",
    "sync_count": 5
  },
  "remediation_steps": [
    "Health Check",
    "Credential Verification"
  ],
  "audit_trail": [
    {
      "timestamp": "2024-01-15T10:30:00Z",
      "action": "created",
      "details": "Incident created",
      "user": "system"
    },
    {
      "timestamp": "2024-01-15T10:31:00Z",
      "action": "remediation_started",
      "details": "Remediation execution started",
      "user": "system"
    }
  ]
}
```

---

### Create Incident

**Endpoint:** `POST /incidents`

**Request Body:**
```json
{
  "connector_id": "active_directory",
  "error_message": "Connection timeout",
  "title": "AD Connector Failure",
  "description": "Active Directory connector is offline",
  "metadata": {
    "source": "health_monitor"
  }
}
```

**Example Request:**
```bash
curl -X POST \
  -H "Authorization: Bearer token" \
  -H "Content-Type: application/json" \
  -d '{
    "connector_id": "okta",
    "error_message": "Invalid credentials",
    "title": "Okta Authentication Failure"
  }' \
  "http://localhost:8000/api/v1/incidents"
```

**Response:**
```json
{
  "id": "INC-X9Y8Z7W6",
  "connector_id": "okta",
  "severity": "P1",
  "status": "OPEN",
  "title": "Okta Authentication Failure",
  "created_at": "2024-01-15T10:45:00Z",
  "updated_at": "2024-01-15T10:45:00Z"
}
```

---

### Update Incident Status

**Endpoint:** `PATCH /incidents/{incident_id}`

**Request Body:**
```json
{
  "status": "RESOLVED",
  "notes": "Connector restarted successfully"
}
```

**Example Request:**
```bash
curl -X PATCH \
  -H "Authorization: Bearer token" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "RESOLVED",
    "notes": "Issue resolved after restart"
  }' \
  "http://localhost:8000/api/v1/incidents/INC-A1B2C3D4"
```

**Response:**
```json
{
  "id": "INC-A1B2C3D4",
  "status": "RESOLVED",
  "resolved_at": "2024-01-15T10:55:00Z",
  "updated_at": "2024-01-15T10:55:00Z"
}
```

---

### Execute Remediation

**Endpoint:** `POST /incidents/{incident_id}/remediate`

**Request Body (optional):**
```json
{
  "auto_execute": true,
  "custom_steps": []
}
```

**Example Request:**
```bash
curl -X POST \
  -H "Authorization: Bearer token" \
  -H "Content-Type: application/json" \
  -d '{
    "auto_execute": true
  }' \
  "http://localhost:8000/api/v1/incidents/INC-A1B2C3D4/remediate"
```

**Response:**
```json
{
  "success": true,
  "incident_id": "INC-A1B2C3D4",
  "message": "Remediation completed successfully",
  "steps": [
    {
      "name": "Health Check",
      "status": "completed",
      "result": {
        "status": "healthy"
      }
    },
    {
      "name": "Sync Trigger",
      "status": "completed",
      "result": {
        "sync_id": "sync-123"
      }
    }
  ],
  "executed_steps": 5,
  "failed_steps": 0
}
```

---

### Escalate Incident

**Endpoint:** `POST /incidents/{incident_id}/escalate`

**Request Body:**
```json
{
  "assigned_to": "soc-team",
  "reason": "Unable to remediate automatically"
}
```

**Example Request:**
```bash
curl -X POST \
  -H "Authorization: Bearer token" \
  -H "Content-Type: application/json" \
  -d '{
    "assigned_to": "soc-team",
    "reason": "Requires manual investigation"
  }' \
  "http://localhost:8000/api/v1/incidents/INC-A1B2C3D4/escalate"
```

**Response:**
```json
{
  "id": "INC-A1B2C3D4",
  "status": "ESCALATED",
  "assigned_to": "soc-team",
  "updated_at": "2024-01-15T10:58:00Z"
}
```

---

### Close Incident

**Endpoint:** `POST /incidents/{incident_id}/close`

**Request Body:**
```json
{
  "resolution": "Connector restarted and verified operational"
}
```

**Example Request:**
```bash
curl -X POST \
  -H "Authorization: Bearer token" \
  -H "Content-Type: application/json" \
  -d '{
    "resolution": "Root cause fixed and verified"
  }' \
  "http://localhost:8000/api/v1/incidents/INC-A1B2C3D4/close"
```

**Response:**
```json
{
  "id": "INC-A1B2C3D4",
  "status": "CLOSED",
  "resolved_at": "2024-01-15T11:00:00Z",
  "updated_at": "2024-01-15T11:00:00Z"
}
```

---

## Connector Management

### Get Connector Status

**Endpoint:** `GET /connectors/{connector_id}/status`

**Example Request:**
```bash
curl -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/connectors/active_directory/status"
```

**Response:**
```json
{
  "id": "active_directory",
  "healthy": true,
  "status": "healthy",
  "last_sync": "2024-01-15T10:35:00Z",
  "details": {
    "accounts_synced": 1245,
    "accounts_failed": 0,
    "sync_duration_minutes": 2.5
  }
}
```

---

### Get All Connectors Status

**Endpoint:** `GET /connectors/status`

**Query Parameters:**
- `healthy_only` (optional): Return only healthy connectors (default: false)

**Example Request:**
```bash
curl -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/connectors/status"
```

**Response:**
```json
{
  "total_connectors": 8,
  "healthy_connectors": 7,
  "unhealthy_connectors": 1,
  "connectors": [
    {
      "id": "active_directory",
      "healthy": true,
      "status": "healthy"
    },
    {
      "id": "okta",
      "healthy": false,
      "status": "error",
      "error": "Connection timeout"
    }
  ]
}
```

---

### Restart Connector

**Endpoint:** `POST /connectors/{connector_id}/restart`

**Example Request:**
```bash
curl -X POST \
  -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/connectors/active_directory/restart"
```

**Response:**
```json
{
  "success": true,
  "connector": "active_directory",
  "message": "Connector restart initiated"
}
```

---

### Test Connector Connection

**Endpoint:** `POST /connectors/{connector_id}/test`

**Example Request:**
```bash
curl -X POST \
  -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/connectors/okta/test"
```

**Response:**
```json
{
  "success": true,
  "connector": "okta",
  "status": "connected",
  "latency_ms": 45,
  "message": "Connection successful"
}
```

---

## Metrics & Reporting

### Get Metrics

**Endpoint:** `GET /metrics`

**Example Request:**
```bash
curl -H "Authorization: Bearer token" \
  "http://localhost:8000/api/v1/metrics"
```

**Response:**
```json
{
  "total_incidents": 145,
  "open_incidents": 3,
  "resolved_incidents": 135,
  "escalated_incidents": 7,
  "p1_incidents": 5,
  "p2_incidents": 28,
  "p3_incidents": 78,
  "p4_incidents": 34,
  "avg_mttr_minutes": 28.5,
  "resolution_rate_percent": 93.1,
  "sla_compliance_percent": 96.2
}
```

---

### Get Health Check

**Endpoint:** `GET /health`

**Example Request:**
```bash
curl "http://localhost:8000/api/v1/health"
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T11:00:00Z",
  "components": {
    "api": "healthy",
    "database": "healthy",
    "sailpoint": "healthy",
    "redis": "healthy"
  }
}
```

---

## Error Responses

All error responses follow this format:

```json
{
  "error": "error_code",
  "message": "Human-readable error message",
  "details": {
    "field": "additional_context"
  }
}
```

### Common Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

### Error Examples

**401 Unauthorized:**
```json
{
  "error": "unauthorized",
  "message": "Invalid or missing authentication token"
}
```

**404 Not Found:**
```json
{
  "error": "not_found",
  "message": "Incident INC-XXXXX not found"
}
```

**400 Bad Request:**
```json
{
  "error": "validation_error",
  "message": "Invalid request parameters",
  "details": {
    "connector_id": "This field is required"
  }
}
```

---

## Rate Limiting

- **Rate Limit:** 1000 requests per minute per API key
- **Limit Headers:** `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`

---

## Webhooks (Optional)

Configure webhooks for incident events:

```json
{
  "url": "https://your-webhook-endpoint.com/incidents",
  "events": ["incident.created", "incident.resolved", "incident.escalated"],
  "headers": {
    "Authorization": "Bearer webhook-secret"
  }
}
```

**Webhook Payload:**
```json
{
  "event": "incident.created",
  "timestamp": "2024-01-15T11:00:00Z",
  "data": {
    "incident_id": "INC-A1B2C3D4",
    "severity": "P1",
    "connector_id": "active_directory"
  }
}
```

---

## SDK Examples

### Python SDK

```python
from iam_incident_response import IncidentResponseEngine

engine = IncidentResponseEngine()

# Create incident
incident = engine.create_incident(
    connector_id="active_directory",
    error_message="Connection timeout"
)

# Execute remediation
result = engine.execute_remediation(incident)

# Get metrics
metrics = engine.get_metrics()
```

### cURL Examples

See specific endpoint sections above for cURL examples.

### JavaScript/Node.js

```javascript
const fetch = require('node-fetch');

const headers = {
  'Authorization': 'Bearer your-token',
  'Content-Type': 'application/json'
};

// List incidents
const response = await fetch(
  'http://localhost:8000/api/v1/incidents?severity=P1',
  { headers }
);

const incidents = await response.json();
```

---

## Pagination

List endpoints support pagination via query parameters:

- `limit`: Number of results (default: 50, max: 500)
- `offset`: Pagination offset (default: 0)

**Example:**
```
GET /incidents?limit=10&offset=20
```

Returns items 20-29.

---

## Sorting

Most list endpoints support sorting via the `sort` query parameter:

- `sort=created_at:asc` - Sort by creation date (ascending)
- `sort=severity:desc` - Sort by severity (descending)

---

## Filtering

Use query parameters to filter results:

```
GET /incidents?severity=P1&status=OPEN&connector_id=active_directory
```
