"""Token service combining engine + manager. ADR-005."""

import asyncio
import logging
from typing import Optional

from .engine import ProactiveRefreshEngine
from .manager import TokenManager

logger = logging.getLogger(__name__)


class TokenService:
    """High-level token service with background refresh.
    
    Satisfies: AC-8, AC-9, AC-10
    ADR-005: Combines TokenManager + ProactiveRefreshEngine.
    """
    def __init__(self, vault_client, config_path: str, profile: str = "DEFAULT") -> None:
        # AC-8: TokenService combines engine + manager
        self._manager = TokenManager(vault_client, config_path, profile)
        self._engine = ProactiveRefreshEngine(
            refresh_fn=self._manager.refresh,
            get_expiry_fn=lambda: self._manager.expiry_time,
            on_refresh_fn=self._on_refresh_callback,
        )

    async def start(self) -> None:
        """Initialize token and start refresh engine.
        
        Satisfies: AC-9 (start initializes token and starts engine)
        """
        await self._manager.initialize()
        await self._engine.start()
        logger.info("TokenService started")

    async def stop(self) -> None:
        """Stop refresh engine."""
        await self._engine.stop()
        logger.info("TokenService stopped")

    async def get_token(self) -> Optional[dict]:
        """Get current valid token."""
        return await self._manager.get_current_token()

    async def _on_refresh_callback(self, credentials: dict) -> None:
        """Called by engine after each refresh."""
        logger.info("Token refresh callback executed")

    @property
    def stats(self) -> dict:
        """Return combined service statistics."""
        return {
            "token_valid": self._manager.is_valid,
            "time_until_expiry": self._manager.time_until_expiry,
            "engine": self._engine.stats,
        }
