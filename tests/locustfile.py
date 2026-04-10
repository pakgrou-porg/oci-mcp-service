"""
OCI MCP Service — Load Test Suite (Locust)

Purpose: Validate performance criteria for MVP Gate Track 3 (Performance)
Criteria:
  - OPA latency <15ms P99
  - Concurrent clients ≥10
  - Health endpoint availability >99.9%
  - Error rate <0.1%
  - 24-hour soak test stability

Usage:
  # Basic load test (10 users, 10 spawn rate)
  locust -f tests/locustfile.py --host https://mcp.prod.oracle.com --headless --users 10 --spawn-rate 10 --run-time 300s --html load-test-report.html

  # Soak test (50 users, 4 hours)
  locust -f tests/locustfile.py --host https://mcp.prod.oracle.com --headless --users 50 --spawn-rate 5 --run-time 14400s --html soak-test-report.html

  # With mTLS certificates
  locust -f tests/locustfile.py --host https://mcp.prod.oracle.com --headless --users 10 --spawn-rate 10 --run-time 300s \
    --ssl-cert-file=certs/prod/client.crt --ssl-key-file=certs/prod/client.key

  # Web UI (interactive)
  locust -f tests/locustfile.py --host https://mcp.prod.oracle.com
"""

import json
import ssl
import time
import random
from locust import HttpUser, task, between, events
from typing import Optional


# ============================================================================
# Configuration
# ============================================================================

class LoadTestConfig:
    """Centralized configuration for load tests"""
    
    # Test scenarios
    HEALTH_CHECK_WEIGHT = 50      # 50% of requests
    LIST_COMPARTMENTS_WEIGHT = 20 # 20% of requests
    LIST_INSTANCES_WEIGHT = 15    # 15% of requests
    LIST_VCNs_WEIGHT = 10         # 10% of requests
    WRITE_OPERATION_WEIGHT = 5    # 5% of requests (with safety checks)
    
    # Performance thresholds
    OPA_LATENCY_P99_TARGET_MS = 15
    HEALTH_LATENCY_P99_TARGET_MS = 50
    TOOL_LATENCY_P99_TARGET_MS = 200
    
    # Test compartment ID (replace with actual OCID for production)
    TEST_COMPARTMENT_OCID = "ocid1.compartment.oc1..aaaaaaaaexample"
    
    # mTLS certificate paths (set via CLI or environment)
    CLIENT_CERT_PATH = "certs/prod/client.crt"
    CLIENT_KEY_PATH = "certs/prod/client.key"
    CA_CERT_PATH = "certs/prod/ca.crt"


# ============================================================================
# Custom Metrics
# ============================================================================

