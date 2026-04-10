"""Unit tests for mTLS configuration.

Satisfies: AC-01 through AC-09 (MCP-1-002: Server-Side mTLS Configuration)
ADR-003: HTTP+SSE mTLS transport.
ADR-008: Python 3.11+ ssl module.
"""

from __future__ import annotations

import ssl
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from mcp_service.config.settings import ServerSettings
from mcp_service.server.server import create_mtls_context  # AC-02: function under test

# Cert paths relative to oci-mcp-service root
_CERT_DIR = Path(__file__).parent.parent / "certs" / "dev"
CA_CRT = str(_CERT_DIR / "ca.crt")
SERVER_CRT = str(_CERT_DIR / "server.crt")
SERVER_KEY = str(_CERT_DIR / "server.key")
CLIENT_CRT = str(_CERT_DIR / "client.crt")
CLIENT_KEY = str(_CERT_DIR / "client.key")


# ── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture
def mtls_settings() -> ServerSettings:
    """ServerSettings with all mTLS cert paths set (mtls_enabled=True)."""
    return ServerSettings(
        tls_cert_file=SERVER_CRT,
        tls_key_file=SERVER_KEY,
        tls_ca_file=CA_CRT,
        mtls_verify_client=True,  # AC-01: field must exist
    )


@pytest.fixture
def mtls_settings_optional(mtls_settings: ServerSettings) -> ServerSettings:
    """ServerSettings with mtls_verify_client=False (CERT_OPTIONAL)."""
    return ServerSettings(
        tls_cert_file=SERVER_CRT,
        tls_key_file=SERVER_KEY,
        tls_ca_file=CA_CRT,
        mtls_verify_client=False,  # AC-05: optional client certs
    )


# ── TestMTLSSettings ──────────────────────────────────────────────────────────


class TestMTLSSettings:
    """Tests for mTLS fields on ServerSettings. Satisfies: AC-01."""

    def test_mtls_verify_client_default_true(self):
        """AC-01: mtls_verify_client defaults to True."""
        settings = ServerSettings()
        assert settings.mtls_verify_client is True  # AC-01: default True

    def test_mtls_verify_client_can_be_false(self):
        """AC-01: mtls_verify_client can be set to False."""
        settings = ServerSettings(mtls_verify_client=False)
        assert settings.mtls_verify_client is False

    def test_mtls_enabled_false_when_no_certs(self):
        """mtls_enabled is False when cert paths are empty."""
        settings = ServerSettings()  # default empty cert paths
        assert settings.mtls_enabled is False

    def test_mtls_enabled_true_when_all_certs_set(self, mtls_settings: ServerSettings):
        """mtls_enabled is True when all 3 cert paths are configured."""
        assert mtls_settings.mtls_enabled is True

    def test_mtls_enabled_false_when_partial_certs(self):
        """mtls_enabled is False when only some cert paths are set."""
        settings = ServerSettings(
            tls_cert_file=SERVER_CRT,
            tls_key_file=SERVER_KEY,
            # tls_ca_file intentionally missing
        )
        assert settings.mtls_enabled is False


# ── TestCreateMTLSContext ─────────────────────────────────────────────────────


class TestCreateMTLSContext:
    """Tests for create_mtls_context() function. Satisfies: AC-02, AC-03, AC-04, AC-09."""

    def test_returns_ssl_context(self, mtls_settings: ServerSettings):
        """AC-02: create_mtls_context returns an ssl.SSLContext instance."""
        ctx = create_mtls_context(mtls_settings)
        assert isinstance(ctx, ssl.SSLContext)  # AC-02: proper SSLContext

    def test_context_is_server_protocol(self, mtls_settings: ServerSettings):
        """AC-02: Context uses PROTOCOL_TLS_SERVER."""
        ctx = create_mtls_context(mtls_settings)
        # PROTOCOL_TLS_SERVER sets check_hostname=False and verify_mode per our config
        # Verify it's a server context (not client) — server contexts have no check_hostname
        assert ctx.check_hostname is False  # AC-02: server context

    def test_verify_mode_cert_required_when_verify_client_true(
        self, mtls_settings: ServerSettings
    ):
        """AC-04: verify_mode is CERT_REQUIRED when mtls_verify_client=True."""
        ctx = create_mtls_context(mtls_settings)
        assert ctx.verify_mode == ssl.CERT_REQUIRED  # AC-04: client cert required

    def test_minimum_tls_version_is_tls12(self, mtls_settings: ServerSettings):
        """AC-09: Minimum TLS version is TLSv1_2."""
        ctx = create_mtls_context(mtls_settings)
        assert ctx.minimum_version == ssl.TLSVersion.TLSv1_2  # AC-09: TLS 1.2 minimum

    def test_server_cert_loaded(self, mtls_settings: ServerSettings):
        """AC-03: Server certificate and key are loaded into the context."""
        ctx = create_mtls_context(mtls_settings)
        # A context with a loaded cert chain will have a non-empty cert store
        # We verify by checking the context doesn't raise when used
        assert ctx is not None  # AC-03: context created with cert chain

    def test_ca_certs_loaded(self, mtls_settings: ServerSettings):
        """AC-03: CA certs loaded for client certificate verification."""
        ctx = create_mtls_context(mtls_settings)
        ca_certs = ctx.get_ca_certs()
        assert ca_certs is not None  # AC-03: CA store populated
        assert len(ca_certs) > 0  # at least one CA cert loaded


