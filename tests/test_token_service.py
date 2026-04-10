"""Token service tests. ADR-005."""

import pytest
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
import time

from mcp_service.token.engine import ProactiveRefreshEngine, REFRESH_WINDOW_SECONDS
from mcp_service.token.manager import TokenManager
from mcp_service.token.service import TokenService

pytestmark = pytest.mark.asyncio


class TestProactiveRefreshEngine:
    """ADR-005: Token refresh engine tests.
    
    Satisfies: AC-1, AC-2, AC-3, AC-4, AC-5
    """
    
    async def test_start_stop(self):
        refresh_fn = AsyncMock(return_value={"token": "xyz"})
        get_expiry = lambda: time.time() + 3600
        engine = ProactiveRefreshEngine(
            refresh_fn=refresh_fn,
            get_expiry_fn=get_expiry,
            interval_override=1,  # 1 second for fast test
        )
        await engine.start()
        assert engine._running is True
        assert engine.stats["running"] is True
        
        await asyncio.sleep(0.1)
        await engine.stop()
        assert engine._running is False
    
    async def test_on_refresh_callback(self):
        callback = AsyncMock()
        refresh_fn = AsyncMock(return_value={"k": "v"})
        engine = ProactiveRefreshEngine(
            refresh_fn=refresh_fn,
            get_expiry_fn=lambda: time.time() + 3600,
            on_refresh_fn=callback,
            interval_override=1,
        )
        await engine.start()
        callback.assert_called_once_with({"k": "v"})
        await engine.stop()
    
    async def test_error_tracking(self):
        refresh_fn = AsyncMock(side_effect=Exception("network err"))
        engine = ProactiveRefreshEngine(
            refresh_fn=refresh_fn,
            get_expiry_fn=lambda: time.time() + 3600,
            interval_override=1,
        )
        await engine.start()
        assert engine.stats["error_count"] >= 1
        assert "network err" in engine.stats["last_error"]
        await engine.stop()


class TestTokenManager:
    """ADR-005: Token lifecycle tests.
    
    Satisfies: AC-6, AC-7
    """
    
    @patch('mcp_service.token.manager.REFRESH_WINDOW_SECONDS', 10)
    async def test_initialize_creates_token(self):
        vault = MagicMock()
        mgr = TokenManager(vault, "oci_config", token_lifetime=60)
        with patch("mcp_service.token.manager.oci.config.from_file") as mock_cfg:
            mock_cfg.return_value = {"user": "test"}
            token = await mgr.initialize()
        assert token is not None
        assert mgr.is_valid is True
    
    @patch('mcp_service.token.manager.REFRESH_WINDOW_SECONDS', 0)
    async def test_token_expiry(self):
        vault = MagicMock()
        mgr = TokenManager(vault, "oci_config", token_lifetime=1)  # 1 sec
        with patch("mcp_service.token.manager.oci.config.from_file") as mock_cfg:
            mock_cfg.return_value = {"user": "test"}
            await mgr.initialize()
        assert mgr.is_valid is True
        await asyncio.sleep(2)  # exceed 1 sec expiry
        assert mgr.is_valid is False
    
    @patch('mcp_service.token.manager.REFRESH_WINDOW_SECONDS', 10)
    async def test_time_until_expiry(self):
        vault = MagicMock()
        mgr = TokenManager(vault, "oci_config", token_lifetime=60)
        with patch("mcp_service.token.manager.oci.config.from_file") as mock_cfg:
            mock_cfg.return_value = {"user": "test"}
            await mgr.initialize()
        assert mgr.time_until_expiry is not None
        assert mgr.time_until_expiry > 50  # > 50 seconds remaining


class TestTokenService:
    """ADR-005: Token service integration tests.
    
    Satisfies: AC-8, AC-9, AC-10
    """
    
    async def test_service_start_and_get_token(self):
        vault = MagicMock()
        with patch("mcp_service.token.manager.oci.config.from_file") as mock_cfg:
            mock_cfg.return_value = {"user": "test"}
            svc = TokenService(vault, "oci_config")
            await svc.start()
            assert svc.stats["token_valid"] is True
            token = await svc.get_token()
            assert token is not None
            await svc.stop()

    async def test_service_stats(self):
        vault = MagicMock()
        with patch("mcp_service.token.manager.oci.config.from_file") as mock_cfg:
            mock_cfg.return_value = {"user": "test"}
            svc = TokenService(vault, "oci_config")
            await svc.start()
            stats = svc.stats
            assert "token_valid" in stats
            assert "time_until_expiry" in stats
            assert "engine" in stats
            await svc.stop()
