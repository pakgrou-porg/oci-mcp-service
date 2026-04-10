"""MCP-1-004: Full Health & Readiness tests.

AC-01 OPAClient async health | AC-02 VaultClient sync health
AC-03 Settings OPA+Vault     | AC-04 /health endpoint
AC-05 /ready endpoint        | AC-06 200/503 logic
AC-07 >80% coverage          | AC-08 global tracking
AC-09 connect/disconnect
"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from aiohttp import web
from mcp_service.opa.client import OPAClient
from mcp_service.vault.client import VaultClient
from mcp_service.config.settings import ServerSettings
from mcp_service.server.health import (
    check_opa_health, check_vault_health,
    health_endpoint, readiness_endpoint,
    get_dependency_status,
)
import mcp_service.server.health as health_mod


@pytest.fixture(autouse=True)
def reset_status():
    health_mod._dependency_status["opa"] = False
    health_mod._dependency_status["vault"] = False
    yield
    health_mod._dependency_status["opa"] = False
    health_mod._dependency_status["vault"] = False


@pytest.fixture
def settings():
    return ServerSettings(opa_url="http://localhost:8181",
                          vault_url="http://localhost:8200",
                          vault_token="test-token")

@pytest.fixture
def opa(settings):
    return OPAClient(settings)

@pytest.fixture
def vault(settings):
    return VaultClient(settings)


# AC-03: Settings

class TestSettings:
    def test_opa_url_default(self):
        assert ServerSettings().opa_url == "http://localhost:8181"

    def test_opa_timeout_default(self):
        assert ServerSettings().opa_timeout == 5.0

    def test_vault_url_default(self):
        assert ServerSettings().vault_url == "http://localhost:8200"

    def test_vault_token_default(self):
        assert ServerSettings().vault_token == "dev-token"

    def test_vault_kv_path_default(self):
        assert ServerSettings().vault_kv_path == "oci-mcp"

    def test_override(self, settings):
        assert settings.vault_token == "test-token"


# AC-01: OPAClient

class TestOPAClient:
    def test_init(self, settings):
        c = OPAClient(settings)
        assert c.opa_url == "http://localhost:8181"
        assert c._session is None

    def test_default_init(self):
        assert OPAClient().opa_url == "http://localhost:8181"

    async def test_connect(self, opa):
        await opa.connect()
        assert opa._session is not None
        await opa.disconnect()

    async def test_disconnect(self, opa):
        await opa.connect()
        await opa.disconnect()
        assert opa._session is None

    async def test_disconnect_safe(self, opa):
        await opa.disconnect()  # no session, must not raise

    async def test_healthy_200(self, opa):
        sess = MagicMock()
        resp = MagicMock()
        resp.status = 200
        sess.get.return_value.__aenter__ = AsyncMock(return_value=resp)
        sess.get.return_value.__aexit__ = AsyncMock(return_value=False)
        opa._session = sess
        assert await opa.is_healthy() is True

    async def test_healthy_non200(self, opa):
        sess = MagicMock()
        resp = MagicMock()
        resp.status = 503
        sess.get.return_value.__aenter__ = AsyncMock(return_value=resp)
        sess.get.return_value.__aexit__ = AsyncMock(return_value=False)
        opa._session = sess
        assert await opa.is_healthy() is False

    async def test_healthy_exception(self, opa):
        sess = MagicMock()
        sess.get.side_effect = Exception("refused")
        opa._session = sess
        assert await opa.is_healthy() is False

    async def test_evaluate_success(self, opa):
        sess = MagicMock()
        resp = MagicMock()
        resp.json = AsyncMock(return_value={"result": True})
        sess.post.return_value.__aenter__ = AsyncMock(return_value=resp)
        sess.post.return_value.__aexit__ = AsyncMock(return_value=False)
        opa._session = sess
        assert await opa.evaluate_policy({}) == {"result": True}

    async def test_evaluate_deny(self, opa):
        sess = MagicMock()
        sess.post.side_effect = Exception("err")
        opa._session = sess
        result = await opa.evaluate_policy({})
        assert result["allowed"] is False


# AC-02: VaultClient (updated for MCP-2-001 factory pattern)

class TestVaultClient:
    """Tests for VaultClient with VaultProvider abstraction (MCP-2-001)."""

    def test_init(self, settings):
        c = VaultClient(settings)
        assert c.settings is not None
        assert c._provider is None

    def test_default_init(self):
        c = VaultClient()
        assert c.settings is not None

    @patch('mcp_service.vault.client.OCIVaultProvider')
    def test_initialize(self, mock_oci_provider, settings):
        c = VaultClient(settings)
        c.initialize()
        mock_oci_provider.assert_called_once()
        assert c._provider is not None

    def test_disconnect(self, settings):
        c = VaultClient(settings)
        c._provider = MagicMock()
        c.disconnect()
        assert c._provider is None

    def test_disconnect_safe_when_not_initialized(self, settings):
        c = VaultClient(settings)
        c.disconnect()  # should not raise

    def test_healthy_no_provider(self, settings):
        c = VaultClient(settings)
        assert c.is_healthy() is False

    @patch('mcp_service.vault.client.OCIVaultProvider')
    def test_healthy_true(self, mock_oci_provider, settings):
        c = VaultClient(settings)
        c.initialize()
        c._provider.get_secret = MagicMock()  # succeeds
        assert c.is_healthy() is True

    @patch('mcp_service.vault.client.OCIVaultProvider')
    def test_healthy_false_on_error(self, mock_oci_provider, settings):
        c = VaultClient(settings)
        c.initialize()
        c._provider.get_secret.side_effect = Exception("network error")
        assert c.is_healthy() is False

    def test_get_secret_raises_if_not_initialized(self, settings):
        c = VaultClient(settings)
        with pytest.raises(RuntimeError, match="not initialized"):
            c.get_secret("p")

    def test_put_secret_raises_if_not_initialized(self, settings):
        c = VaultClient(settings)
        with pytest.raises(RuntimeError, match="not initialized"):
            c.put_secret("p", {"k": "v"})


# AC-04: /health

class TestHealthEndpoint:
    async def test_always_200(self):
        r = await health_endpoint(MagicMock(spec=web.Request))
        assert r.status_code == 200

    async def test_body(self):
        r = await health_endpoint(MagicMock(spec=web.Request))
        body = json.loads(r.body)
        assert body["status"] == "healthy"
        assert "timestamp" in body

    async def test_json(self):
        r = await health_endpoint(MagicMock(spec=web.Request))
        assert "application/json" in r.media_type


# AC-05, AC-06: /ready

class TestReadinessEndpoint:
    async def test_200_all_up(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=True)
        vault.is_healthy = MagicMock(return_value=True)
        r = await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        assert r.status_code == 200

    async def test_503_opa_down(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=False)
        vault.is_healthy = MagicMock(return_value=True)
        r = await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        assert r.status_code == 503

    async def test_503_vault_down(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=True)
        vault.is_healthy = MagicMock(return_value=False)
        r = await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        assert r.status_code == 503

    async def test_503_both_down(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=False)
        vault.is_healthy = MagicMock(return_value=False)
        r = await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        assert r.status_code == 503

    async def test_body_checks(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=True)
        vault.is_healthy = MagicMock(return_value=True)
        r = await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        body = json.loads(r.body)
        assert body["ready"] is True
        assert body["checks"]["opa"] is True
        assert body["checks"]["vault"] is True

    async def test_body_partial(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=False)
        vault.is_healthy = MagicMock(return_value=True)
        r = await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        body = json.loads(r.body)
        assert body["ready"] is False
        assert body["checks"]["opa"] is False
        assert body["checks"]["vault"] is True


# AC-08: Global tracking

class TestDependencyTracking:
    async def test_global_updated(self, opa, vault):
        opa.is_healthy = AsyncMock(return_value=True)
        vault.is_healthy = MagicMock(return_value=False)
        await readiness_endpoint(MagicMock(spec=web.Request), opa, vault)
        s = get_dependency_status()
        assert s["opa"] is True
        assert s["vault"] is False

    async def test_global_tracks_changes(self, opa, vault):
        req = MagicMock(spec=web.Request)
        opa.is_healthy = AsyncMock(return_value=False)
        vault.is_healthy = MagicMock(return_value=True)
        await readiness_endpoint(req, opa, vault)
        assert get_dependency_status()["opa"] is False
        opa.is_healthy = AsyncMock(return_value=True)
        await readiness_endpoint(req, opa, vault)
        assert get_dependency_status()["opa"] is True

    def test_returns_copy(self):
        health_mod._dependency_status["opa"] = True
        copy = get_dependency_status()
        copy["opa"] = False
        assert health_mod._dependency_status["opa"] is True


# Helpers

class TestCheckHelpers:
    async def test_opa_true(self, opa):
        opa.is_healthy = AsyncMock(return_value=True)
        assert await check_opa_health(opa) is True

    async def test_opa_false(self, opa):
        opa.is_healthy = AsyncMock(return_value=False)
        assert await check_opa_health(opa) is False

    async def test_vault_true(self, vault):
        vault.is_healthy = MagicMock(return_value=True)
        assert await check_vault_health(vault) is True

    async def test_vault_false(self, vault):
        vault.is_healthy = MagicMock(return_value=False)
        assert await check_vault_health(vault) is False
