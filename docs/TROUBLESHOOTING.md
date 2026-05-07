# Troubleshooting Guide

## Common Issues and Solutions

### 1. Authentication Issues

#### Problem: "Authentication failed: Invalid credentials"

**Causes:**
- Incorrect SailPoint API URL
- Invalid client ID or secret
- Expired credentials
- Insufficient permissions

**Solutions:**
```bash
# Verify credentials in .env file
cat .env | grep SAILPOINT

# Check SailPoint API URL format
# Should be: https://your-instance.api.identitynow.com

# Verify credentials with curl
curl -X POST https://your-instance.api.identitynow.com/oauth/authorize \
  -u client_id:client_secret \
  -d "grant_type=client_credentials"

# Check IdentityNow for permission issues
# Login to IdentityNow > Settings > API Management
```

#### Solution:
1. Verify credentials in `.env`
2. Ensure SailPoint instance URL is correct
3. Check IdentityNow admin panel for API permissions
4. Regenerate credentials if necessary

---

### 2. Connector Status Issues

#### Problem: "Connector not found" or empty connector list

**Causes:**
- Connector doesn't exist in SailPoint
- Incorrect connector name/ID
- Network connectivity issues
- API token expired

**Solutions:**
```bash
# Test connectivity
python -m iam_incident_response.cli connector list_all

# Check individual connector
python -m iam_incident_response.cli connector status active_directory

# View SailPoint logs
python -m iam_incident_response.cli connector logs active_directory --hours=1
```

#### Solution:
1. Verify connector name in SailPoint
2. Check network connectivity to SailPoint API
3. Check API token expiration and refresh
4. Review IdentityNow connector configuration

---

### 3. Database Issues

#### Problem: "Database connection failed"

**Causes:**
- PostgreSQL not running
- Incorrect database credentials
- Database doesn't exist
- Connection timeout

**Solutions:**
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Test database connection
psql -h localhost -U postgres -d iam_incidents

# Check database exists
psql -l | grep iam_incidents

# Create database if missing
createdb -U postgres iam_incidents
```

#### Solution:
1. Start PostgreSQL service
2. Verify database credentials in `.env`
3. Create database if it doesn't exist
4. Check firewall rules for database access

---

### 4. Redis Connection Issues

#### Problem: "Redis connection refused"

**Causes:**
- Redis server not running
- Incorrect host/port
- Network issues
- Authentication required

**Solutions:**
```bash
# Check Redis status
redis-cli ping

# Verify Redis is running
sudo systemctl status redis-server

# Test connection
redis-cli -h localhost -p 6379 ping

# Check Redis configuration
cat /etc/redis/redis.conf | grep bind
```

#### Solution:
1. Start Redis service
2. Verify host and port in `.env`
3. Check network connectivity
4. If authentication is enabled, add password to `.env`

---

### 5. Incident Creation Issues

#### Problem: "Failed to create incident"

**Causes:**
- Database connection error
- Invalid connector ID
- Missing required fields
- Classifier error

**Solutions:**
```bash
# Check database connection
python -c "from iam_incident_response.database import db; db.test_connection()"

# Test classifier
python -c "
from iam_incident_response.core.classifier import IncidentClassifier
c = IncidentClassifier()
print(c.classify('test', 'Connection timeout'))
"

