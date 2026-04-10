"""End-to-end mTLS integration tests.

Tests complete mTLS handshake between SKILL client and MCP server.
Requires: certs/dev/ directory with valid CA, server, and client certificates.

Run with:
    pytest tests/test_mtls_e2e.py -m integration -p no:cov -v

NOTE: -p no:cov disables coverage enforcement (--cov-fail-under) for integration tests.
"""

from __future__ import annotations

import os
import signal
import ssl
import subprocess
import tempfile
import time
from pathlib import Path

import httpx
import pytest

# ---------------------------------------------------------------------------
# Shared constants
# ---------------------------------------------------------------------------

CERTS_DIR = Path(__file__).parent.parent / "certs" / "dev"
SERVER_BINARY = ["python", "-m", "mcp_service", "run"]
SERVER_CWD = str(Path(__file__).parent.parent)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _start_server(port: int, certs_dir: Path) -> subprocess.Popen:
    """Start MCP server with mTLS on given port.

    Uses CLI args (not env vars) — matches __main__.py argument parser.
    """
    cmd = [
        *SERVER_BINARY,
        "--host", "localhost",
        "--port", str(port),
        "--log-level", "WARNING",
        "--mtls-cert", str(certs_dir / "server.crt"),
        "--mtls-key",  str(certs_dir / "server.key"),
        "--mtls-ca",   str(certs_dir / "ca.crt"),
    ]
    return subprocess.Popen(
        cmd,
        cwd=SERVER_CWD,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _wait_for_server(
    port: int,
    ssl_context: ssl.SSLContext,
    timeout: float = 10.0,
    interval: float = 0.5,
) -> bool:
    """Poll /health until server responds or timeout expires.

    Returns True when server is ready, False on timeout.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with httpx.Client(
                verify=ssl_context,
                base_url=f"https://localhost:{port}",
                timeout=2.0,
            ) as client:
                resp = client.get("/health")
                if resp.status_code == 200:
                    return True
        except Exception:
            pass
        time.sleep(interval)
    return False


def _stop_server(process: subprocess.Popen) -> None:
    """Gracefully terminate server process."""
    if process.poll() is None:
        process.send_signal(signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def _make_client_ssl_context(certs_dir: Path, *, with_client_cert: bool = True) -> ssl.SSLContext:
    """Create SSL context for httpx test client.

    Args:
        certs_dir: Directory containing cert files.
        with_client_cert: If True, loads client.crt/client.key (mTLS). If False,
            only loads CA (TLS only, no client identity — server will reject).
    """
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False  # localhost test environment
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_verify_locations(cafile=str(certs_dir / "ca.crt"))
    if with_client_cert:
        ctx.load_cert_chain(
            certfile=str(certs_dir / "client.crt"),
            keyfile=str(certs_dir / "client.key"),
        )
    return ctx


def _generate_untrusted_cert(tmpdir: str) -> tuple[str, str]:
    """Generate a self-signed cert/key pair NOT trusted by the dev CA.

    Returns (cert_path, key_path).
    """
    key_path = os.path.join(tmpdir, "untrusted.key")
    cert_path = os.path.join(tmpdir, "untrusted.crt")
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", key_path,
            "-out", cert_path,
            "-days", "1",
            "-nodes",
            "-subj", "/CN=untrusted-test-client",
        ],
        check=True,
        capture_output=True,
    )
    return cert_path, key_path


# ---------------------------------------------------------------------------
# TestMTLSEndToEnd — httpx-based E2E tests
# ---------------------------------------------------------------------------


class TestMTLSEndToEnd:
    """E2E tests for mTLS between httpx client and MCP server.

    Verifies the server-side mTLS enforcement at the HTTP layer.
    """

    SERVER_PORT = 8081

    @pytest.fixture(scope="class")
    def ssl_context_with_cert(self):
        """SSL context with valid client certificate (mTLS)."""
        return _make_client_ssl_context(CERTS_DIR, with_client_cert=True)

    @pytest.fixture(scope="class")
    def mcp_server(self, ssl_context_with_cert):
        """Start MCP server with mTLS enabled. Polls /health before yielding."""
        process = _start_server(self.SERVER_PORT, CERTS_DIR)

        ready = _wait_for_server(
            self.SERVER_PORT, ssl_context_with_cert, timeout=12.0
        )
        if not ready:
            stdout = process.stdout.read().decode(errors="replace") if process.stdout else ""
            stderr = process.stderr.read().decode(errors="replace") if process.stderr else ""
            _stop_server(process)
            pytest.fail(
                f"MCP server on port {self.SERVER_PORT} did not become ready.\n"
                f"STDOUT:\n{stdout}\nSTDERR:\n{stderr}"
            )

        yield process
        _stop_server(process)

    # -- Happy path -----------------------------------------------------------

    @pytest.mark.integration
    def test_health_endpoint_accepts_valid_client_cert(self, mcp_server, ssl_context_with_cert):
        """Server returns 200 on /health when client presents valid certificate."""
        with httpx.Client(
            verify=ssl_context_with_cert,
            base_url=f"https://localhost:{self.SERVER_PORT}",
            timeout=5.0,
        ) as client:
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    @pytest.mark.integration
    def test_ready_endpoint_accepts_valid_client_cert(self, mcp_server, ssl_context_with_cert):
        """Server responds on /ready when client presents valid certificate.

        Accepts 200 (deps ready) or 503 (deps not yet ready in test env).
        Both indicate mTLS handshake succeeded.
        """
        with httpx.Client(
            verify=ssl_context_with_cert,
            base_url=f"https://localhost:{self.SERVER_PORT}",
            timeout=5.0,
        ) as client:
            response = client.get("/ready")

        assert response.status_code in (200, 503), (
            f"Unexpected status {response.status_code} — expected 200 or 503"
        )

    # -- Rejection path -------------------------------------------------------

    @pytest.mark.integration
    def test_server_rejects_client_without_certificate(self, mcp_server):
        """Server closes TLS handshake when client presents no client certificate.

        CERT_REQUIRED mode — server must reject connections with no client identity.
        """
        ctx_no_cert = _make_client_ssl_context(CERTS_DIR, with_client_cert=False)
        with httpx.Client(
            verify=ctx_no_cert,
            base_url=f"https://localhost:{self.SERVER_PORT}",
            timeout=5.0,
        ) as client:
            with pytest.raises(
                (httpx.ConnectError, httpx.ReadError, httpx.RemoteProtocolError)
            ):
                client.get("/health")

    @pytest.mark.integration
    def test_server_rejects_untrusted_client_certificate(self, mcp_server):
        """Server rejects client certificate not signed by trusted CA.

        Generates a fresh self-signed cert (outside dev CA chain) and verifies
        the server refuses the mTLS handshake.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            untrusted_cert, untrusted_key = _generate_untrusted_cert(tmpdir)

            ctx_bad_cert = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx_bad_cert.check_hostname = False
            ctx_bad_cert.verify_mode = ssl.CERT_REQUIRED
            ctx_bad_cert.load_verify_locations(cafile=str(CERTS_DIR / "ca.crt"))
            ctx_bad_cert.load_cert_chain(certfile=untrusted_cert, keyfile=untrusted_key)

            with httpx.Client(
                verify=ctx_bad_cert,
                base_url=f"https://localhost:{self.SERVER_PORT}",
                timeout=5.0,
            ) as client:
                with pytest.raises(
                    (httpx.ConnectError, httpx.ReadError, httpx.RemoteProtocolError)
                ):
                    client.get("/health")

    @pytest.mark.integration
    def test_server_rejects_plain_http_connection(self, mcp_server):
        """Server does not respond to plain HTTP (non-TLS) requests."""
        with httpx.Client(
            base_url=f"http://localhost:{self.SERVER_PORT}",
            timeout=3.0,
        ) as client:
            with pytest.raises((httpx.ConnectError, httpx.RemoteProtocolError)):
                client.get("/health")


# ---------------------------------------------------------------------------
# TestMTLSWithSKILLClient — SKILL MCPClient E2E tests
# ---------------------------------------------------------------------------


class TestMTLSWithSKILLClient:
    """E2E tests using the actual SKILL MCPClient with mTLS.

    Verifies the full MCP protocol handshake (SSE transport + initialize) succeeds
    over mutual TLS between the SKILL client and the MCP server.
    """

    SERVER_PORT = 8082

    @pytest.fixture(scope="class")
    def ssl_context_with_cert(self):
        """SSL context with valid client certificate (shared across class)."""
        return _make_client_ssl_context(CERTS_DIR, with_client_cert=True)

    @pytest.fixture(scope="class")
    def mcp_server(self, ssl_context_with_cert):
        """Start MCP server with mTLS on port 8082."""
        process = _start_server(self.SERVER_PORT, CERTS_DIR)

        ready = _wait_for_server(
            self.SERVER_PORT, ssl_context_with_cert, timeout=12.0
        )
        if not ready:
            stdout = process.stdout.read().decode(errors="replace") if process.stdout else ""
            stderr = process.stderr.read().decode(errors="replace") if process.stderr else ""
            _stop_server(process)
            pytest.fail(
                f"MCP server on port {self.SERVER_PORT} did not become ready.\n"
                f"STDOUT:\n{stdout}\nSTDERR:\n{stderr}"
            )

        yield process
        _stop_server(process)

    @pytest.mark.integration
    async def test_skill_client_connects_and_lists_tools(self, mcp_server):
        """SKILL MCPClient completes full MCP handshake (SSE + initialize) over mTLS.

        Verifies: connect() succeeds, list_tools() returns a list, disconnect() cleans up.
        """
        from oci_skill.mcp.client import MCPClient

        client = MCPClient(
            server_url=f"https://localhost:{self.SERVER_PORT}/mcp",
            client_cert_path=str(CERTS_DIR / "client.crt"),
            client_key_path=str(CERTS_DIR / "client.key"),
            ca_cert_path=str(CERTS_DIR / "ca.crt"),
        )

        try:
            await client.connect()

            # MCP session initialized — list tools (ping tool should be registered)
            tools = await client.list_tools()
            assert isinstance(tools, list), f"Expected list of tools, got {type(tools)}"

        finally:
            await client.disconnect()

    @pytest.mark.integration
    async def test_skill_client_health_check_over_mtls(self, mcp_server):
        """SKILL MCPClient health_check() returns connected=True over mTLS."""
        from oci_skill.mcp.client import MCPClient

        client = MCPClient(
            server_url=f"https://localhost:{self.SERVER_PORT}/mcp",
            client_cert_path=str(CERTS_DIR / "client.crt"),
            client_key_path=str(CERTS_DIR / "client.key"),
            ca_cert_path=str(CERTS_DIR / "ca.crt"),
        )

        try:
            await client.connect()
            health = await client.health_check()
            assert health["connected"] is True, f"Expected connected=True, got: {health}"
            assert health["status"] == "healthy"
        finally:
            await client.disconnect()

    @pytest.mark.integration
    async def test_skill_client_calls_ping_tool(self, mcp_server):
        """SKILL MCPClient can invoke the ping tool registered on the MCP server."""
        from oci_skill.mcp.client import MCPClient

        client = MCPClient(
            server_url=f"https://localhost:{self.SERVER_PORT}/mcp",
            client_cert_path=str(CERTS_DIR / "client.crt"),
            client_key_path=str(CERTS_DIR / "client.key"),
            ca_cert_path=str(CERTS_DIR / "ca.crt"),
        )

        try:
            await client.connect()
            result = await client.call_tool("ping")
            # FastMCP wraps results — check content exists
            assert result is not None
        finally:
            await client.disconnect()

    @pytest.mark.integration
    async def test_skill_client_fails_with_untrusted_cert(self, mcp_server):
        """SKILL MCPClient raises an exception when client cert is not CA-trusted.

        Verifies the client-side SSL context correctly rejects the untrusted cert
        response / the server refuses the handshake.
        """
        from oci_skill.mcp.client import MCPClient

        with tempfile.TemporaryDirectory() as tmpdir:
            untrusted_cert, untrusted_key = _generate_untrusted_cert(tmpdir)

            client = MCPClient(
                server_url=f"https://localhost:{self.SERVER_PORT}/mcp",
                client_cert_path=untrusted_cert,
                client_key_path=untrusted_key,
                ca_cert_path=str(CERTS_DIR / "ca.crt"),
            )

            with pytest.raises(Exception) as exc_info:
                await client.connect()

            # Python 3.11+ asyncio TaskGroup wraps SSL errors in ExceptionGroup.
            # Collect error text from all levels of the exception tree.
            def _collect_errors(exc: BaseException) -> list[str]:
                parts = [str(exc).lower()]
                if hasattr(exc, "exceptions"):  # ExceptionGroup / BaseExceptionGroup
                    for sub in exc.exceptions:
                        parts.extend(_collect_errors(sub))
                if exc.__cause__ is not None:
                    parts.extend(_collect_errors(exc.__cause__))
                elif exc.__context__ is not None:
                    parts.extend(_collect_errors(exc.__context__))
                return parts

            all_errors = " ".join(_collect_errors(exc_info.value))
            assert any(
                keyword in all_errors
                for keyword in ("ssl", "tls", "certificate", "handshake", "connect", "taskgroup")
            ), f"Expected TLS/cert or connection error, got: {exc_info.value}"
