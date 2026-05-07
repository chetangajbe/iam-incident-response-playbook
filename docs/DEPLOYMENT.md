# Deployment Guide

## Overview

This guide covers multiple deployment options for the Enterprise IAM Incident Response Playbook:
1. Local Development
2. Docker / Docker Compose
3. Kubernetes
4. Cloud Platforms (AWS, GCP, Azure)

---

## 1. Local Development Deployment

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Redis 5+
- Git

### Setup Steps

```bash
# Clone repository
git clone https://github.com/your-org/iam-incident-response-playbook.git
cd iam-incident-response-playbook

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Initialize database
python scripts/init_db.py

# Run tests
pytest tests/ -v

# Start application
python -m iam_incident_response.api --port=8000
```

### Verify Installation
```bash
# Check health
curl http://localhost:8000/health

# Run CLI
python -m iam_incident_response.cli health

# View logs
tail -f logs/incidents/app.log
```

---

## 2. Docker Deployment

### Development Environment

```bash
# Start containers
docker-compose up -d

# View logs
docker-compose logs -f api

# Run tests
docker-compose exec api pytest tests/ -v

# Access API
curl http://localhost:8000/health

# Stop containers
docker-compose down
```

### Production Environment

```bash
# Build image
docker build -t iam-incident-response:latest .

# Tag for registry
docker tag iam-incident-response:latest your-registry/iam-incident-response:latest

# Push to registry
docker push your-registry/iam-incident-response:latest

# Run with docker-compose.prod.yml
docker-compose -f docker-compose.prod.yml up -d

# Monitor
docker-compose -f docker-compose.prod.yml logs -f api
docker stats
```

### Docker Compose Services

**Development** (docker-compose.yml):
- API Server (8000)
- PostgreSQL (5432)
- Redis (6379)

**Production** (docker-compose.prod.yml):
- API Server (8000)
- PostgreSQL (5432)
- Redis (6379)
- Prometheus (9090)
- Grafana (3000)
- Nginx (80/443)

---

## 3. Kubernetes Deployment

### Prerequisites
- kubectl configured
- Kubernetes cluster 1.20+
- Helm 3.x (optional)

### Manual Deployment

```bash
# Create namespace
kubectl create namespace iam-incident-response

# Create secrets
kubectl create secret generic iam-incident-response-secrets \
  --from-literal=sailpoint-api-url=$SAILPOINT_API_URL \
  --from-literal=sailpoint-client-id=$SAILPOINT_CLIENT_ID \
  --from-literal=sailpoint-client-secret=$SAILPOINT_CLIENT_SECRET \
  -n iam-incident-response

# Create ConfigMap
kubectl create configmap iam-incident-response-config \
  --from-literal=db-host=postgres.iam-incident-response.svc.cluster.local \
  --from-literal=db-port=5432 \
  -n iam-incident-response

# Deploy application
kubectl apply -f k8s/deployment.yaml -n iam-incident-response
kubectl apply -f k8s/ingress.yaml -n iam-incident-response

# Verify deployment
kubectl get pods -n iam-incident-response
kubectl logs -f deployment/iam-incident-response-api -n iam-incident-response

# Port forward (for testing)
kubectl port-forward svc/iam-incident-response-api 8000:8000 -n iam-incident-response
```

### Helm Deployment (if using Helm)

```bash
# Add Helm repository
helm repo add iam-incident-response https://charts.example.com

# Install chart
helm install iam-incident-response iam-incident-response/iam-incident-response \
  -f values.yaml \
  -n iam-incident-response \
  --create-namespace

# Upgrade chart
helm upgrade iam-incident-response iam-incident-response/iam-incident-response \
  -f values.yaml \
  -n iam-incident-response

# View status
helm status iam-incident-response -n iam-incident-response
```

### Kubernetes Configuration Files

- **deployment.yaml** - API deployment with 3 replicas, HPA, resource limits
- **ingress.yaml** - Ingress, service, network policies, monitoring
- **secrets.yaml** - Encrypted secrets management
- **configmap.yaml** - Configuration management

---

## 4. Cloud Platform Deployment

### AWS (Elastic Beanstalk)

```bash
# Install EB CLI
pip install awsebcli

# Initialize EB application
eb init -p python-3.11 iam-incident-response

# Configure environment
eb setenv \
  SAILPOINT_API_URL=$SAILPOINT_API_URL \
  SAILPOINT_CLIENT_ID=$SAILPOINT_CLIENT_ID \
  SAILPOINT_CLIENT_SECRET=$SAILPOINT_CLIENT_SECRET

# Deploy
eb create iam-incident-response-env
eb deploy

# Monitor
eb logs
eb status
```

### AWS (ECS on Fargate)

```bash
# Create ECR repository
aws ecr create-repository --repository-name iam-incident-response

# Build and push image
docker build -t iam-incident-response:latest .
docker tag iam-incident-response:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/iam-incident-response:latest
aws ecr get-login-password | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/iam-incident-response:latest

# Create ECS task definition
aws ecs register-task-definition --cli-input-json file://ecs-task-definition.json

# Create ECS service
aws ecs create-service --cluster iam-cluster --service-name iam-incident-response \
  --task-definition iam-incident-response:1 --desired-count 3
```

### Google Cloud Run

```bash
# Build and push to Container Registry
gcloud builds submit --tag gcr.io/$PROJECT_ID/iam-incident-response

# Deploy to Cloud Run
gcloud run deploy iam-incident-response \
  --image gcr.io/$PROJECT_ID/iam-incident-response \
  --platform managed \
  --region us-central1 \
  --set-env-vars ENVIRONMENT=production

# View logs
gcloud run logs read iam-incident-response --limit 50
```

