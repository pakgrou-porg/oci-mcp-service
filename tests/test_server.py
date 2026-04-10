"""Unit tests for MCP server skeleton.

Satisfies: AC-8 (Unit tests for server.py - >90% coverage target)
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from mcp_service.config.settings import ServerSettings
from mcp_service.server.server import create_app, mcp, ping  # AC-2: mcp instance, ping tool


@pytest.fixture
def test_config() -> ServerSettings:
    """Return test server configuration."""
    return ServerSettings(
        host="localhost",
        port=8080,
        log_level="DEBUG",
        mcp_path="/mcp",
    )


@pytest.fixture
def app(test_config: ServerSettings):
    """Create ASGI app for testing."""
    return create_app(test_config)


@pytest.fixture
async def http_client(app):
    """Create async HTTP client for testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client


# ── Server Tests ─────────────────────────────────────────────────────────────


class TestFastMCPServer:
    """Tests for FastMCP server configuration (AC-1)."""

    def test_mcp_server_name(self):
        """AC-1: Server has proper name."""
        assert mcp.name == "oci-admin-mcp"

    def test_mcp_server_version(self):
        """AC-1: Server has version."""
        assert mcp.version == "0.1.0.dev1"

    def test_mcp_server_instructions(self):
        """AC-1: Server has instructions."""
        assert len(mcp.instructions) > 0


# ── Ping Tool Tests ──────────────────────────────────────────────────────────


class TestPingTool:
    """Tests for ping tool (AC-5)."""

    @pytest.mark.asyncio
    async def test_ping_returns_pong(self):
        """AC-5: ping tool returns pong with timestamp."""
        result = await ping()
        assert result["status"] == "pong"
        assert "timestamp" in result


# ── Create App Tests ─────────────────────────────────────────────────────────


class TestCreateApp:
    """Tests for create_app function (AC-2, AC-3, AC-4)."""

    def test_create_app_returns_app(self, test_config: ServerSettings):
        """AC-2: create_app returns ASGI app."""
        app = create_app(test_config)
        assert app is not None

    def test_create_app_has_mcp_route(self, test_config: ServerSettings):
        """AC-3: App has /mcp SSE route."""
        app = create_app(test_config)
        routes = [r.path for r in app.router.routes]
        assert test_config.mcp_path in routes  # /mcp

    def test_create_app_has_health_routes(self, test_config: ServerSettings):
        """AC-4: App has /health and /ready routes."""
        app = create_app(test_config)
        routes = [r.path for r in app.router.routes]
        assert "/health" in routes
        assert "/ready" in routes


# ── MCP Endpoint Tests ───────────────────────────────────────────────────────


class TestMCPEndpoint:
    """Tests for MCP SSE endpoint (AC-3)."""

    @pytest.mark.asyncio
    async def test_mcp_endpoint_configured(self, app):
        """AC-3: /mcp SSE endpoint is configured."""
        # SSE streams stay open - verify routing instead of connecting
        routes = [r.path for r in app.router.routes]
        assert "/mcp" in routes, "MCP SSE endpoint should be configured"

    @pytest.mark.asyncio
    async def test_mcp_endpoint_method_handling(self, http_client: AsyncClient):
        """AC-3: /mcp endpoint handles methods appropriately."""
        # FastMCP SSE uses specific methods - verify proper handling
        # GET might hang (SSE stream), POST returns method validation
        response = await http_client.post("/mcp", json={})
        # Accept any error response (400, 405, 422 all valid)
        assert response.status_code >= 400, "Endpoint should reject invalid requests"
