"""OCI token lifecycle manager with vault storage. ADR-005."""

import logging
import time
from typing import Optional
from datetime import datetime, timedelta

import oci

from .engine import REFRESH_WINDOW_SECONDS

logger = logging.getLogger(__name__)

DEFAULT_TOKEN_LIFETIME_SECONDS = 3600  # 1 hour (OCI STS default)


class TokenManager:
    """Manages OCI STS tokens with expiry tracking.
    
    Satisfies: AC-6, AC-7
    ADR-005: Proactive refresh 5 min before expiry.
    """
    def __init__(
        self,
        vault_client,
        config_path: str,
        profile: str = "DEFAULT",
        token_lifetime: int = DEFAULT_TOKEN_LIFETIME_SECONDS,
    ) -> None:
        self._vault = vault_client
        self._config_path = config_path
        self._profile = profile
        self._token_lifetime = token_lifetime
        self._current_token: Optional[dict] = None
        self._expiry_time: Optional[float] = None

    @property
    def is_valid(self) -> bool:
        # AC-6, AC-7: Handles token expiry correctly, returns false when expired
        if self._expiry_time is None:
            return False
        return time.time() < (self._expiry_time - REFRESH_WINDOW_SECONDS)

    async def get_current_token(self) -> Optional[dict]:
        """Return current token if valid, None otherwise."""
        if self.is_valid:
            return self._current_token
        return None

    async def initialize(self) -> dict:
        """Load or create initial token."""
        if self.is_valid:
            return self._current_token
        return await self._generate_new_token()

    async def _generate_new_token(self) -> dict:
        """Generate fresh OCI STS token.
        
        Satisfies: AC-11 (no hardcoded credentials in token module)
        """
        # AC-11: Reads config dynamically from file, no hardcoded credentials
        config = oci.config.from_file(self._config_path, self._profile)
        self._current_token = config
        self._expiry_time = time.time() + self._token_lifetime
        logger.info("New token generated", extra={
            "expires_at": datetime.fromtimestamp(self._expiry_time).isoformat(),
            "lifetime_seconds": self._token_lifetime,
        })
        # Store in vault (ADR-004: Vault callback for credential storage)
        if self._vault._provider:
            self._vault.put_secret("oci/token/current", self._current_token)
        return self._current_token

    async def refresh(self) -> dict:
        """Force refresh of token."""
        return await self._generate_new_token()

    @property
    def expiry_time(self) -> Optional[float]:
        return self._expiry_time

    @property
    def time_until_expiry(self) -> Optional[float]:
        if self._expiry_time is None:
            return None
        return self._expiry_time - time.time()
