"""Unit tests for health and readiness endpoints.

Satisfies: AC-8 (Unit tests for /health and /ready endpoints)
Coverage target: >80% for health.py
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from mcp_service.config.settings import ServerSettings
from mcp_service.server.health import (
    _dependency_status,
    health_endpoint,
    ready_endpoint,
    set_dependency_ready,
)
from mcp_service.server.server import create_app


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


# ── Health Endpoint Tests ────────────────────────────────────────────────────


class TestHealthEndpoint:
    """Tests for GET /health endpoint (AC-4)."""

    @pytest.mark.asyncio
    async def test_health_returns_200(self, http_client: AsyncClient):
        """AC-4: /health returns 200 OK when server is running."""
        response = await http_client.get("/health")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_health_returns_healthy_status(self, http_client: AsyncClient):
        """AC-4: /health returns {status: healthy, timestamp: ...}."""
        response = await http_client.get("/health")
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data

    @pytest.mark.asyncio
    async def test_health_returns_x_request_id(self, http_client: AsyncClient):
        """AC-4: /health includes X-Request-ID header for tracing."""
        response = await http_client.get("/health")
        assert "x-request-id" in response.headers

    @pytest.mark.asyncio
    async def test_health_with_custom_request_id(self, http_client: AsyncClient):
        """AC-4: /health echoes X-Request-ID if provided."""
        custom_id = "test-trace-12345"
        response = await http_client.get(
            "/health",
            headers={"X-Request-ID": custom_id},
        )
        assert response.headers["x-request-id"] == custom_id


# ── Readiness Endpoint Tests ────────────────────────────────────────────────


class TestReadyEndpoint:
    """Tests for GET /ready endpoint (AC-4)."""

    @pytest.fixture(autouse=True)
    def reset_dependency_status(self):
        """Reset dependency status before each test."""
        _dependency_status.clear()
        _dependency_status.update({"opa": False, "vault": False})
        yield
        _dependency_status.clear()
        _dependency_status.update({"opa": False, "vault": False})

    @pytest.mark.asyncio
    async def test_ready_returns_503_when_deps_not_ready(self, http_client: AsyncClient):
        """AC-4: /ready returns 503 until OPA + Vault initialised."""
        response = await http_client.get("/ready")
        assert response.status_code == 503

    @pytest.mark.asyncio
    async def test_ready_returns_checks_map(self, http_client: AsyncClient):
        """AC-4: /ready returns {ready: false, checks: {opa, vault}}."""
        response = await http_client.get("/ready")
        data = response.json()
        assert "ready" in data
        assert data["ready"] is False
        assert "checks" in data
        assert "opa" in data["checks"]
        assert "vault" in data["checks"]

    @pytest.mark.asyncio
    async def test_ready_returns_200_when_all_deps_ready(self, http_client: AsyncClient):
        """AC-4: /ready returns 200 when all dependencies available."""
        set_dependency_ready("opa", True)
        set_dependency_ready("vault", True)
        response = await http_client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["ready"] is True

    @pytest.mark.asyncio
    async def test_ready_returns_x_request_id(self, http_client: AsyncClient):
        """AC-4: /ready includes X-Request-ID header."""
        response = await http_client.get("/ready")
        assert "x-request-id" in response.headers


# ── Dependency Status Tests ─────────────────────────────────────────────────


class TestDependencyStatus:
    """Tests for set_dependency_ready function."""

    def test_set_dependency_ready_updates_status(self):
        """Verify set_dependency_ready updates internal state."""
        set_dependency_ready("opa", True)
        assert _dependency_status["opa"] is True

    def test_set_dependency_ready_can_unset(self):
        """Verify set_dependency_ready can mark dep as not-ready."""
        set_dependency_ready("vault", True)
        set_dependency_ready("vault", False)
        assert _dependency_status["vault"] is False

    def test_set_dependency_ready_adds_new_dep(self):
        """Verify set_dependency_ready works for unknown dependencies."""
        set_dependency_ready("database", True)
        assert _dependency_status["database"] is True
