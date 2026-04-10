"""Health and readiness endpoints for the MCP Service.

Satisfies: AC-4 (/health and /ready endpoints)
ADR-001: Health endpoints are outside MCP protocol (infrastructure concern).
MCP-1-004: OPA + Vault readiness wired into /ready.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

if TYPE_CHECKING:
    from ..opa.client import OPAClient
    from ..vault.client import VaultClient

# AC-08: Global dependency status tracked across requests
_dependency_status: dict[str, bool] = {
    "opa": False,    # updated by check_opa_health / set_dependency_ready
    "vault": False,  # updated by check_vault_health / set_dependency_ready
}


def set_dependency_ready(name: str, ready: bool) -> None:
    """Mark a dependency as ready or not-ready (called by init code)."""
    _dependency_status[name] = ready


def get_dependency_status() -> dict:
    """Return copy of current dependency status. AC-08"""
    return dict(_dependency_status)


async def check_opa_health(opa_client: "OPAClient") -> bool:
    """Check OPA health via client. AC-01"""
    return await opa_client.is_healthy()


async def check_vault_health(vault_client: "VaultClient") -> bool:
    """Check Vault health via client. AC-02"""
    return vault_client.is_healthy()


def _request_id(request: Request) -> str:
    """Return X-Request-ID from request headers or generate a new UUID."""
    return request.headers.get("X-Request-ID", str(uuid.uuid4()))


async def health_endpoint(request: Request) -> JSONResponse:
    """Liveness endpoint — returns 200 OK when the server process is running.

    AC-04: GET /health returns {status: healthy, timestamp: ...}
    """
    request_id = _request_id(request)
    body: dict[str, Any] = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    return JSONResponse(
        content=body,
        status_code=200,
        headers={"X-Request-ID": request_id},
    )


async def readiness_endpoint(
    request: Request,
    opa_client: "OPAClient",
    vault_client: "VaultClient",
) -> JSONResponse:
    """Readiness endpoint — checks OPA + Vault, returns 200/503. AC-05, AC-06

    Actively checks OPA and Vault health on each call.
    Updates global _dependency_status. AC-08
    """
    opa_healthy = await check_opa_health(opa_client)
    vault_healthy = await check_vault_health(vault_client)

    # AC-08: update global dependency status
    _dependency_status["opa"] = opa_healthy
    _dependency_status["vault"] = vault_healthy

    all_ready = opa_healthy and vault_healthy

    return JSONResponse(
        content={
            "ready": all_ready,
            "checks": dict(_dependency_status),
        },
        status_code=200 if all_ready else 503,
    )


async def ready_endpoint(request: Request) -> JSONResponse:
    """Readiness endpoint (static) — reads from _dependency_status. AC-05, AC-06"""
    request_id = _request_id(request)
    checks = dict(_dependency_status)
    all_ready = all(checks.values())
    body: dict[str, Any] = {
        "ready": all_ready,
        "checks": checks,
    }
    return JSONResponse(
        content=body,
        status_code=200 if all_ready else 503,
        headers={"X-Request-ID": request_id},
    )


# Starlette routes for health endpoints (mounted outside MCP protocol)
HEALTH_ROUTES: list[Route] = [
    Route("/health", health_endpoint, methods=["GET"]),
    Route("/ready", ready_endpoint, methods=["GET"]),
]
