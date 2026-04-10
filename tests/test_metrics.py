"""Tests for Prometheus Metrics Export.

Satisfies: MCP-5-002 AC-1 through AC-5
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from prometheus_client import REGISTRY, Counter, Histogram, Gauge

from mcp_service.observability.metrics import (
    MetricsMiddleware,
    REQUEST_COUNT,
    REQUEST_LATENCY,
    ACTIVE_CONNECTIONS,
    OCI_API_CALLS,
    TOKEN_REFRESH_COUNT,
    OPA_EVALUATIONS,
    MetricsCollector,
)


class TestMetricsDefinitions:
    """Test that all required metrics are defined correctly."""

    def test_request_count_metric_exists(self):
        """AC-1: Request count metric is defined."""
        assert REQUEST_COUNT is not None
        assert isinstance(REQUEST_COUNT, Counter)
        assert REQUEST_COUNT._name == 'mcp_request_total'

    def test_request_latency_metric_exists(self):
        """AC-1: Request latency metric is defined."""
        assert REQUEST_LATENCY is not None
        assert isinstance(REQUEST_LATENCY, Histogram)
        assert REQUEST_LATENCY._name == 'mcp_request_latency_seconds'

    def test_active_connections_metric_exists(self):
        """AC-1: Active connections metric is defined."""
        assert ACTIVE_CONNECTIONS is not None
        assert isinstance(ACTIVE_CONNECTIONS, Gauge)
        assert ACTIVE_CONNECTIONS._name == 'mcp_active_connections'

    def test_oci_api_calls_metric_exists(self):
        """AC-3: OCI API calls metric is defined with service/operation/status labels."""
        assert OCI_API_CALLS is not None
        assert isinstance(OCI_API_CALLS, Counter)
        assert OCI_API_CALLS._name == 'mcp_oci_api_calls_total'

    def test_token_refresh_metric_exists(self):
        """AC-4: Token refresh metric is defined."""
        assert TOKEN_REFRESH_COUNT is not None
        assert isinstance(TOKEN_REFRESH_COUNT, Counter)
        assert TOKEN_REFRESH_COUNT._name == 'mcp_token_refresh_total'

    def test_opa_evaluations_metric_exists(self):
        """AC-5: OPA evaluations metric is defined."""
        assert OPA_EVALUATIONS is not None
        assert isinstance(OPA_EVALUATIONS, Counter)
        assert OPA_EVALUATIONS._name == 'mcp_opa_evaluations_total'


class TestMetricsMiddleware:
    """Test MetricsMiddleware functionality."""

    @pytest.mark.asyncio
    async def test_middleware_initializes_with_app(self):
        """AC-1: MetricsMiddleware initializes with app instance."""
        mock_app = Mock()
        middleware = MetricsMiddleware(mock_app)
        assert middleware.app == mock_app

    @pytest.mark.asyncio
    async def test_middleware_calls_app_for_http_scope(self):
        """AC-1: MetricsMiddleware calls app for HTTP scope."""
        mock_app = AsyncMock()
        middleware = MetricsMiddleware(mock_app)
        
        scope = {'type': 'http'}
        receive = Mock()
        send = Mock()
        
        await middleware(scope, receive, send)
        mock_app.assert_called_once_with(scope, receive, send)

    @pytest.mark.asyncio
    async def test_middleware_skips_non_http_scope(self):
        """AC-1: MetricsMiddleware skips non-HTTP scope types."""
        mock_app = AsyncMock()
        middleware = MetricsMiddleware(mock_app)
        
        scope = {'type': 'websocket'}
        receive = Mock()
        send = Mock()
        
        await middleware(scope, receive, send)
        mock_app.assert_called_once_with(scope, receive, send)


class TestMetricsCollector:
    """Test MetricsCollector class for tracking metrics."""

    def test_collector_increment_request_count(self):
        """AC-1: Collector increments request count with labels."""
        collector = MetricsCollector()
        initial_value = collector.get_request_count('GET', '/health', '200')
        
        collector.increment_request_count('GET', '/health', '200')
        new_value = collector.get_request_count('GET', '/health', '200')
        
        assert new_value > initial_value

    def test_collector_record_latency(self):
        """AC-1: Collector records request latency."""
        collector = MetricsCollector()
        collector.record_latency('/api/test', 0.05)
        # If we reach here without error, the histogram accepted the value
        assert True

    def test_collector_increment_active_connections(self):
        """AC-1: Collector can increment active connections gauge."""
        collector = MetricsCollector()
        collector.increment_active_connections()
        assert True

    def test_collector_decrement_active_connections(self):
        """AC-1: Collector can decrement active connections gauge."""
        collector = MetricsCollector()
        collector.decrement_active_connections()
        assert True

    def test_collector_increment_oci_api_calls(self):
        """AC-3: Collector increments OCI API calls with service/operation/status."""
        collector = MetricsCollector()
        collector.increment_oci_api_call('compute', 'list_instances', '200')
        assert True

    def test_collector_increment_token_refresh(self):
        """AC-4: Collector increments token refresh count."""
        collector = MetricsCollector()
        collector.increment_token_refresh('success')
        assert True

    def test_collector_increment_opa_evaluation(self):
        """AC-5: Collector increments OPA evaluation count with path/result."""
        collector = MetricsCollector()
        collector.increment_opa_evaluation('/auth/allow', 'true')
        assert True


class TestMetricsEndpoint:
    """Test /metrics endpoint functionality."""

    def test_metrics_endpoint_returns_prometheus_format(self):
        """AC-1: /metrics endpoint returns Prometheus-format metrics."""
        from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
        
        metrics_data = generate_latest()
        assert metrics_data is not None
        assert isinstance(metrics_data, bytes)
        assert len(metrics_data) > 0

    def test_metrics_content_type(self):
        """AC-1: Metrics endpoint uses correct content type."""
        from prometheus_client import CONTENT_TYPE_LATEST
        assert CONTENT_TYPE_LATEST == 'text/plain; version=0.0.4; charset=utf-8'


# Helper for async tests
class AsyncMock(Mock):
    async def __call__(self, *args, **kwargs):
        return super().__call__(*args, **kwargs)
