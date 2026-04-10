"""Tests for tool registration functions in __init__.py."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools import (
    register_compartment_tools,
    register_compute_tools,
    register_network_tools,
    register_cloud_guard_tools,
    register_security_zone_tools,
    register_iam_tools,
    register_ztpr_tools,
    register_oke_tools,
    register_database_tools,
    register_storage_tools,
)


@pytest.fixture
def mcp():
    m = MagicMock()
    m.tool = MagicMock(return_value=lambda fn: fn)
    return m


@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f


def test_register_compartment_tools(mcp, factory):
    register_compartment_tools(mcp, factory)
    assert mcp.tool.call_count >= 7

def test_register_compute_tools(mcp, factory):
    register_compute_tools(mcp, factory)
    assert mcp.tool.call_count >= 7

def test_register_network_tools(mcp, factory):
    register_network_tools(mcp, factory)
    assert mcp.tool.call_count >= 5

def test_register_cloud_guard_tools(mcp, factory):
    register_cloud_guard_tools(mcp, factory)
    assert mcp.tool.call_count >= 3

def test_register_security_zone_tools(mcp, factory):
    register_security_zone_tools(mcp, factory)
    assert mcp.tool.call_count >= 6

def test_register_iam_tools(mcp, factory):
    register_iam_tools(mcp, factory)
    assert mcp.tool.call_count >= 11

def test_register_ztpr_tools(mcp, factory):
    register_ztpr_tools(mcp, factory)
    assert mcp.tool.call_count >= 5

def test_register_oke_tools(mcp, factory):
    register_oke_tools(mcp, factory)
    assert mcp.tool.call_count >= 8

def test_register_database_tools(mcp, factory):
    register_database_tools(mcp, factory)
    assert mcp.tool.call_count >= 7

def test_register_storage_tools(mcp, factory):
    register_storage_tools(mcp, factory)
    assert mcp.tool.call_count >= 7