### Azure (App Service)

```bash
# Create resource group
az group create --name iam-rg --location eastus

# Create App Service plan
az appservice plan create --name iam-plan --resource-group iam-rg --sku B2

# Create web app
az webapp create --resource-group iam-rg --plan iam-plan --name iam-incident-response

# Deploy code
az webapp deployment source config-zip --resource-group iam-rg \
  --name iam-incident-response --src build.zip

# View logs
az webapp log tail --resource-group iam-rg --name iam-incident-response
```

---

## 5. Post-Deployment Configuration

### Database Setup

```bash
# Connect to PostgreSQL
psql -h localhost -U postgres -d iam_incidents

# Run migrations
psql -h localhost -U postgres -d iam_incidents -f scripts/schema.sql

# Create backup
pg_dump -h localhost -U postgres iam_incidents > backup.sql
```

### SSL/TLS Configuration

```bash
# Generate self-signed certificate (development)
openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365

# Using Let's Encrypt (production)
certbot certonly --standalone -d iam-incident-response.example.com
```

### Monitoring Setup

```bash
# Start Prometheus
docker run -d --name prometheus -p 9090:9090 \
  -v $(pwd)/prometheus.yml:/etc/prometheus/prometheus.yml \
  prom/prometheus

# Start Grafana
docker run -d --name grafana -p 3000:3000 \
  -e GF_SECURITY_ADMIN_PASSWORD=admin \
  grafana/grafana

# Access at http://localhost:3000
```

---

## 6. Health Checks & Verification

### API Health Check

```bash
# HTTP health endpoint
curl http://localhost:8000/health

# Should return:
# {
#   "status": "healthy",
#   "components": {
#     "api": "healthy",
#     "database": "healthy",
#     "sailpoint": "healthy"
#   }
# }
```

### Database Connectivity

```bash
# Test connection
psql -h localhost -U postgres -d iam_incidents -c "SELECT 1;"

# Check data
psql -h localhost -U postgres -d iam_incidents -c "SELECT COUNT(*) FROM incidents;"
```

### SailPoint Integration

```bash
# Test SailPoint connection
python -m iam_incident_response.cli connector list_all

# Should list all connectors from SailPoint
```

---

## 7. Scaling & Load Balancing

### Horizontal Scaling

```bash
# Docker Compose - scale API servers
docker-compose up -d --scale api=5

# Kubernetes - scale deployments
kubectl scale deployment iam-incident-response-api --replicas=5 -n iam-incident-response

# AWS ECS - update service
aws ecs update-service --cluster iam-cluster --service iam-incident-response --desired-count 5
```

### Load Balancing Configuration

**Nginx** (see nginx/nginx.conf):
- Round-robin load balancing
- Connection pooling
- Gzip compression
- Rate limiting

**Kubernetes**:
- Built-in service load balancing
- Horizontal Pod Autoscaler (HPA)
- Pod Disruption Budgets

---

## 8. Backup & Disaster Recovery

### Database Backups

```bash
# Full backup
pg_dump -h localhost -U postgres iam_incidents > backup_$(date +%Y%m%d).sql

# Restore from backup
psql -h localhost -U postgres iam_incidents < backup_20240101.sql

# Automated backups
0 2 * * * pg_dump -h localhost -U postgres iam_incidents > /backups/backup_$(date +\%Y\%m\%d).sql
```

### Volume Backups

```bash
# Docker volume backup
docker run --rm -v postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/db.tar.gz /data

# Kubernetes PVC backup
kubectl get pvc -n iam-incident-response
kubectl create pvc backup-claim --size=20Gi -n iam-incident-response
```

---

## 9. Troubleshooting Deployment

### Container Won't Start

```bash
# Check logs
docker logs iam-incidents-api

# Check docker-compose
docker-compose logs api

# Verify configuration
docker-compose exec api env | grep SAILPOINT
```

### Database Connection Issues

```bash
# Test connection from container
docker-compose exec api python -c "from iam_incident_response.database import db; db.test_connection()"

# Check network
docker network inspect iam-incident-response_iam-network
```

### Performance Issues

```bash
# Monitor containers
docker stats

# Check logs for slow queries
docker-compose logs api | grep "duration"

# Monitor Prometheus
curl http://localhost:9090/api/v1/query?query=request_duration_seconds
```

---

## 10. Rollback Procedures

### Docker Compose Rollback

```bash
# Pull previous image
docker pull iam-incident-response:1.0.0

# Update service
docker-compose down
docker-compose up -d

# Or use compose override
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d
```

### Kubernetes Rollback

```bash
# Check rollout history
kubectl rollout history deployment/iam-incident-response-api -n iam-incident-response

# Rollback to previous version
kubectl rollout undo deployment/iam-incident-response-api -n iam-incident-response

# Rollback to specific revision
kubectl rollout undo deployment/iam-incident-response-api --to-revision=2 -n iam-incident-response
```

---

## Checklist Before Production

- [ ] Environment variables configured
- [ ] Database migrated and tested
- [ ] SSL/TLS certificates installed
- [ ] Backups configured and tested
- [ ] Monitoring and alerting set up
- [ ] Load balancer configured
- [ ] Health checks passing
- [ ] SailPoint integration verified
- [ ] Slack/PagerDuty integration tested
- [ ] Security policies applied
- [ ] Documentation updated
- [ ] Team trained on procedures

---

## Support & Resources

- **Documentation**: See `/docs` folder
- **Troubleshooting**: See `docs/TROUBLESHOOTING.md`
- **API Reference**: See `docs/API_REFERENCE.md`
- **GitHub Issues**: Report problems on GitHub

---

**Last Updated**: April 22, 2024  
**Version**: 1.0.0
