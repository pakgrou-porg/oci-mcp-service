"""Tests for Zero-Trust Packet Routing tools — MCP-3-004."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.ztpr import ZTPRService


class MockVCN:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.vcn.oc1..test")
        self.display_name = kw.get("display_name", "TestVCN")
        self.lifecycle_state = kw.get("lifecycle_state", "AVAILABLE")
        self.is_oracle_gua_allocation_enabled = kw.get("ztpr", False)
        self.cidr_blocks = kw.get("cidr_blocks", ["10.0.0.0/16"])
        self.cidr_block = kw.get("cidr_block", "10.0.0.0/16")
        self.default_route_table_id = kw.get("default_route_table_id", "ocid1.routetable.oc1..default")
        self.default_security_list_id = kw.get("default_security_list_id", "ocid1.securitylist.oc1..default")

class MockRouteRule:
    def __init__(self, **kw):
        self.destination = kw.get("destination", "0.0.0.0/0")
        self.destination_type = kw.get("destination_type", "CIDR_BLOCK")
        self.network_entity_id = kw.get("network_entity_id", "ocid1.internetgateway.oc1..test")
        self.description = kw.get("description", "Default route")

class MockRouteTable:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.routetable.oc1..test")
        self.display_name = kw.get("display_name", "DefaultRT")
        self.lifecycle_state = kw.get("lifecycle_state", "AVAILABLE")
        self.route_rules = kw.get("route_rules", [MockRouteRule()])

class MockResponse:
    def __init__(self, data): self.data = data

@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f

@pytest.fixture
def service(factory):
    return ZTPRService(factory)


class TestGetZTPRStatus:
    def test_returns_status(self, service):
        service.client.get_vcn.return_value = MockResponse(MockVCN(ztpr=True))
        result = service.get_ztpr_status("vcn-id")
        assert result["vcn_name"] == "TestVCN"
        assert result["ztpr_enabled"] is True

    def test_ztpr_disabled(self, service):
        service.client.get_vcn.return_value = MockResponse(MockVCN(ztpr=False))
        result = service.get_ztpr_status("vcn-id")
        assert result["ztpr_enabled"] is False

    def test_error(self, service):
        service.client.get_vcn.side_effect = Exception("fail")
        result = service.get_ztpr_status("vcn-id")
        assert "error" in result


class TestListRouteRules:
    def test_returns_rules(self, service):
        rt = MockRouteTable(route_rules=[MockRouteRule(), MockRouteRule(destination="10.0.1.0/24")])
        service.client.list_route_tables.return_value = MockResponse([rt])
        result = service.list_route_rules("comp-id", "vcn-id")
        assert len(result) == 1
        assert result[0]["rule_count"] == 2

    def test_empty(self, service):
        service.client.list_route_tables.return_value = MockResponse([])
        assert service.list_route_rules("c", "v") == []

    def test_error(self, service):
        service.client.list_route_tables.side_effect = Exception("fail")
        assert service.list_route_rules("c", "v") == []

    def test_no_rules(self, service):
        rt = MockRouteTable(route_rules=[])
        service.client.list_route_tables.return_value = MockResponse([rt])
        result = service.list_route_rules("c", "v")
        assert result[0]["rule_count"] == 0


class TestCreateRouteRule:
    def test_creates(self, service):
        existing_rt = MockRouteTable(route_rules=[MockRouteRule(destination="10.0.1.0/24")])
        service.client.get_route_table.return_value = MockResponse(existing_rt)
        updated_rt = MockRouteTable(route_rules=[MockRouteRule(), MockRouteRule(destination="10.0.2.0/24")])
        service.client.update_route_table.return_value = MockResponse(updated_rt)
        result = service.create_route_rule("rt-id", "10.0.2.0/24", "CIDR_BLOCK", "gw-id")
        assert result["rule_count"] == 2

    def test_error(self, service):
        service.client.get_route_table.side_effect = Exception("fail")
        assert service.create_route_rule("rt", "d", "t", "g") == {}


class TestDeleteRouteRule:
    def test_deletes(self, service):
        rules = [MockRouteRule(destination="0.0.0.0/0"), MockRouteRule(destination="10.0.1.0/24")]
        existing_rt = MockRouteTable(route_rules=rules)
        service.client.get_route_table.return_value = MockResponse(existing_rt)
        updated_rt = MockRouteTable(route_rules=[MockRouteRule(destination="10.0.1.0/24")])
        service.client.update_route_table.return_value = MockResponse(updated_rt)
        result = service.delete_route_rule("rt-id", "0.0.0.0/0")
        assert result["rule_count"] == 1

    def test_error(self, service):
        service.client.get_route_table.side_effect = Exception("fail")
        assert service.delete_route_rule("rt", "d") == {}


class TestAnalyzeZTPRCompliance:
    def test_compliant(self, service):
        service.client.get_vcn.return_value = MockResponse(MockVCN(ztpr=True))
        rt = MockRouteTable(route_rules=[MockRouteRule(destination="10.0.1.0/24")])
        service.client.list_route_tables.return_value = MockResponse([rt])
        result = service.analyze_ztpr_compliance("comp-id", "vcn-id")
        assert result["compliant"] is True
        assert result["total_issues"] == 0

    def test_non_compliant_default_route(self, service):
        service.client.get_vcn.return_value = MockResponse(MockVCN())
        rt = MockRouteTable(route_rules=[MockRouteRule(destination="0.0.0.0/0")])
        service.client.list_route_tables.return_value = MockResponse([rt])
        result = service.analyze_ztpr_compliance("comp-id", "vcn-id")
        assert result["compliant"] is False
        assert result["total_issues"] >= 1
        assert result["issues"][0]["severity"] == "HIGH"

    def test_broad_route_medium_severity(self, service):
        service.client.get_vcn.return_value = MockResponse(MockVCN())
        rt = MockRouteTable(route_rules=[MockRouteRule(destination="10.0.0.0/8")])
        service.client.list_route_tables.return_value = MockResponse([rt])
        result = service.analyze_ztpr_compliance("comp-id", "vcn-id")
        assert result["compliant"] is False
        assert any(i["severity"] == "MEDIUM" for i in result["issues"])

    def test_error(self, service):
        service.client.get_vcn.side_effect = Exception("fail")
        result = service.analyze_ztpr_compliance("c", "v")
        assert result["compliant"] is False

    def test_includes_vcn_name(self, service):
        service.client.get_vcn.return_value = MockResponse(MockVCN(display_name="ProdVCN"))
        service.client.list_route_tables.return_value = MockResponse([])
        result = service.analyze_ztpr_compliance("c", "v")
        assert result["vcn_name"] == "ProdVCN"
