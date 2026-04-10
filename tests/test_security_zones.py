"""Tests for Security Zones tools — MCP-3-002."""
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from mcp_service.tools.security_zones import SecurityZoneService


class MockSecurityZone:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", "ocid1.securityzone.oc1..test")
        self.display_name = kwargs.get("display_name", "TestZone")
        self.description = kwargs.get("description", "Test zone")
        self.security_zone_target_id = kwargs.get("target_id", "ocid1.compartment.oc1..target")
        self.security_zone_recipe_id = kwargs.get("recipe_id", "ocid1.securityrecipe.oc1..test")
        self.compartment_id = kwargs.get("compartment_id", "ocid1.compartment.oc1..test")
        self.lifecycle_state = kwargs.get("lifecycle_state", "ACTIVE")
        self.time_created = kwargs.get("time_created", "2026-01-01T00:00:00Z")
        self.time_updated = kwargs.get("time_updated", None)


class MockRecipe:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", "ocid1.securityrecipe.oc1..test")
        self.display_name = kwargs.get("display_name", "MaxSecurity")
        self.description = kwargs.get("description", "Max security recipe")
        self.owner = kwargs.get("owner", "ORACLE")
        self.security_policies = kwargs.get("security_policies", ["deny public buckets"])
        self.lifecycle_state = kwargs.get("lifecycle_state", "ACTIVE")


class MockProblem:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", "ocid1.cloudguardproblem.oc1..test")
        self.description = kwargs.get("description", "Public bucket detected")
        self.risk_level = kwargs.get("risk_level", "HIGH")
        self.lifecycle_state = kwargs.get("lifecycle_state", "ACTIVE")


class MockResponse:
    def __init__(self, data):
        self.data = data


@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f


@pytest.fixture
def service(factory):
    return SecurityZoneService(factory)


# ── list_security_zones ──

class TestListSecurityZones:
    def test_returns_zones(self, service):
        zones = [MockSecurityZone(), MockSecurityZone(id="ocid2", display_name="Zone2")]
        service.client.list_security_zones.return_value = MockResponse(zones)
        result = service.list_security_zones("ocid1.compartment.oc1..test")
        assert len(result) == 2
        assert result[0]["display_name"] == "TestZone"
        assert result[1]["display_name"] == "Zone2"

    def test_passes_compartment_and_state(self, service):
        service.client.list_security_zones.return_value = MockResponse([])
        service.list_security_zones("comp-id", lifecycle_state="DELETED")
        service.client.list_security_zones.assert_called_once_with(
            compartment_id="comp-id", lifecycle_state="DELETED"
        )

    def test_empty_response(self, service):
        service.client.list_security_zones.return_value = MockResponse([])
        result = service.list_security_zones("comp-id")
        assert result == []

    def test_returns_empty_on_exception(self, service):
        service.client.list_security_zones.side_effect = Exception("API error")
        result = service.list_security_zones("comp-id")
        assert result == []


# ── get_security_zone ──

class TestGetSecurityZone:
    def test_returns_zone_details(self, service):
        sz = MockSecurityZone(display_name="MyZone", description="My zone desc")
        service.client.get_security_zone.return_value = MockResponse(sz)
        result = service.get_security_zone("ocid1.securityzone.oc1..test")
        assert result["display_name"] == "MyZone"
        assert result["description"] == "My zone desc"
        assert result["lifecycle_state"] == "ACTIVE"

    def test_returns_empty_on_error(self, service):
        service.client.get_security_zone.side_effect = Exception("Not found")
        result = service.get_security_zone("bad-id")
        assert result == {}


# ── create_security_zone ──

class TestCreateSecurityZone:
    def test_creates_zone(self, service):
        sz = MockSecurityZone(display_name="NewZone", lifecycle_state="CREATING")
        service.client.create_security_zone.return_value = MockResponse(sz)
        result = service.create_security_zone("comp-id", "NewZone", "recipe-id", "desc")
        assert result["display_name"] == "NewZone"
        assert result["lifecycle_state"] == "CREATING"

    def test_returns_empty_on_error(self, service):
        service.client.create_security_zone.side_effect = Exception("Create failed")
        result = service.create_security_zone("comp-id", "Name", "recipe-id")
        assert result == {}


# ── delete_security_zone ──

class TestDeleteSecurityZone:
    def test_deletes_zone(self, service):
        service.client.delete_security_zone.return_value = MockResponse(None)
        result = service.delete_security_zone("zone-id")
        assert result is True

    def test_returns_false_on_error(self, service):
        service.client.delete_security_zone.side_effect = Exception("Delete failed")
        result = service.delete_security_zone("zone-id")
        assert result is False


# ── list_security_recipes ──

class TestListSecurityRecipes:
    def test_returns_recipes(self, service):
        recipes = [MockRecipe(), MockRecipe(id="r2", display_name="Custom")]
        service.client.list_security_recipes.return_value = MockResponse(recipes)
        result = service.list_security_recipes("comp-id")
        assert len(result) == 2
        assert result[0]["display_name"] == "MaxSecurity"
        assert result[0]["owner"] == "ORACLE"

    def test_empty_response(self, service):
        service.client.list_security_recipes.return_value = MockResponse([])
        result = service.list_security_recipes("comp-id")
        assert result == []

    def test_returns_empty_on_error(self, service):
        service.client.list_security_recipes.side_effect = Exception("API error")
        result = service.list_security_recipes("comp-id")
        assert result == []


# ── check_security_zone_compliance ──

class TestCheckCompliance:
    def test_compliant_zone(self, service):
        sz = MockSecurityZone()
        service.client.get_security_zone.return_value = MockResponse(sz)
        service.client.list_problems.return_value = MockResponse([])
        result = service.check_security_zone_compliance("zone-id")
        assert result["compliant"] is True
        assert result["total_violations"] == 0

    def test_non_compliant_zone(self, service):
        sz = MockSecurityZone()
        problems = [MockProblem(), MockProblem(risk_level="CRITICAL")]
        service.client.get_security_zone.return_value = MockResponse(sz)
        service.client.list_problems.return_value = MockResponse(problems)
        result = service.check_security_zone_compliance("zone-id")
        assert result["compliant"] is False
        assert result["total_violations"] == 2

    def test_zone_not_found(self, service):
        service.client.get_security_zone.side_effect = Exception("Not found")
        result = service.check_security_zone_compliance("bad-zone")
        assert result.get("compliant") is False or "error" in result

    def test_includes_zone_name(self, service):
        sz = MockSecurityZone(display_name="ProdZone")
        service.client.get_security_zone.return_value = MockResponse(sz)
        service.client.list_problems.return_value = MockResponse([])
        result = service.check_security_zone_compliance("zone-id")
        assert result["security_zone_name"] == "ProdZone"
