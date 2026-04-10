"""Tests for IAM tools — MCP-3-003."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.iam import IAMService


class MockPolicy:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.policy.oc1..test")
        self.name = kw.get("name", "TestPolicy")
        self.description = kw.get("description", "Test policy")
        self.statements = kw.get("statements", ["Allow group Admins to manage all-resources in tenancy"])
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")

class MockGroup:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.group.oc1..test")
        self.name = kw.get("name", "Admins")
        self.description = kw.get("description", "Admin group")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")

class MockUser:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.user.oc1..test")
        self.name = kw.get("name", "testuser")
        self.email = kw.get("email", "test@oracle.com")
        self.description = kw.get("description", "Test user")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")

class MockMembership:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.groupmembership.oc1..test")
        self.user_id = kw.get("user_id", "ocid1.user.oc1..test")
        self.group_id = kw.get("group_id", "ocid1.group.oc1..test")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")

class MockResponse:
    def __init__(self, data): self.data = data

@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f

@pytest.fixture
def service(factory):
    return IAMService(factory)


class TestListPolicies:
    def test_returns_policies(self, service):
        service.client.list_policies.return_value = MockResponse([MockPolicy(), MockPolicy(name="P2")])
        result = service.list_policies("comp-id")
        assert len(result) == 2
        assert result[0]["name"] == "TestPolicy"

    def test_empty(self, service):
        service.client.list_policies.return_value = MockResponse([])
        assert service.list_policies("comp-id") == []

    def test_error(self, service):
        service.client.list_policies.side_effect = Exception("fail")
        assert service.list_policies("comp-id") == []


class TestGetPolicy:
    def test_returns_details(self, service):
        service.client.get_policy.return_value = MockResponse(MockPolicy(name="MyPolicy"))
        result = service.get_policy("pol-id")
        assert result["name"] == "MyPolicy"
        assert "statements" in result

    def test_error(self, service):
        service.client.get_policy.side_effect = Exception("not found")
        assert service.get_policy("bad") == {}


class TestCreatePolicy:
    def test_creates(self, service):
        service.client.create_policy.return_value = MockResponse(MockPolicy(name="New", lifecycle_state="ACTIVE"))
        result = service.create_policy("comp", "New", ["Allow group X to read all-resources"])
        assert result["name"] == "New"

    def test_error(self, service):
        service.client.create_policy.side_effect = Exception("fail")
        assert service.create_policy("c", "n", []) == {}


class TestUpdatePolicy:
    def test_updates(self, service):
        service.client.update_policy.return_value = MockResponse(MockPolicy(name="Updated"))
        result = service.update_policy("pol-id", statements=["new stmt"])
        assert result["name"] == "Updated"

    def test_error(self, service):
        service.client.update_policy.side_effect = Exception("fail")
        assert service.update_policy("p", ["s"]) == {}


class TestDeletePolicy:
    def test_deletes(self, service):
        service.client.delete_policy.return_value = MockResponse(None)
        assert service.delete_policy("pol-id") is True

    def test_error(self, service):
        service.client.delete_policy.side_effect = Exception("fail")
        assert service.delete_policy("pol-id") is False


class TestListGroups:
    def test_returns_groups(self, service):
        service.client.list_groups.return_value = MockResponse([MockGroup(), MockGroup(name="Devs")])
        result = service.list_groups("comp-id")
        assert len(result) == 2

    def test_error(self, service):
        service.client.list_groups.side_effect = Exception("fail")
        assert service.list_groups("c") == []


class TestCreateGroup:
    def test_creates(self, service):
        service.client.create_group.return_value = MockResponse(MockGroup(name="NewGroup"))
        result = service.create_group("comp", "NewGroup")
        assert result["name"] == "NewGroup"

    def test_error(self, service):
        service.client.create_group.side_effect = Exception("fail")
        assert service.create_group("c", "n") == {}


class TestListUsers:
    def test_returns_users(self, service):
        service.client.list_users.return_value = MockResponse([MockUser()])
        result = service.list_users("comp-id")
        assert len(result) == 1
        assert result[0]["email"] == "test@oracle.com"

    def test_error(self, service):
        service.client.list_users.side_effect = Exception("fail")
        assert service.list_users("c") == []


class TestAddUserToGroup:
    def test_adds(self, service):
        service.client.add_user_to_group.return_value = MockResponse(MockMembership())
        result = service.add_user_to_group("user-id", "group-id")
        assert result["user_id"] == "ocid1.user.oc1..test"

    def test_error(self, service):
        service.client.add_user_to_group.side_effect = Exception("fail")
        assert service.add_user_to_group("u", "g") == {}


class TestRemoveUserFromGroup:
    def test_removes(self, service):
        service.client.remove_user_from_group.return_value = MockResponse(None)
        assert service.remove_user_from_group("mem-id") is True

    def test_error(self, service):
        service.client.remove_user_from_group.side_effect = Exception("fail")
        assert service.remove_user_from_group("m") is False


class TestEvaluatePolicy:
    def test_finds_matching(self, service):
        service.client.list_policies.return_value = MockResponse([
            MockPolicy(statements=["Allow group Admins to manage all-resources in tenancy"])
        ])
        result = service.evaluate_policy("comp", "manage", "all-resources")
        assert result["permitted"] is True
        assert result["total_matches"] >= 1

    def test_no_match(self, service):
        service.client.list_policies.return_value = MockResponse([
            MockPolicy(statements=["Allow group Readers to read buckets in compartment X"])
        ])
        result = service.evaluate_policy("comp", "manage", "instances")
        assert result["permitted"] is False

    def test_error(self, service):
        service.client.list_policies.side_effect = Exception("fail")
        result = service.evaluate_policy("c", "a", "r")
        assert result["permitted"] is False
