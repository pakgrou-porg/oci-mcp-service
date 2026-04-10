"""Prometheus Metrics Export for MCP Service."""

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST, REGISTRY
from starlette.responses import Response
import time
from typing import Optional

# =============================================================================
# Metric Definitions
# =============================================================================

# Request metrics
REQUEST_COUNT = Counter(
    'mcp_request_total',
    'Total HTTP requests to MCP service',
    ['method', 'endpoint', 'status']
)

REQUEST_LATENCY = Histogram(
    'mcp_request_latency_seconds',
    'Request latency in seconds',
    ['endpoint'],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

ACTIVE_CONNECTIONS = Gauge(
    'mcp_active_connections',
    'Number of active SSE connections'
)

# OCI API metrics
OCI_API_CALLS = Counter(
    'mcp_oci_api_calls_total',
    'Total OCI API calls made by MCP service',
    ['service', 'operation', 'status']
)

# Token refresh metrics
TOKEN_REFRESH_COUNT = Counter(
    'mcp_token_refresh_total',
    'Token refresh events',
    ['status']  # 'success', 'failure', 'skipped'
)

# OPA policy evaluation metrics
OPA_EVALUATIONS = Counter(
    'mcp_opa_evaluations_total',
    'OPA policy evaluations',
    ['path', 'result']  # result: 'allowed', 'denied'
)

# Vault operation metrics
VAULT_OPERATIONS = Counter(
    'mcp_vault_operations_total',
    'Vault operations (get/put/rotate)',
    ['operation', 'provider', 'status']
)

# Tool execution metrics
TOOL_EXECUTION_COUNT = Counter(
    'mcp_tool_execution_total',
    'MCP tool executions',
    ['tool_name', 'status']
)

TOOL_EXECUTION_LATENCY = Histogram(
    'mcp_tool_execution_latency_seconds',
    'Tool execution latency',
    ['tool_name'],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

# Write-scope metrics
WRITE_SCOPE_EVALUATIONS = Counter(
    'mcp_write_scope_evaluations_total',
    'Write-scope confirmations',
    ['tool_name', 'confirmed']  # confirmed: 'true', 'false'
)


# =============================================================================
# Metrics Middleware
# =============================================================================

class MetricsMiddleware:
    """ASGI middleware to track HTTP request metrics."""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope['type'] == 'http':
            start_time = time.time()
            method = scope.get('method', 'UNKNOWN')
            path = scope.get('path', 'unknown')
            
            # Track active connections for SSE
            if path == '/sse':
                ACTIVE_CONNECTIONS.inc()
            
            status_code = 'unknown'
            
            # Track latency
            with REQUEST_LATENCY.labels(endpoint=path).time():
                try:
                    await self.app(scope, receive, send)
                    status_code = scope.get('_status_code', '200')
                except Exception as e:
                    status_code = '500'
                    raise
                finally:
                    REQUEST_COUNT.labels(
                        method=method,
                        endpoint=path,
                        status=status_code
                    ).inc()
                    
                    if path == '/sse':
                        ACTIVE_CONNECTIONS.dec()
        else:
            await self.app(scope, receive, send)


# =============================================================================
# Prometheus Endpoint
# =============================================================================

def get_metrics_response() -> Response:
    """Generate Prometheus-format metrics response."""
    return Response(
        content=generate_latest(REGISTRY),
        media_type=CONTENT_TYPE_LATEST
    )


# =============================================================================
# Utility Functions
# =============================================================================

def track_oci_api_call(service: str, operation: str, status: str = 'success'):
    """Track an OCI API call."""
    OCI_API_CALLS.labels(service=service, operation=operation, status=status).inc()


def track_token_refresh(status: str):
    """Track a token refresh event."""
    TOKEN_REFRESH_COUNT.labels(status=status).inc()


def track_opa_evaluation(path: str, result: str):
    """Track an OPA policy evaluation."""
    OPA_EVALUATIONS.labels(path=path, result=result).inc()


def track_vault_operation(operation: str, provider: str, status: str):
    """Track a vault operation."""
    VAULT_OPERATIONS.labels(operation=operation, provider=provider, status=status).inc()


def track_tool_execution(tool_name: str, status: str, latency: Optional[float] = None):
    """Track a tool execution."""
    TOOL_EXECUTION_COUNT.labels(tool_name=tool_name, status=status).inc()


def track_write_scope(tool_name: str, confirmed: bool):
    """Track write-scope confirmation."""
def track_write_scope(tool_name: str, confirmed: bool):
    """Track write-scope confirmation."""
    WRITE_SCOPE_EVALUATIONS.labels(tool_name=tool_name, confirmed=str(confirmed).lower()).inc()


# =============================================================================
# Metrics Collector Class
# =============================================================================

class MetricsCollector:
    """High-level collector API for tracking all MCP metrics.
    
    Provides convenient methods for incrementing counters and recording
    metrics throughout the application.
    """
    
    def get_request_count(self, method: str, endpoint: str, status: str) -> int:
        """Get current request count for given labels."""
        return int(REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status)._value.get())
    
    def increment_request_count(self, method: str, endpoint: str, status: str):
        """Increment request count with labels."""
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
    
    def record_latency(self, endpoint: str, latency: float):
        """Record request latency."""
        REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency)
    
    def increment_active_connections(self):
        """Increment active SSE connections gauge."""
        ACTIVE_CONNECTIONS.inc()
    
    def decrement_active_connections(self):
        """Decrement active SSE connections gauge."""
        ACTIVE_CONNECTIONS.dec()
    
    def increment_oci_api_call(self, service: str, operation: str, status: str = 'success'):
        """Increment OCI API call counter."""
        OCI_API_CALLS.labels(service=service, operation=operation, status=status).inc()
    
    def increment_token_refresh(self, status: str):
        """Increment token refresh counter."""
        TOKEN_REFRESH_COUNT.labels(status=status).inc()
    
    def increment_opa_evaluation(self, path: str, result: str):
        """Increment OPA evaluation counter."""
        OPA_EVALUATIONS.labels(path=path, result=result).inc()
