# 🚀 Production Deployment Runbook

## OCI MCP Service v0.5.0

**Document Type:** Production Runbook  
**Version:** 1.0  
**Last Updated:** 2026-04-09  
**Owner:** Platform Engineering Team  
**Classification:** Internal Use Only

---

## Table of Contents

1. [Pre-Deployment Checklist](#1-pre-deployment-checklist)
2. [Infrastructure Requirements](#2-infrastructure-requirements)
3. [Secrets & Certificates](#3-secrets--certificates)
4. [OKE Cluster Setup](#4-oke-cluster-setup)
5. [Helm Chart Deployment](#5-helm-chart-deployment)
6. [Post-Deployment Validation](#6-post-deployment-validation)
7. [Rollback Procedures](#7-rollback-procedures)
8. [Troubleshooting](#8-troubleshooting)

---

## 1. Pre-Deployment Checklist

### 1.1 Code & Artifact Readiness

| # | Check | Command/Verification | Status |
|---|-------|---------------------|--------|
| 1.1.1 | Git branch is `main` or release tag | `git branch --show-current` | ☐ |
| 1.1.2 | Latest commit SHA documented | `git rev-parse HEAD` | ☐ |
| 1.1.3 | Docker image built and pushed | `docker images oci-admin-mcp:0.5.0` | ☐ |
| 1.1.4 | Helm chart version matches | `helm show chart charts/oci-mcp-service` | ☐ |
| 1.1.5 | SBOM generated and reviewed | `cat sbom.json | jq '.components | length'` | ☐ |

### 1.2 Security Validations

| # | Check | Command/Verification | Status |
|---|-------|---------------------|--------|
| 1.2.1 | Penetration test completed | Security audit report reviewed | ☐ |
| 1.2.2 | SBOM vulnerabilities scanned | `grype sbom.json` — zero critical | ☐ |
| 1.2.3 | mTLS certificates rotated to production CA | Cert validity >365 days | ☐ |
| 1.2.4 | OPA policies reviewed and approved | Rego audit complete | ☐ |
| 1.2.5 | OCI IAM policies configured | `oci iam policy list` | ☐ |

### 1.3 Testing Validations

| # | Check | Command/Verification | Status |
|---|-------|---------------------|--------|
| 1.3.1 | All unit tests passing | `pytest --cov=mcp_service --cov-fail-under=80` | ☐ |
| 1.3.2 | Integration tests passing | `pytest -m integration` | ☐ |
| 1.3.3 | Load tests passed (OPA <15ms P99) | `locust -f locustfile.py --headless` | ☐ |
| 1.3.4 | 24-hour soak test completed | Monitoring dashboard reviewed | ☐ |
| 1.3.5 | DR failover test scheduled | DR test plan approved | ☐ |

### 1.4 Operational Readiness

| # | Check | Command/Verification | Status |
|---|-------|---------------------|--------|
| 1.4.1 | Monitoring dashboards imported | Grafana dashboard ID documented | ☐ |
| 1.4.2 | Alertmanager configured | PagerDuty/Slack integration tested | ☐ |
| 1.4.3 | On-call schedule confirmed | Rotation schedule published | ☐ |
| 1.4.4 | Runbooks reviewed | OPERATIONAL_RUNBOOKS.md v1.0 | ☐ |
| 1.4.5 | Stakeholders notified | Deployment announcement sent | ☐ |

---

## 2. Infrastructure Requirements

### 2.1 OKE Cluster Specifications

| Resource | Requirement | Production Value |
|----------|-------------|------------------|
| **Kubernetes Version** | ≥1.28 | 1.29.x |
| **Node Pool** | Autoscaling | 3-20 nodes |
| **Node Shape** | VM.Standard.E4.Flex | 4 OCPU, 32GB RAM |
| **Network** | VCN with private subnets | 3 ADs |
| **Load Balancer** | Public + Private | 100 Mbps |
| **Storage** | Block volumes for persistence | 100GB minimum |

### 2.2 Network Requirements

| Component | CIDR | Security List |
|-----------|------|---------------|
| **VCN** | 10.0.0.0/16 | Default |
| **Control Plane** | 10.0.0.0/24 | Restricted |
| **Node Pool** | 10.0.1.0/24 | Worker nodes |
| **Pod Subnet** | 10.0.2.0/24 | Pods |
| **Service Subnet** | 10.0.3.0/24 | Services |
| **Load Balancer** | Public subnet | Public access |

### 2.3 OCI IAM Policies Required

```bash
# MCP Service access to OCI resources
Define group oci-mcp-service-group

# Compute management
Allow group oci-mcp-service-group to manage instance-family in compartment <compartment-ocid>

# Network management
Allow group oci-mcp-service-group to manage virtual-network-family in compartment <compartment-ocid>

# Storage management
Allow group oci-mcp-service-group to manage bucket-family in compartment <compartment-ocid>
Allow group oci-mcp-service-group to manage volume-family in compartment <compartment-ocid>

# Database management
Allow group oci-mcp-service-group to manage database-family in compartment <compartment-ocid>

# OKE management
Allow group oci-mcp-service-group to manage cluster-family in compartment <compartment-ocid>

# Vault and secrets
Allow group oci-mcp-service-group to manage secret-family in compartment <compartment-ocid>
Allow group oci-mcp-service-group to manage vault-family in compartment <compartment-ocid>

# Monitoring and metrics
Allow group oci-mcp-service-group to read metrics in compartment <compartment-ocid>
Allow group oci-mcp-service-group to manage alarm-family in compartment <compartment-ocid>

# Cost and governance
Allow group oci-mcp-service-group to read usage in tenancy
Allow group oci-mcp-service-group to manage audit-policy in compartment <compartment-ocid>
```

---

## 3. Secrets & Certificates

### 3.1 mTLS Certificate Chain

```
Production CA (Offline)
    └── Intermediate CA (OCI Vault)
            ├── Server Certificate (mcp-server.<domain>)
            └── Client Certificate (mcp-client.<domain>)
```

### 3.2 Certificate Requirements

| Certificate | Validity | Key Size | Algorithm | Storage |
|-------------|----------|----------|-----------|---------|
| **Production CA** | 10 years | 4096-bit | RSA-SHA256 | Offline HSM |
| **Intermediate CA** | 5 years | 4096-bit | RSA-SHA256 | OCI Vault |
| **Server Cert** | 1 year | 2048-bit | RSA-SHA256 | Kubernetes Secret |
| **Client Cert** | 1 year | 2048-bit | RSA-SHA256 | OCI Vault |

### 3.3 Secret Generation

```bash
# Generate server certificate
cd /a0/usr/workdir/oci-mcp-service
bash scripts/generate_prod_certs.sh \
  --cn mcp-server.prod.oracle.com \
  --days 365 \
  --ca-cert /path/to/prod-ca.crt \
  --ca-key /path/to/prod-ca.key

# Create Kubernetes secrets
kubectl create secret tls mcp-server-tls \
  --cert=certs/prod/server.crt \
  --key=certs/prod/server.key \
  --namespace=oci-mcp

kubectl create secret generic mcp-ca-cert \
  --from-file=ca.crt=certs/prod/ca.crt \
  --namespace=oci-mcp
```

### 3.4 Vault Secret Initialization

```bash
# Initialize Vault secrets for MCP service
python scripts/init_vault.py \
  --vault-url https://vault.prod.oracle.com \
  --vault-role oci-mcp-service \
  --secrets-path secret/oci-mcp \
  --oci-tenancy-ocid ocid1.tenancy.oc1..aaaaaaaa... \
  --oci-user-ocid ocid1.user.oc1..aaaaaaaa... \
  --oci-region us-ashburn-1
```

### 3.5 Secret Rotation Schedule

| Secret | Rotation Frequency | Method | Owner |
|--------|-------------------|--------|-------|
| mTLS Server Cert | 90 days | Automated (cert-manager) | Platform Team |
| mTLS Client Cert | 90 days | Vault rotation | Security Team |
| OCI API Key | 180 days | Manual + Vault | IAM Team |
| Vault Token | 30 days | Auto-renew | Vault Team |
| Database Credentials | 30 days | Vault dynamic secrets | DBA Team |

---

## 4. OKE Cluster Setup

### 4.1 Create VCN and Subnets

```bash
# Create VCN
oci network vcn create \
  --compartment-id <compartment-ocid> \
  --display-name oci-mcp-vcn \
  --cidr-block 10.0.0.0/16 \
  --dns-label ocimcpvcn

# Create Internet Gateway
oci network internet-gateway create \
  --compartment-id <compartment-ocid> \
  --vcn-id <vcn-ocid> \
  --display-name oci-mcp-igw

# Create NAT Gateway
oci network nat-gateway create \
  --compartment-id <compartment-ocid> \
  --vcn-id <vcn-ocid> \
  --display-name oci-mcp-natgw

# Create Public Subnet
oci network subnet create \
  --compartment-id <compartment-ocid> \
  --vcn-id <vcn-ocid> \
  --display-name oci-mcp-public-subnet \
  --cidr-block 10.0.0.0/24 \
  --prohibit-public-ip-on-vnic false \
  --route-table-id <route-table-ocid> \
  --subnet-access PUBLIC

# Create Private Subnet
oci network subnet create \
  --compartment-id <compartment-ocid> \
  --vcn-id <vcn-ocid> \
  --display-name oci-mcp-private-subnet \
  --cidr-block 10.0.1.0/24 \
  --prohibit-public-ip-on-vnic true \
  --route-table-id <route-table-ocid> \
  --subnet-access PRIVATE
```

### 4.2 Create OKE Cluster

```bash
# Create OKE cluster
oci ce cluster create \
  --compartment-id <compartment-ocid> \
  --name oci-mcp-cluster \
  --kubernetes-version v1.29.1 \
  --endpoint-config '{"isPublicIpEnabled": true}' \
  --options '{"serviceLbSubnetIds": ["<public-subnet-ocid>"], "kubernetesNetworkConfig": {"podsCidr": "10.0.2.0/24", "servicesCidr": "10.0.3.0/24"}}' \
  --wait-for-state SUCCEEDED \
  --max-wait-seconds 1800

# Get kubeconfig
oci ce cluster create-kubeconfig \
  --cluster-id <cluster-ocid> \
  --token-version 24h \
  --file ~/kubeconfig-oci-mcp

export KUBECONFIG=~/kubeconfig-oci-mcp
```

### 4.3 Create Node Pool

```bash
# Create node pool
oci ce node-pool create \
  --cluster-id <cluster-ocid> \
  --compartment-id <compartment-ocid> \
  --name oci-mcp-node-pool \
  --node-shape VM.Standard.E4.Flex \
  --node-ssh-public-key-path ~/.ssh/id_rsa.pub \
  --subnet-ids '["<private-subnet-ocid>"]' \
  --size 3 \
  --placement-configs '[{"availabilityDomain": "<AD-1>"}, {"availabilityDomain": "<AD-2>"}, {"availabilityDomain": "<AD-3>"}]' \
  --wait-for-state SUCCEEDED \
  --max-wait-seconds 1800
```

### 4.4 Verify Cluster Access

```bash
# Verify kubectl connectivity
kubectl cluster-info
kubectl get nodes
kubectl get pods --all-namespaces
```

---

## 5. Helm Chart Deployment

### 5.1 Prepare Values File

```yaml
# values-production.yaml
global:
  environment: production
  domain: mcp.prod.oracle.com

replicaCount: 3

image:
  repository: iad.ocir.io/<tenancy>/oci-mcp/service
  tag: 0.5.0
  pullPolicy: Always

resources:
  limits:
    cpu: 2000m
    memory: 4Gi
  requests:
    cpu: 1000m
    memory: 2Gi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 20
  targetCPUUtilizationPercentage: 80
  targetMemoryUtilizationPercentage: 80

service:
  type: LoadBalancer
  port: 443
  annotations:
    service.beta.kubernetes.io/oci-load-balancer-shape: 100Mbps
    service.beta.kubernetes.io/oci-load-balancer-ssl-ports: "443"
    service.beta.kubernetes.io/oci-load-balancer-tls-secret: mcp-server-tls

ingress:
  enabled: true
  className: nginx
  annotations:
    kubernetes.io/ingress.class: nginx
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/backend-protocol: "HTTPS"
    cert-manager.io/cluster-issuer: oci-mcp-ca
  hosts:
    - host: mcp.prod.oracle.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: mcp-server-tls
      hosts:
        - mcp.prod.oracle.com

env:
  OCI_TENANCY_OCID: ocid1.tenancy.oc1..aaaaaaaa...
  OCI_REGION: us-ashburn-1
  OCI_USER_OCID: ocid1.user.oc1..aaaaaaaa...
  OCI_FINGERPRINT: xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx
  VAULT_URL: https://vault.prod.oracle.com:8200
  VAULT_ROLE: oci-mcp-service
  VAULT_SECRETS_PATH: secret/oci-mcp
  OPA_URL: http://opa-sidecar:8181
  PROMETHEUS_ENABLED: "true"
  LOG_LEVEL: info

securityContext:
  runAsNonRoot: true
  runAsUser: 1000
  fsGroup: 1000
  readOnlyRootFilesystem: true

podSecurityContext:
  seccompProfile:
    type: RuntimeDefault

networkPolicy:
  enabled: true
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: ingress-nginx
      ports:
        - protocol: TCP
          port: 8443
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              name: vault
      ports:
        - protocol: TCP
          port: 8200
    - to:
        - namespaceSelector:
            matchLabels:
              name: opa
      ports:
        - protocol: TCP
          port: 8181

podDisruptionBudget:
  enabled: true
  minAvailable: 2

serviceAccount:
  create: true
  name: oci-mcp-service
  annotations:
    oci.oraclecloud.com/workload-identity: "true"
livenessProbe:
  httpGet:
    path: /health
    port: 8443
    scheme: HTTPS
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /readiness
    port: 8443
    scheme: HTTPS
  initialDelaySeconds: 5
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 3
```

### 5.2 Deploy with Helm

```bash
# Add Helm repository (if using remote chart)
helm repo add oci-mcp https://charts.prod.oracle.com
helm repo update

# Install/upgrade release
helm upgrade --install oci-mcp-service \
  ./charts/oci-mcp-service \
  --namespace oci-mcp \
  --create-namespace \
  --values values-production.yaml \
  --version 0.5.0 \
  --atomic \
  --timeout 10m \
  --wait \
  --wait-for-jobs

# Verify deployment
helm list -n oci-mcp
helm status oci-mcp-service -n oci-mcp
```

### 5.3 Post-Deployment Verification

```bash
# Check pod status
kubectl get pods -n oci-mcp -l app=oci-mcp-service

# Check service endpoints
kubectl get svc -n oci-mcp
kubectl get endpoints -n oci-mcp

# Verify mTLS connectivity
kubectl run test-client --rm -it --image=curlimages/curl --restart=Never -- \
  --cacert /certs/ca.crt \
  --cert /certs/client.crt \
  --key /certs/client.key \
  https://oci-mcp-service.oci-mcp.svc.cluster.local:8443/health

# Check logs
kubectl logs -n oci-mcp -l app=oci-mcp-service --tail=100

# Verify metrics endpoint
curl -k https://<load-balancer-ip>/metrics
```

---

## 6. Post-Deployment Validation

### 6.1 Health Check Verification

```bash
# Health endpoint
curl -k https://<load-balancer-dns>/health

# Expected output:
# {"status": "healthy", "version": "0.5.0", "checks": {"vault": "ok", "opa": "ok", "oci": "ok"}}

# Readiness endpoint
curl -k https://<load-balancer-dns>/readiness

# Expected output:
# {"status": "ready", "version": "0.5.0", "checks": {"vault": "ok", "opa": "ok", "oci": "ok"}}

# Metrics endpoint
curl -k https://<load-balancer-dns>/metrics

# Expected: Prometheus metrics output
```

### 6.2 MCP Tool Testing

```bash
# Test compartment listing
mcp call oci_list_compartments --compartment-id <root-compartment-ocid>

# Test compute listing
mcp call oci_list_instances --compartment-id <compartment-ocid> --region us-ashburn-1

# Test VCN listing
mcp call oci_list_vcns --compartment-id <compartment-ocid> --region us-ashburn-1

# Test bucket listing
mcp call oci_list_buckets --compartment-id <compartment-ocid> --region us-ashburn-1
```

### 6.3 Security Validation

```bash
# Verify mTLS enforcement (should fail without cert)
curl https://<load-balancer-dns>/health
# Expected: SSL handshake failure

# Verify with client cert (should succeed)
curl -k \
  --cert certs/prod/client.crt \
  --key certs/prod/client.key \
  https://<load-balancer-dns>/health
# Expected: 200 OK

# Verify OPA policy evaluation
mcp call oci_terminate_instance --instance-id <test-instance-ocid> --confirmation false
# Expected: Policy violation (confirmation required)
```

### 6.4 Load Testing

```bash
# Install locust if not available
pip install locust

# Run load test
cd /a0/usr/workdir/oci-mcp-service
locust -f tests/locustfile.py \
  --host https://<load-balancer-dns> \
  --headless \
  --users 100 \
  --spawn-rate 10 \
  --run-time 300s \
  --html load-test-report.html

# Verify OPA latency <15ms P99
# Check locust report for P99 latency
```

### 6.5 Monitoring Dashboard Validation

| Dashboard | URL | Expected Status |
|-----------|-----|----------------|
| **Service Health** | https://grafana.prod.oracle.com/d/oci-mcp-health | All green |
| **Request Metrics** | https://grafana.prod.oracle.com/d/oci-mcp-requests | Steady state |
| **OPA Latency** | https://grafana.prod.oracle.com/d/oci-mcp-opa | <15ms P99 |
| **Vault Connectivity** | https://grafana.prod.oracle.com/d/oci-mcp-vault | Connected |
| **Error Rates** | https://grafana.prod.oracle.com/d/oci-mcp-errors | <0.1% |

---

## 7. Rollback Procedures

### 7.1 Automatic Rollback Triggers

| Trigger | Threshold | Action |
|---------|-----------|--------|
| **Health Check Failures** | 3 consecutive | Kubernetes restarts pod |
| **Readiness Check Failures** | 3 consecutive | Remove from load balancer |
| **Error Rate** | >5% for 5 minutes | Alert on-call, consider rollback |
| **Latency P99** | >200ms for 10 minutes | Investigate, consider rollback |
| **Pod Restarts** | >5 in 10 minutes | Investigate crash loop |

### 7.2 Manual Rollback Steps

```bash
# Step 1: Stop autoscaling
kubectl scale deployment oci-mcp-service --replicas=3 -n oci-mcp

# Step 2: Rollback to previous version
helm rollback oci-mcp-service 1 -n oci-mcp
# Where "1" is the previous revision number

# Step 3: Verify rollback
helm history oci-mcp-service -n oci-mcp
kubectl get pods -n oci-mcp -l app=oci-mcp-service

# Step 4: Monitor health
curl -k https://<load-balancer-dns>/health

# Step 5: Notify stakeholders
echo "[ROLLBACK] OCI MCP Service rolled back to revision 1 at $(date)" | \
  mail -s "URGENT: MCP Service Rollback" platform-team@oracle.com
```

### 7.3 Emergency Rollback (Complete Failure)

```bash
# Complete uninstall and reinstall of previous version
helm uninstall oci-mcp-service -n oci-mcp

helm install oci-mcp-service \
  ./charts/oci-mcp-service \
  --namespace oci-mcp \
  --values values-previous.yaml \
  --version 0.4.0 \
  --atomic \
  --timeout 10m \
  --wait
```

---

## 8. Troubleshooting

### 8.1 Common Issues

| Issue | Symptoms | Resolution |
|-------|----------|------------|
| **mTLS Handshake Failure** | 400 Bad Request, SSL errors | Verify client cert is valid and signed by correct CA |
| **Vault Connection Failed** | Health check shows vault: error | Check Vault URL, role, and network policies |
| **OPA Policy Evaluation Timeout** | Latency >15ms, 503 errors | Scale OPA sidecar, check Rego policy complexity |
| **OCI Authentication Failed** | 401 Unauthorized | Verify OCI credentials in Vault, check IAM policies |
| **Pod CrashLoopBackOff** | Restarting every few seconds | Check logs: `kubectl logs <pod> -n oci-mcp --previous` |
| **Load Balancer Not Responding** | Connection timeout | Check security lists, verify LB shape and capacity |

### 8.2 Debug Commands

```bash
# Check pod logs
kubectl logs -n oci-mcp -l app=oci-mcp-service --tail=200
kubectl logs -n oci-mcp -l app=oci-mcp-service -c opa-sidecar --tail=200

# Check pod events
kubectl describe pod -n oci-mcp -l app=oci-mcp-service

# Check service connectivity
kubectl run debug --rm -it --image=nicolaka/netshoot --restart=Never -- \
  bash
# Inside pod:
# curl -v https://oci-mcp-service.oci-mcp.svc.cluster.local:8443/health

# Check network policies
kubectl get networkpolicy -n oci-mcp
kubectl describe networkpolicy oci-mcp-network-policy -n oci-mcp

# Check HPA status
kubectl get hpa -n oci-mcp
kubectl describe hpa oci-mcp-service -n oci-mcp

# Check OPA evaluation
curl -X POST http://localhost:8181/v1/data/oci_mcp/check \
  -H "Content-Type: application/json" \
  -d '{"input": {"action": "terminate_instance", "user": "admin"}}'
```

### 8.3 Emergency Contacts

| Role | Name | Contact | Escalation |
|------|------|---------|------------|
| **On-Call Engineer** | Rotation | pagerduty+oci-mcp@oracle.com | P1 |
| **Platform Lead** | Jane Doe | jane.doe@oracle.com | P1 |
| **Security Lead** | John Smith | john.smith@oracle.com | P1 |
| **Product Owner** | Sarah Johnson | sarah.johnson@oracle.com | P2 |
| **VP Engineering** | Mike Brown | mike.brown@oracle.com | P1 |

---

## Appendix A: Deployment Timeline

| Phase | Duration | Owner | Checkpoint |
|-------|----------|-------|------------|
| **Pre-Deployment** | 2-3 days | Platform Team | Checklist complete |
| **Infrastructure Setup** | 4-6 hours | Platform Team | OKE cluster ready |
| **Secrets & Certs** | 2-4 hours | Security Team | Vault initialized |
| **Helm Deployment** | 1-2 hours | Platform Team | Pods running |
| **Validation** | 4-6 hours | QA + Platform | All tests pass |
| **Go/No-Go Decision** | 1 hour | Stakeholders | Production approved |
| **Total** | **3-4 days** | — | — |

---

## Appendix B: Rollback Decision Matrix

| Severity | Symptom | Decision | Owner |
|----------|---------|----------|-------|
| **P1 - Critical** | Service down >5 minutes | Immediate rollback | On-Call |
| **P1 - Critical** | Data loss/corruption | Immediate rollback | On-Call |
| **P1 - Critical** | Security breach detected | Immediate rollback + security review | Security Lead |
| **P2 - High** | Error rate >5% for 15 minutes | Rollback after 15min investigation | Platform Lead |
| **P2 - High** | Latency P99 >500ms for 30 minutes | Rollback if no resolution | Platform Lead |
| **P3 - Medium** | Single feature broken | Fix forward, monitor | Product Owner |
| **P4 - Low** | Minor UI issues | Fix forward, next release | Product Owner |

---

## Appendix C: Post-Deployment Checklist

| # | Task | Owner | Due Date | Status |
|---|------|-------|----------|--------|
| C.1 | Update documentation | Tech Writer | T+1 day | ☐ |
| C.2 | Notify stakeholders | Product Owner | T+0 day | ☐ |
| C.3 | Monitor for 24 hours | On-Call | T+1 day | ☐ |
| C.4 | Review logs for anomalies | Platform Team | T+1 day | ☐ |
| C.5 | Verify backups running | DBA Team | T+1 day | ☐ |
| C.6 | Update runbooks if needed | Platform Team | T+2 days | ☐ |
| C.7 | Schedule retrospective | Scrum Master | T+3 days | ☐ |

---

**Document Control**

| Version | Date | Author | Changes | Approved By |
|---------|------|--------|---------|-------------|
| 1.0 | 2026-04-09 | Platform Team | Initial release | VP Engineering |

**Next Review Date:** 2026-07-09 (Quarterly)
