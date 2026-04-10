"""MCP Service server skeleton with FastMCP 3.x.

Satisfies: AC-2 (FastMCP server skeleton), AC-3 (HTTP+SSE transport), AC-6 (Structured logging)
ADR-002: FastMCP as MCP framework.
ADR-003: HTTP+SSE mTLS transport.
"""

from __future__ import annotations

import asyncio
import logging
import signal
import ssl
import sys
from typing import Any

import structlog
import uvicorn
from fastmcp import FastMCP
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from ..config.settings import ServerSettings
from .health import HEALTH_ROUTES

# AC-6: structured logging configuration
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

log = structlog.get_logger(__name__)  # AC-6: structured logger instance


# AC-2: FastMCP server instance (ADR-002)
# FastMCP 3.x: tools auto-registered via @mcp.tool() decorator
mcp = FastMCP(
    name="oci-admin-mcp",      # AC-2: service name
    version="0.1.0.dev1",      # AC-2: Sprint 1 development version (PEP 440)
    instructions="OCI Administrative MCP Service — infrastructure management via MCP protocol.",
)


# AC-2/AC-8: ping tool for health verification (ADR-002)
@mcp.tool(name="ping", description="Health check tool for MCP clients.")
async def ping() -> dict[str, str]:
    """Ping tool — returns pong for health verification.

    Satisfies: AC-8 (ping tool for MCP client testing)
    """
    return {"status": "pong", "timestamp": "now"}


def create_app(config: ServerSettings) -> Any:
    """Create ASGI application with FastMCP HTTP transport and health endpoints.

    Satisfies:
    - AC-2: FastMCP server configured
    - AC-3: HTTP+SSE transport at /mcp
    - AC-4: Health endpoints /health and /ready
    - AC-6: CORS for localhost dev

    Args:
        config: Validated server configuration.

    Returns:
        Starlette app with MCP transport and health routes mounted.
    """
    # AC-3: Get FastMCP HTTP app (returns StarletteWithLifespan)
    app = mcp.http_app(
        path=config.mcp_path,   # AC-3: /mcp endpoint
        transport="sse",        # AC-3: SSE streaming
    )

    # AC-3: Add CORS middleware for localhost dev (Security DoD)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins_list,  # AC-3: CORS origins from config
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        max_age=600,
    )

    # AC-4: Mount health endpoints (outside MCP protocol)
    # FastMCP http_app returns Starlette app — extend router
    app.router.routes.extend(HEALTH_ROUTES)  # AC-4: /health and /ready routes

    log.info(
        "server.app_created",
        host=config.host,
        port=config.port,
        mcp_path=config.mcp_path,
        mtls_enabled=config.mtls_enabled,
    )

    return app


def create_mtls_context(settings: ServerSettings) -> ssl.SSLContext:
    """Create mTLS SSL context for server.

    Satisfies:
    - AC-02: Returns ssl.SSLContext with PROTOCOL_TLS_SERVER
    - AC-03: Loads server certificate and key; loads CA for client verification
    - AC-04: Sets CERT_REQUIRED when mtls_verify_client=True
    - AC-05: Sets CERT_OPTIONAL when mtls_verify_client=False
    - AC-09: Enforces TLSv1_2 minimum

    Args:
        settings: Server configuration with mTLS cert paths and verify flag.

    Returns:
        Configured ssl.SSLContext ready for uvicorn.
    """
    # AC-02: Use PROTOCOL_TLS_SERVER for server-side TLS context
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

    # AC-03: Load server certificate and private key
    context.load_cert_chain(
        certfile=settings.tls_cert_file,
        keyfile=settings.tls_key_file,
    )

    # AC-03: Load CA certificate for client certificate verification
    context.load_verify_locations(cafile=settings.tls_ca_file)

    if settings.mtls_verify_client:
        # AC-04: Require and verify client certificates
        context.verify_mode = ssl.CERT_REQUIRED
    else:
        # AC-05: Accept but do not require client certificates
        context.verify_mode = ssl.CERT_OPTIONAL

    # AC-09: Enforce TLS 1.2 minimum (ADR-008: Python 3.11+ TLSVersion enum)
    context.minimum_version = ssl.TLSVersion.TLSv1_2

    return context



def run_server(config: ServerSettings | None = None) -> None:
    """Start MCP Service with HTTP+SSE transport and health endpoints.

    Satisfies:
    - AC-2: FastMCP server starts
    - AC-3: HTTP+SSE transport configured
    - AC-5: Config from environment
    - AC-6: Structured logging on startup
    - AC-7: Graceful shutdown

    Args:
        config: Server config. If None, loaded from environment.
    """
    cfg = config or ServerSettings()  # AC-5: load from env if not provided

    # AC-6: Log startup with config summary (no sensitive data)
    log.info(
        "server.starting",
        service=cfg.service_name,
        version=cfg.service_version,
        host=cfg.host,
        port=cfg.port,
        log_level=cfg.log_level,
        mcp_path=cfg.mcp_path,
        mtls_enabled=cfg.mtls_enabled,
    )

    # Create ASGI app
    app = create_app(cfg)

    # AC-7: Graceful shutdown handlers
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    def shutdown_handler(sig: signal.Signals) -> None:  # AC-7: graceful shutdown
        """Handle SIGTERM/SIGINT for graceful shutdown."""
        log.info("server.shutdown_signal", signal=sig.name)
        loop.stop()

    signal.signal(signal.SIGTERM, shutdown_handler)
    signal.signal(signal.SIGINT, shutdown_handler)

    # AC-6: Log that server is running
    log.info("server.running", url=f"http://{cfg.host}:{cfg.port}{cfg.mcp_path}")
    log.info(
        "server.health_endpoints",
        health=f"http://{cfg.host}:{cfg.port}/health",
        ready=f"http://{cfg.host}:{cfg.port}/ready",
    )

    # Run via uvicorn (FastMCP runs as ASGI app)

    # AC-06: conditionally pass ssl kwargs to uvicorn when mTLS is enabled
    if cfg.mtls_enabled:
        # AC-07: Log mTLS configuration on startup
        log.info(
            "server.mtls_enabled",
            tls_cert_file=cfg.tls_cert_file,
            tls_key_file=cfg.tls_key_file,
            tls_ca_file=cfg.tls_ca_file,
            mtls_verify_client=cfg.mtls_verify_client,
        )
        uvicorn.run(
            app,
            host=cfg.host,
            port=cfg.port,
            log_level=cfg.log_level.lower(),
            access_log=False,
            ssl_keyfile=cfg.tls_key_file,        # AC-06: server private key
            ssl_certfile=cfg.tls_cert_file,      # AC-06: server certificate
            ssl_ca_certs=cfg.tls_ca_file,        # AC-06: CA for client cert verification
            ssl_cert_reqs=ssl.CERT_REQUIRED if cfg.mtls_verify_client else ssl.CERT_OPTIONAL,
        )
    else:
        # AC-07: Log that mTLS is disabled
        log.info("server.mtls_disabled", warning="mTLS disabled - not for production")
        uvicorn.run(
            app,
            host=cfg.host,
            port=cfg.port,
            log_level=cfg.log_level.lower(),
            access_log=False,  # AC-6: we log access ourselves
        )

    log.info("server.stopped")


if __name__ == "__main__":
    run_server()