class MCPLocustUser(HttpUser):
    """
    Locust user class for OCI MCP Service load testing.
    Supports mTLS authentication and custom performance metrics.
    """
    
    # Wait between 1-3 seconds between tasks
    wait_time = between(1, 3)
    
    # Host is set via CLI --host parameter
    
    def on_start(self):
        """Called when a simulated user starts"""
        # Configure mTLS if certificates are provided
        if hasattr(self.environment, 'ssl_cert_file') and self.environment.ssl_cert_file:
            self.client.cert = (
                self.environment.ssl_cert_file,
                self.environment.ssl_key_file
            )
            self.client.verify = self.environment.ssl_ca_certs or True
        
        # Store user session ID for tracing
        self.session_id = f"load-test-{random.randint(10000, 99999)}"
        
        # Verify initial connectivity
        self.check_health()
    
    def check_health(self):
        """Quick health check to verify connectivity"""
        with self.client.get(
            "/health",
            name="/health",
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Health check failed: {response.status_code}")
            else:
                try:
                    data = response.json()
                    if data.get("status") != "healthy":
                        response.failure(f"Service unhealthy: {data}")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
    
    @task(LoadTestConfig.HEALTH_CHECK_WEIGHT)
    def health_check(self):
        """
        Task: Health endpoint check
        Frequency: High (50% of requests)
        Expected Latency: <50ms P99
        """
        start_time = time.time()
        
        with self.client.get(
            "/health",
            name="/health",
            catch_response=True
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                # Track OPA latency if present in response headers
                opa_latency = response.headers.get("X-OPA-Latency-Ms")
                if opa_latency:
                    events.request.fire(
                        request_type="metric",
                        name="opa_latency",
                        response_time=float(opa_latency),
                        response_length=0,
                        exception=None
                    )
                    
                    # Alert if OPA latency exceeds threshold
                    if float(opa_latency) > LoadTestConfig.OPA_LATENCY_P99_TARGET_MS:
                        response.failure(f"OPA latency too high: {opa_latency}ms")
            else:
                response.failure(f"Health check failed: {response.status_code}")
    
    @task(LoadTestConfig.LIST_COMPARTMENTS_WEIGHT)
    def list_compartments(self):
        """
        Task: List compartments (read-only)
        Frequency: Medium (20% of requests)
        Expected Latency: <200ms P99
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "oci_list_compartments",
                "arguments": {
                    "compartment_id": LoadTestConfig.TEST_COMPARTMENT_OCID
                }
            },
            "id": random.randint(1, 100000)
        }
        
        with self.client.post(
            "/mcp",
            json=payload,
            name="/mcp [oci_list_compartments]",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "error" in data:
                        response.failure(f"MCP error: {data['error']}")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
            else:
                response.failure(f"Request failed: {response.status_code}")
    
    @task(LoadTestConfig.LIST_INSTANCES_WEIGHT)
    def list_instances(self):
        """
        Task: List compute instances (read-only)
        Frequency: Medium (15% of requests)
        Expected Latency: <200ms P99
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "oci_list_instances",
                "arguments": {
                    "compartment_id": LoadTestConfig.TEST_COMPARTMENT_OCID,
                    "region": "us-ashburn-1"
                }
            },
            "id": random.randint(1, 100000)
        }
        
        with self.client.post(
            "/mcp",
            json=payload,
            name="/mcp [oci_list_instances]",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "error" in data:
                        response.failure(f"MCP error: {data['error']}")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
            else:
                response.failure(f"Request failed: {response.status_code}")
    
    @task(LoadTestConfig.LIST_VCNs_WEIGHT)
    def list_vcns(self):
        """
        Task: List VCNs (read-only)
        Frequency: Low (10% of requests)
        Expected Latency: <200ms P99
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "oci_list_vcns",
                "arguments": {
                    "compartment_id": LoadTestConfig.TEST_COMPARTMENT_OCID,
                    "region": "us-ashburn-1"
                }
            },
            "id": random.randint(1, 100000)
        }
        
        with self.client.post(
            "/mcp",
            json=payload,
            name="/mcp [oci_list_vcns]",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "error" in data:
                        response.failure(f"MCP error: {data['error']}")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
            else:
                response.failure(f"Request failed: {response.status_code}")
    
    @task(LoadTestConfig.WRITE_OPERATION_WEIGHT)
    def test_write_safety(self):
        """
        Task: Test write operation safety (confirmation required)
        Frequency: Very Low (5% of requests)
        Purpose: Verify OPA policy enforcement on destructive actions
        Expected: Policy violation (403) when confirmation=false
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "oci_terminate_instance",
                "arguments": {
                    "instance_id": "ocid1.instance.oc1..aaaaaaaatest",
                    "confirmation": False  # Should trigger policy violation
                }
            },
            "id": random.randint(1, 100000)
        }
        
        with self.client.post(
            "/mcp",
            json=payload,
            name="/mcp [oci_terminate_instance] (safety test)",
            catch_response=True
        ) as response:
            # Expect either:
            # 1. 200 with error in JSON body (policy violation)
            # 2. 403 Forbidden (OPA blocked)
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "error" in data:
                        # Expected: policy violation error
                        response.success()
                    else:
                        # Unexpected: instance terminated without confirmation
                        response.failure("SECURITY: Write operation succeeded without confirmation!")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
            elif response.status_code == 403:
                # Expected: OPA blocked the request
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")
    
    @task(1)
    def readiness_check(self):
        """
        Task: Readiness endpoint check
        Frequency: Very Low (background check)
        Expected Latency: <100ms P99
        """
        with self.client.get(
            "/readiness",
            name="/readiness",
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Readiness check failed: {response.status_code}")
            else:
                try:
                    data = response.json()
                    if data.get("status") != "ready":
                        response.failure(f"Service not ready: {data}")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
    
    @task(1)
    def metrics_check(self):
        """
        Task: Prometheus metrics endpoint
        Frequency: Very Low (background check)
        Expected: 200 OK with Prometheus format
        """
        with self.client.get(
            "/metrics",
            name="/metrics",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                # Verify Prometheus format (should contain TYPE definitions)
                if "TYPE" not in response.text:
                    response.failure("Invalid Prometheus format")
            else:
                response.failure(f"Metrics endpoint failed: {response.status_code}")


# ============================================================================
# Event Handlers
# ============================================================================

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when load test starts"""
    print("=" * 80)
    print("OCI MCP Service Load Test Starting")
    print("=" * 80)
    print(f"Target Host: {environment.host}")
    print(f"mTLS Enabled: {bool(environment.ssl_cert_file)}")
    print(f"Concurrency Target: {environment.runner.user_classes}")
    print("=" * 80)
    
    # Validate configuration
    if not environment.host:
        print("⚠️  WARNING: No host specified. Use --host https://...")
    
    if not environment.ssl_cert_file:
        print("⚠️  WARNING: mTLS certificates not provided. Use --ssl-cert-file and --ssl-key-file")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when load test stops"""
    print("=" * 80)
    print("OCI MCP Service Load Test Complete")
    print("=" * 80)
    
    # Print summary statistics
    stats = environment.stats
    print(f"Total Requests: {stats.total.num_requests}")
    print(f"Total Failures: {stats.total.num_failures}")
    print(f"Failure Rate: {(stats.total.num_failures / max(stats.total.num_requests, 1)) * 100:.2f}%")
    print(f"Average Response Time: {stats.total.avg_response_time:.2f}ms")
    print(f"P95 Response Time: {stats.total.get_response_time_percentile(0.95):.2f}ms")
    print(f"P99 Response Time: {stats.total.get_response_time_percentile(0.99):.2f}ms")
    print("=" * 80)
    
    # Validate against MVP Gate criteria
    p99_latency = stats.total.get_response_time_percentile(0.99)
    failure_rate = (stats.total.num_failures / max(stats.total.num_requests, 1)) * 100
    
    print("\nMVP Gate Performance Criteria Validation:")
    print(f"  [{'✅' if p99_latency < LoadTestConfig.TOOL_LATENCY_P99_TARGET_MS else '❌'}] P99 Latency < {LoadTestConfig.TOOL_LATENCY_P99_TARGET_MS}ms: {p99_latency:.2f}ms")
    print(f"  [{'✅' if failure_rate < 0.1 else '❌'}] Error Rate < 0.1%: {failure_rate:.2f}%")
    print("=" * 80)


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    """Track custom OPA latency metrics"""
    if name == "opa_latency":
        # OPA latency is tracked separately
        pass


# ============================================================================
# Main Entry Point (for direct execution)
# ============================================================================

if __name__ == "__main__":
    import os
    os.system("locust -f tests/locustfile.py --host https://mcp.prod.oracle.com")