# Check logs
tail -f logs/incidents/*.log
```

#### Solution:
1. Verify database connectivity
2. Check connector ID is valid
3. Review error message in logs
4. Ensure all required fields are provided

---

### 6. Remediation Failures

#### Problem: "Remediation failed at step X"

**Causes:**
- SailPoint API error
- Insufficient permissions
- Connector not responding
- Step timeout exceeded

**Solutions:**
```bash
# Check connector health before remediation
python -m iam_incident_response.cli connector status <connector_id>

# Test connector connection
python -m iam_incident_response.cli connector test_connection <connector_id>

# Check SailPoint logs for errors
python -m iam_incident_response.cli connector logs <connector_id>

# Increase timeout in config if needed
# config/settings.py: REMEDIATION_TIMEOUT = 600  # 10 minutes
```

#### Solution:
1. Verify connector health
2. Check SailPoint API logs
3. Verify connector credentials
4. Increase timeout if needed
5. Check network connectivity

---

### 7. Slack Notification Issues

#### Problem: "Slack webhook failed" or no notifications received

**Causes:**
- Invalid webhook URL
- Slack workspace issues
- Network connectivity
- Message format error

**Solutions:**
```bash
# Test webhook URL
curl -X POST -H 'Content-type: application/json' \
  --data '{"text":"Test message"}' \
  YOUR_WEBHOOK_URL

# Check webhook in .env
cat .env | grep SLACK

# Verify channel exists and bot has access
```

#### Solution:
1. Verify webhook URL in `.env`
2. Test webhook with curl
3. Check Slack workspace settings
4. Ensure bot has permissions for target channel
5. Regenerate webhook if necessary

---

### 8. API Server Issues

#### Problem: "API server won't start" or "Port already in use"

**Causes:**
- Port already bound to another service
- Permission issues
- Configuration error
- Python environment issue

**Solutions:**
```bash
# Check if port is in use
lsof -i :8000

# Kill process using port
kill -9 <PID>

# Use different port
python -m iam_incident_response.api --port=8001

# Check virtual environment
which python
```

#### Solution:
1. Use different port if 8000 is in use
2. Check/fix Python environment
3. Verify all dependencies are installed
4. Check firewall rules

---

### 9. CLI Commands Not Working

#### Problem: "Command not found" or "No module named"

**Causes:**
- Package not installed
- Virtual environment not activated
- PYTHONPATH not set
- Import error

**Solutions:**
```bash
# Activate virtual environment
source venv/bin/activate

# Reinstall package
pip install -e .

# Check installed packages
pip list | grep iam

# Test import
python -c "from iam_incident_response import IncidentResponseEngine"
```

#### Solution:
1. Activate virtual environment
2. Reinstall package: `pip install -e .`
3. Check Python path: `echo $PYTHONPATH`
4. Review error message for missing dependencies

---

### 10. Performance Issues

#### Problem: Slow incident creation or remediation execution

**Causes:**
- Database performance
- Network latency
- SailPoint API slowness
- Resource constraints

**Solutions:**
```bash
# Check database performance
psql -d iam_incidents -c "ANALYZE;"

# Monitor system resources
top
free -m
df -h

# Check network latency
ping api.identitynow.com

# Review logs for timing
grep "duration" logs/incidents/*.log
```

#### Solution:
1. Optimize database (add indexes, analyze)
2. Check SailPoint API performance
3. Monitor network latency
4. Scale resources (CPU, RAM, connections)
5. Enable caching if available

---

## Debug Mode

### Enable Debug Logging

```bash
# Set environment variable
export LOG_LEVEL=DEBUG

# Or in .env
LOG_LEVEL=DEBUG

# Run with debug
python -m iam_incident_response.cli --debug <command>
```

### View Detailed Logs

```bash
# Follow real-time logs
tail -f logs/incidents/*.log

# Search logs
grep "ERROR" logs/incidents/*.log

# Filter by incident ID
grep "INC-XXXXX" logs/incidents/*.log

# Get last N lines
tail -100 logs/incidents/app.log
```

---

## Health Check

### Run System Health Check

```bash
# CLI health check
python -m iam_incident_response.cli health

# API health endpoint
curl http://localhost:8000/api/v1/health

# Check specific components
python -c "
from iam_incident_response.core.engine import IncidentResponseEngine
engine = IncidentResponseEngine()
print('Engine: OK')
"
```

---

## Getting Help

### Collect Diagnostic Information

```bash
# Gather system info
uname -a
python --version
pip freeze

# Collect error logs
tar -czf diagnostics.tar.gz logs/

# Copy configuration (without secrets)
cat .env | grep -v SECRET > env_debug.txt

# Test connectivity
python -m iam_incident_response.cli connector test_connection active_directory
```

### Report Issue

When reporting issues, include:
1. Error message and stack trace
2. Steps to reproduce
3. System information
4. Configuration (without credentials)
5. Recent logs
6. SailPoint version/instance type

---

## Emergency Procedures

### If All Monitoring Fails

1. **Check connectivity first:**
   ```bash
   ping 8.8.8.8
   ping your-sailpoint-instance.com
   ```

2. **Restart services:**
   ```bash
   sudo systemctl restart postgresql
   sudo systemctl restart redis-server
   python -m iam_incident_response.api
   ```

3. **Check logs:**
   ```bash
   journalctl -u postgresql -n 50
   journalctl -u redis-server -n 50
   tail -100 logs/incidents/app.log
   ```

4. **Manual incident creation:**
   ```bash
   python -m iam_incident_response.cli incident create \
     --connector=critical_system \
     --severity=P1
   ```

5. **Contact support:**
   - Include diagnostics from above
   - Current system status
   - Incident details
   - Recent configuration changes

---

## Prevention

### Regular Maintenance

- **Daily:** Monitor logs for errors
- **Weekly:** Check disk space, database size
- **Monthly:** Review performance metrics
- **Quarterly:** Update dependencies, security patches

### Best Practices

- Keep `.env` backed up securely
- Monitor SailPoint API quotas
- Test failover procedures
- Keep documentation updated
- Review audit logs regularly
