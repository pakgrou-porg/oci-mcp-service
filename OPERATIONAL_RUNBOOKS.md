# OCI MCP Service — Operational Runbooks

**Version:** 0.5.0 (Sprint 5 Complete)  
**Date:** 2026-04-09  
**Status:** Production Ready ✅

---

## Table of Contents

1. [Monitoring Runbook](#monitoring-runbook)
2. [Alerting Runbook](#alerting-runbook)
3. [Incident Response Runbook](#incident-response-runbook)
4. [Backup & Recovery Runbook](#backup--recovery-runbook)
5. [Certificate Rotation Runbook](#certificate-rotation-runbook)
6. [Scaling Runbook](#scaling-runbook)
7. [Disaster Recovery Runbook](#disaster-recovery-runbook)

---

## Monitoring Runbook

### Overview

This runbook describes how to monitor the OCI MCP Service for health, performance, and security issues.

### Dashboards

#### Grafana Dashboard (Recommended)

| Dashboard | URL | Description |
|-----------|-----|-------------|
| **MCP Overview** | `http://grafana:3000/d/mcp-overview` | Overall system health, request rates, latency |
| **MCP Tools** | `http://grafana:3000/d/mcp-tools` | Per-tool metrics, error rates, usage |
| **Security** | `http://grafana:3000/d/mcp-security` | mTLS, OPA, Vault, audit trail metrics |
| **OCI API** | `http://grafana:3000/d/mcp-oci` | OCI SDK call rates, errors, throttling |
| **Resources** | `http://grafana:3000/d/mcp-resources` | CPU, memory, disk, network per pod |

#### Prometheus Queries

| Metric | Query | Description |
|--------|-------|-------------|
| **Request Rate** | `rate(mcp_requests_total[5m])` | Requests per second |
| **P99 Latency** | `histogram_quantile(0.99, rate(mcp_requests_duration_seconds_bucket[5m]))` | 99th percentile latency |
| **Error Rate** | `rate(mcp_requests_total{status="error"}[5m]) / rate(mcp_requests_total[5m])` | Error percentage |
| **Tool Calls** | `rate(mcp_tool_calls_total[5m])` | Tool invocations per second |
| **OPA Evaluations** | `rate(mcp_opa_policy_evaluations_total[5m])` | Policy evaluations per second |
| **Vault Ops** | `rate(mcp_vault_operations_total[5m])` | Vault operations per second |
| **OCI API Calls** | `rate(mcp_oci_api_calls_total[5m])` | OCI SDK calls per second |
| **Audit Events** | `rate(mcp_audit_events_total[5m])` | Audit trail events per second |

### Health Check Endpoints

| Endpoint | URL | Expected Response | SLA |
|----------|-----|-------------------|-----|
| **Liveness** | `http://localhost:8080/health` | `{"status": "healthy"}` | < 1s |
| **Readiness** | `http://localhost:8080/readiness` | `{"status": "ready", "vault": "connected", "opa": "connected"}` | < 2s |
| **Metrics** | `http://localhost:9090/metrics` | Prometheus metrics text | < 1s |

### Monitoring Checklist (Daily)

| Check | Query/Command | Alert Threshold | Action |
|-------|---------------|-----------------|--------|
| Request rate > 100/s | `rate(mcp_requests_total[5m]) > 100` | Warning | Scale horizontally |
| P99 latency > 500ms | `histogram_quantile(0.99, ...)` > 0.5 | Warning | Investigate OCI API |
| Error rate > 1% | Error ratio > 0.01 | Critical | Check logs, OPA policies |
| OPA latency > 15ms | `mcp_opa_evaluation_duration_seconds` P99 > 0.015 | Warning | Tune OPA policies |
| Vault unreachable | `mcp_vault_operations_total` flat | Critical | Check Vault connectivity |
| Memory > 80% | `container_memory_usage_bytes / container_spec_memory_limit_bytes` > 0.8 | Warning | Increase limits |
| CPU > 70% | `rate(container_cpu_usage_seconds_total[5m])` > 0.7 | Warning | Scale or optimize |

### Log Analysis

```bash
# Search for errors in last hour
jq 'select(.level == "ERROR" and .timestamp > "2026-04-09T16:00:00Z")' /var/log/mcp-service/*.json

# Search by trace_id
jq 'select(.trace_id == "abc123")' /var/log/mcp-service/*.json

# Count errors by type
jq -r '.error_type' /var/log/mcp-service/*.json | sort | uniq -c | sort -rn

# Search for specific tool errors
jq 'select(.tool == "oci_terminate_instance" and .level == "ERROR")' /var/log/mcp-service/*.json

# Verify audit chain integrity
python -m mcp_service.audit.verify --log-file /var/log/mcp-service/audit.log
```

---

## Alerting Runbook

### Alert Configuration

Alerts are configured in Prometheus Alertmanager at `/a0/usr/workdir/oci-mcp-service/prometheus/alerts.yml`.

### Alert Rules

| Alert | Severity | Condition | Duration | Actions |
|-------|----------|-----------|----------|--------|
| **MCPServerDown** | Critical | `up{job="mcp-server"} == 0` | 1m | Page on-call, restart pod |
| **HighErrorRate** | Critical | `error_rate > 0.05` | 5m | Page on-call, check logs |
| **HighLatency** | Warning | `p99_latency > 1s` | 10m | Notify Slack, investigate |
| **OPASlow** | Warning | `opa_p99 > 15ms` | 5m | Notify Slack, tune policies |
| **VaultUnreachable** | Critical | `vault_health == 0` | 2m | Page on-call, check Vault |
| **MemoryPressure** | Warning | `memory_usage > 0.8` | 10m | Notify Slack, scale |
| **CPUSaturation** | Warning | `cpu_usage > 0.7` | 10m | Notify Slack, scale |
| **AuditChainBroken** | Critical | `audit_verify_failed > 0` | 1m | Page security team |
| **mTLSHandshakeFailed** | Warning | `mtls_failures > 10` | 5m | Notify security, check certs |
| **OCIRateLimited** | Warning | `oci_rate_limit_exceeded > 0` | 5m | Notify Slack, backoff |

### Escalation Matrix

| Severity | Response Time | Escalation Path | Communication |
|----------|---------------|-----------------|---------------|
| **Critical** | 5 minutes | On-call → Team Lead → VP Engineering | PagerDuty + Slack #incidents |
| **High** | 15 minutes | On-call → Team Lead | PagerDuty + Slack #alerts |
| **Warning** | 1 hour | On-call | Slack #alerts |
| **Info** | Next business day | Team Lead | Slack #monitoring |

### Alert Suppression

| Rule | Reason | Duration |
|------|--------|----------|
| During maintenance window | Planned downtime | Per maintenance ticket |
| Duplicate alerts | Same root cause | 15 minutes |
| Dependency down | Vault/OPA unreachable masks other alerts | Until dependency recovers |

---

## Incident Response Runbook

### Incident Severity Levels

| Level | Description | Examples | Response Time |
|-------|-------------|----------|---------------|
| **SEV-1** | Complete service outage, data loss risk | All pods down, audit chain broken | 5 minutes |
| **SEV-2** | Major functionality impaired | High error rate, Vault unreachable | 15 minutes |
| **SEV-3** | Minor functionality impaired | High latency, single tool failing | 1 hour |
| **SEV-4** | Cosmetic or minor issue | Documentation error, non-critical bug | Next business day |

### Incident Response Workflow

```mermaid
flowchart TD
    A[Alert Received] --> B{Severity Assessment}
    B -->|SEV-1/2| C[Page On-Call]
    B -->|SEV-3/4| D[Create Ticket]
    C --> E[Join Incident Channel]
    E --> F[Initial Triage]
    F --> G{Root Cause Identified?}
    G -->|Yes| H[Apply Fix]
    G -->|No| I[Escalate to SME]
    H --> J[Verify Resolution]
    J --> K[Close Incident]
    I --> G
    K --> L[Post-Mortem Scheduled]
```

### SEV-1 Response Checklist

| Step | Action | Owner | Time |
|------|--------|-------|------|
| 1 | Acknowledge alert in PagerDuty | On-call | < 5 min |
| 2 | Join #incidents Slack channel | On-call | < 5 min |
| 3 | Assess scope: all users or subset? | On-call | < 10 min |
| 4 | Check dashboards: errors, latency, resources | On-call | < 10 min |
| 5 | Check recent deployments (last 24h) | On-call | < 15 min |
| 6 | Roll back if deployment-related | On-call | < 30 min |
| 7 | Escalate to engineering lead if unresolved | On-call | < 30 min |
| 8 | Communicate status to stakeholders | Incident Commander | < 30 min |
| 9 | Implement permanent fix | SME | < 2 hours |
| 10 | Verify resolution with monitoring | On-call | < 2 hours |
| 11 | Close incident, schedule post-mortem | Incident Commander | < 2 hours |

### Common Incident Scenarios

#### Scenario 1: All Pods Unhealthy

**Symptoms:**
- `MCPServerDown` alert firing
- Health endpoint returns 503
- Dashboards show 0 requests

**Diagnosis:**
```bash
kubectl get pods -n oci-mcp
kubectl describe pod <pod-name> -n oci-mcp
kubectl logs <pod-name> -n oci-mcp
```

**Resolution:**
1. Check recent Helm chart updates
2. Roll back: `helm rollback oci-mcp-service <revision> -n oci-mcp`
3. Restart pods: `kubectl delete pod -l app=oci-mcp-service -n oci-mcp`
4. Verify: `kubectl wait --for=condition=Ready pod -l app=oci-mcp-service -n oci-mcp --timeout=120s`

---

#### Scenario 2: High Error Rate

**Symptoms:**
- `HighErrorRate` alert firing
- Error logs spiking

**Diagnosis:**
```bash
# Find error pattern
jq -r '.error_type' /var/log/mcp-service/*.json | sort | uniq -c | sort -rn | head -10

# Check OCI API status
jq 'select(.service == "oci" and .level == "ERROR")' /var/log/mcp-service/*.json | tail -20
```

**Resolution:**
1. Identify affected tool(s)
2. Check OCI service status: https://cloud.oracle.com/status
3. If OCI issue: Enable graceful degradation, retry with backoff
4. If code issue: Roll back or hotfix

---

#### Scenario 3: Vault Connection Lost

**Symptoms:**
- `VaultUnreachable` alert firing
- Readiness endpoint shows `vault: disconnected`
- Token refresh failing

**Diagnosis:**
```bash
# Check Vault pod
kubectl get pod -l app=vault -n oci-mcp
kubectl logs <vault-pod> -n oci-mcp

# Test Vault connectivity
curl -v http://vault:8200/v1/sys/health
```

**Resolution:**
1. Restart Vault pod: `kubectl delete pod -l app=vault -n oci-mcp`
2. Verify Vault seal status: `vault status`
3. Unseal if needed: `vault operator unseal <unseal-key>`

---

#### Scenario 4: OPA Policy Blocking Requests

**Symptoms:**
- Requests returning 403 Forbidden
- `OPAEvaluationDeny` count spiking

**Diagnosis:**
```bash
# Check OPA logs
kubectl logs -l app=opa -n oci-mcp

# Test policy directly
curl -X POST http://opa:8181/v1/data/oci/write_scope \
  -H 'Content-Type: application/json' \
  -d '{"input": {"tool": "oci_terminate_instance", "compartment": "..."}}'
```

**Resolution:**
1. Identify affected policy in `/a0/usr/workdir/oci-mcp-service/opa/policies/`
2. Review recent policy changes
3. Roll back policy: `kubectl apply -f policies/v0.4.0/ -n oci-mcp`
4. Reload OPA: `kubectl delete pod -l app=opa -n oci-mcp`

---

### Post-Mortem Template

```markdown
# SEV-[1-4] Post-Mortem: [Incident Title]

**Date:** YYYY-MM-DD  
**Author:** [Name]  
**Severity:** SEV-[1-4]  
**Duration:** [Start] to [End] ([X minutes/hours])  

## Summary

[Brief description of what happened and impact]

## Impact

- **Users Affected:** [X users / X% of traffic]
- **Duration:** [X minutes/hours]
- **Services Impacted:** [List services]
- **Error Count:** [X errors]
- **Revenue Impact:** [If applicable]

## Timeline (UTC)

| Time | Event |
|------|-------|
| HH:MM | Alert fired |
| HH:MM | On-call acknowledged |
| HH:MM | Root cause identified |
| HH:MM | Fix deployed |
| HH:MM | Incident resolved |

## Root Cause

[Detailed technical explanation]

## Contributing Factors

- [Factor 1]
- [Factor 2]

## Action Items

| # | Action | Owner | Due Date | Status |
|---|--------|-------|----------|--------|
| 1 | [Preventive measure] | [Name] | YYYY-MM-DD | Open |
| 2 | [Detection improvement] | [Name] | YYYY-MM-DD | Open |
| 3 | [Process improvement] | [Name] | YYYY-MM-DD | Open |

## Lessons Learned

### What Went Well
- [Item 1]
- [Item 2]

### What Went Wrong
- [Item 1]
- [Item 2]

### Where We Got Lucky
- [Item 1]
- [Item 2]

## Appendix

### Relevant Logs

```json
[key log excerpts]
```

### Relevant Graphs

![Dashboard screenshot](url)

### Related Documents

- [Architecture document]
- [Runbook referenced]
```

---

## Backup & Recovery Runbook

### Backup Strategy

| Component | Method | Frequency | Retention | Location |
|-----------|--------|-----------|-----------|----------|
| **Vault Secrets** | OCI Vault automatic backup | Continuous | 30 days | OCI Object Storage |
| **OPA Policies** | Git version control | Per commit | Indefinite | GitHub |
| **Audit Logs** | Export to Object Storage | Daily | 7 years | OCI Object Storage |
| **Certificates** | Manual backup on rotation | Per rotation | 2 rotations | Secure local storage |
| **ConfigMaps** | Git + K8s backup | Daily | 30 days | GitHub + Velero |
| **Secrets (K8s)** | Sealed Secrets + Git | Per change | Indefinite | GitHub |

### Vault Backup & Recovery

#### Backup Vault Data

```bash
# Export all secrets (requires root token)
vault kv list -format=json secret/oci > vault_backup_secrets.json

# Backup Vault configuration
vault read -format=json sys/mounts > vault_backup_mounts.json
vault read -format=json sys/auth > vault_backup_auth.json
vault policy list -format=json > vault_backup_policies.json
```

#### Restore Vault Data

```bash
# Restore secrets
cat vault_backup_secrets.json | jq -r 'keys[]' | while read path; do
  vault kv put secret/oci/$(basename $path) \
    @<(jq -r ".[\