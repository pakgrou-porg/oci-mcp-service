"""OPA sidecar client for policy enforcement.

ADR-006: OPA sidecar <5ms latency, default deny.
Satisfies: AC-01 (OPAClient async health check), AC-09 (connect/disconnect)
"""

import aiohttp
from typing import Optional
from ..config.settings import ServerSettings


class OPAClient:
    """Async OPA sidecar client. Satisfies: AC-01, AC-09"""

    def __init__(self, settings: Optional[ServerSettings] = None):
        # AC-01: OPAClient class instantiated with settings
        self.settings = settings or ServerSettings()
        self.opa_url = self.settings.opa_url
        self._session: Optional[aiohttp.ClientSession] = None

    async def connect(self) -> None:
        """Initialize OPA aiohttp session. AC-09"""
        self._session = aiohttp.ClientSession()

    async def disconnect(self) -> None:
        """Close OPA session. AC-09"""
        if self._session:
            await self._session.close()
            self._session = None

    async def is_healthy(self) -> bool:
        """Check OPA health endpoint. AC-01

        Returns True if OPA returns HTTP 200, False otherwise.
        """
        try:
            async with self._session.get(
                f"{self.opa_url}/health",
                timeout=aiohttp.ClientTimeout(total=2),
            ) as response:
                return response.status == 200
        except Exception:
            return False

    async def evaluate_policy(self, policy_input: dict) -> dict:
        """Evaluate policy via OPA REST API. ADR-006: default deny on error."""
        try:
            async with self._session.post(
                f"{self.opa_url}/v1/data/oci/allow",
                json=policy_input,
                timeout=aiohttp.ClientTimeout(total=5),
            ) as response:
                return await response.json()
        except Exception as e:
            return {"error": str(e), "allowed": False}