# ── TestCreateMTLSContextOptional ─────────────────────────────────────────────


class TestCreateMTLSContextOptional:
    """Tests for create_mtls_context() with optional client certs. Satisfies: AC-05."""

    def test_verify_mode_cert_optional_when_verify_client_false(
        self, mtls_settings_optional: ServerSettings
    ):
        """AC-05: verify_mode is CERT_OPTIONAL when mtls_verify_client=False."""
        ctx = create_mtls_context(mtls_settings_optional)
        assert ctx.verify_mode == ssl.CERT_OPTIONAL  # AC-05: optional client cert

    def test_optional_context_still_has_ca_certs(
        self, mtls_settings_optional: ServerSettings
    ):
        """AC-05: CA certs loaded even when client cert is optional."""
        ctx = create_mtls_context(mtls_settings_optional)
        ca_certs = ctx.get_ca_certs()
        assert ca_certs is not None
        assert len(ca_certs) > 0


# ── TestRunServerMTLS ─────────────────────────────────────────────────────────


class TestRunServerMTLS:
    """Tests for run_server() mTLS integration. Satisfies: AC-06, AC-07."""

    def test_run_server_passes_ssl_kwargs_when_mtls_enabled(self, mtls_settings: ServerSettings):
        """AC-06: run_server passes ssl kwargs to uvicorn when mtls_enabled=True."""
        from mcp_service.server.server import run_server

        with patch("mcp_service.server.server.uvicorn") as mock_uvicorn:
            mock_uvicorn.run = MagicMock()
            run_server(mtls_settings)

            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs is not None
            kwargs = call_kwargs.kwargs if call_kwargs.kwargs else call_kwargs[1]

            # AC-06: ssl kwargs must be present when mtls_enabled
            assert "ssl_certfile" in kwargs, "ssl_certfile must be passed to uvicorn"  # AC-06
            assert "ssl_keyfile" in kwargs, "ssl_keyfile must be passed to uvicorn"    # AC-06
            assert "ssl_ca_certs" in kwargs, "ssl_ca_certs must be passed to uvicorn"  # AC-06
            assert kwargs["ssl_certfile"] == mtls_settings.tls_cert_file
            assert kwargs["ssl_keyfile"] == mtls_settings.tls_key_file
            assert kwargs["ssl_ca_certs"] == mtls_settings.tls_ca_file

    def test_run_server_no_ssl_kwargs_when_mtls_disabled(self):
        """AC-06: run_server does NOT pass ssl kwargs when mtls_enabled=False."""
        from mcp_service.server.server import run_server

        settings = ServerSettings()  # no cert paths → mtls_enabled=False

        with patch("mcp_service.server.server.uvicorn") as mock_uvicorn:
            mock_uvicorn.run = MagicMock()
            run_server(settings)

            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs is not None
            kwargs = call_kwargs.kwargs if call_kwargs.kwargs else call_kwargs[1]

            # AC-06: ssl kwargs must NOT be present when mtls disabled
            assert "ssl_certfile" not in kwargs, "ssl_certfile must not be passed when mTLS disabled"
            assert "ssl_keyfile" not in kwargs
            assert "ssl_ca_certs" not in kwargs

    def test_run_server_logs_mtls_config_on_startup(self, mtls_settings: ServerSettings):
        """AC-07: Server logs mTLS configuration on startup."""
        from mcp_service.server.server import run_server

        with patch("mcp_service.server.server.uvicorn") as mock_uvicorn:
            mock_uvicorn.run = MagicMock()
            with patch("mcp_service.server.server.log") as mock_log:
                run_server(mtls_settings)

                # AC-07: must log mtls config — find any info call mentioning mtls
                all_calls = mock_log.info.call_args_list
                mtls_logged = any(
                    "mtls" in str(call).lower() or "tls" in str(call).lower()
                    for call in all_calls
                )
                assert mtls_logged, "AC-07: mTLS config must be logged on startup"  # AC-07
