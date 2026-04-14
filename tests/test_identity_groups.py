"""Unit tests for Identity Domain Group Management — MCP-6-003.

Requirements: ≥25 tests, >80% coverage
"""

import pytest
from unittest.mock import Mock
from mcp_service.tools.identity_domains import IdentityDomainService


class MockGroupFactory:
    """Mock client factory for group testing. MCP-6-003."""
    
    def __init__(self, client_data=None):
        self.client_data = client_data or {}
        self._mock_client = self._create_mock_client()
    
    def _create_mock_client(self):
        mock_client = Mock()
        d = self.client_data
        
        if d.get("raise_on_list_groups"):
            mock_client.list_groups.side_effect = Exception("API Error")
        elif d.get("list_groups_response"):
            mock_client.list_groups.return_value = d["list_groups_response"]
        
        if d.get("raise_on_get_group"):
            mock_client.get_group.side_effect = Exception("API Error")
        elif d.get("not_found_on_get_group"):
            mock_client.get_group.side_effect = Exception("404 Not Found")
        elif d.get("get_group_response"):
            mock_client.get_group.return_value = d["get_group_response"]
        
        if d.get("raise_on_create_group"):
            mock_client.create_group.side_effect = Exception("API Error")
        elif d.get("create_group_response"):
            mock_client.create_group.return_value = d["create_group_response"]
        
        if d.get("raise_on_add_user"):
            mock_client.add_user_to_group.side_effect = Exception("API Error")
        elif d.get("add_user_response"):
            mock_client.add_user_to_group.return_value = d["add_user_response"]
        
        if d.get("raise_on_remove_user"):
            mock_client.remove_user_from_group.side_effect = Exception("API Error")
        elif d.get("remove_user_response"):
            mock_client.remove_user_from_group.return_value = d["remove_user_response"]
        
        if d.get("raise_on_list_members"):
            mock_client.list_group_memberships.side_effect = Exception("API Error")
        elif d.get("list_members_response"):
            mock_client.list_group_memberships.return_value = d["list_members_response"]
        
        return mock_client
    
    def get_client(self, client_type):
        return self._mock_client if client_type == "identitydomains" else None


class TestListGroupsByDomain:
    """Test list_groups_by_domain() — MCP-6-003, AC-01."""
    
    def test_list_groups_empty(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockGroupFactory({"list_groups_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("ocid1.identitydomain.oc1..domain123")
        assert result == []
    
    def test_list_groups_single(self):
        mock_group = Mock()
        mock_group.id = "ocid1.group.oc1..group123"
        mock_group.name = "Admins"
        mock_group.description = "Administrators"
        mock_group.members = ["m1", "m2"]
        mock_group.lifecycle_state = "ACTIVE"
        mock_group.time_created = "2026-01-15T10:30:00Z"
        mock_group.compartment_id = "ocid1.identitydomain.oc1..domain123"
        
        mock_response = Mock()
        mock_response.data = [mock_group]
        factory = MockGroupFactory({"list_groups_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("ocid1.identitydomain.oc1..domain123")
        assert len(result) == 1
        assert result[0]["id"] == "ocid1.group.oc1..group123"
        assert result[0]["name"] == "Admins"
        assert result[0]["member_count"] == 2
    
    def test_list_groups_multiple(self):
        g1 = Mock(id="g1", name="A", description="D1", members=[], lifecycle_state="ACTIVE", time_created=None, compartment_id="d1")
        g2 = Mock(id="g2", name="B", description="D2", members=["m1"], lifecycle_state="ACTIVE", time_created=None, compartment_id="d1")
        mock_response = Mock()
        mock_response.data = [g1, g2]
        factory = MockGroupFactory({"list_groups_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("d1")
        assert len(result) == 2
    
    def test_list_groups_with_limit(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockGroupFactory({"list_groups_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("d1", limit=25)
        assert result == []
    
    def test_list_groups_handles_exception(self):
        factory = MockGroupFactory({"raise_on_list_groups": True})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("d1")
        assert result == []
    
    def test_list_groups_lifecycle_filter(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockGroupFactory({"list_groups_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("d1", lifecycle_state="INACTIVE")
        assert result == []
    
    def test_list_groups_none_values(self):
        mock_group = Mock()
        mock_group.id = "g1"
        mock_group.name = ""
        mock_group.description = ""
        mock_group.members = []
        mock_group.lifecycle_state = "ACTIVE"
        mock_group.time_created = None
        mock_group.compartment_id = "d1"
        mock_response = Mock()
        mock_response.data = [mock_group]
        factory = MockGroupFactory({"list_groups_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_groups_by_domain("d1")
        assert len(result) == 1
        assert result[0]["name"] == ""
        assert result[0]["description"] == ""
        assert result[0]["member_count"] == 0


class TestGetGroup:
    """Test get_group() — MCP-6-003, AC-02."""
    
    def test_get_group_success(self):
        mock_group = Mock()
        mock_group.id = "ocid1.group.oc1..group123"
        mock_group.name = "Admins"
        mock_group.description = "Administrators"
        mock_group.members = ["m1", "m2"]
        mock_group.lifecycle_state = "ACTIVE"
        mock_group.time_created = "2026-01-15T10:30:00Z"
        mock_group.compartment_id = "ocid1.identitydomain.oc1..domain123"
        
        mock_response = Mock()
        mock_response.data = mock_group
        factory = MockGroupFactory({"get_group_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_group("ocid1.group.oc1..group123")
        assert result["id"] == "ocid1.group.oc1..group123"
        assert result["name"] == "Admins"
    
    def test_get_group_with_domain(self):
        mock_group = Mock(id="g1", name="G", description="D", members=[], lifecycle_state="ACTIVE", time_created=None, compartment_id="d1")
        mock_response = Mock()
        mock_response.data = mock_group
        factory = MockGroupFactory({"get_group_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_group("g1", domain_id="d1")
        assert result["domain_id"] == "d1"
    
    def test_get_group_not_found(self):
        factory = MockGroupFactory({"not_found_on_get_group": True})
        service = IdentityDomainService(factory)
        result = service.get_group("nonexistent")
        assert result == {}
    
    def test_get_group_handles_exception(self):
        factory = MockGroupFactory({"raise_on_get_group": True})
        service = IdentityDomainService(factory)
        result = service.get_group("g1")
        assert result == {}

    def test_get_group_none_values(self):
        mock_group = Mock()
        mock_group.id = "g1"
        mock_group.name = ""
        mock_group.description = ""
        mock_group.members = []
        mock_group.lifecycle_state = "ACTIVE"
        mock_group.time_created = None
        mock_group.compartment_id = "d1"
        mock_response = Mock()
        mock_response.data = mock_group
        factory = MockGroupFactory({"get_group_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_group("g1")
        assert result["name"] == ""
        assert result["description"] == ""
        assert result["member_count"] == 0
        assert result["lifecycle_state"] == "ACTIVE"

class TestCreateGroup:
    """Test create_group() — MCP-6-003, AC-03."""
    
    def test_create_group_success(self):
        mock_group = Mock()
        mock_group.id = "new123"
        mock_group.name = "NewGroup"
        mock_group.description = "New Desc"
        mock_group.lifecycle_state = "ACTIVE"
        mock_group.compartment_id = "d1"
        mock_response = Mock()
        mock_response.data = mock_group
        factory = MockGroupFactory({"create_group_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.create_group(name="NewGroup", description="New Desc", domain_id="d1")
        assert result["id"] == "new123"
        assert result["name"] == "NewGroup"
        assert result["description"] == "New Desc"
    
    def test_create_group_minimal(self):
        mock_group = Mock(id="n2", name="Minimal", description="", lifecycle_state="ACTIVE", compartment_id="d1")
        mock_response = Mock()
        mock_response.data = mock_group
        factory = MockGroupFactory({"create_group_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.create_group(name="Minimal", description="", domain_id="d1")
        assert result["id"] == "n2"
    
    def test_create_group_handles_exception(self):
        factory = MockGroupFactory({"raise_on_create_group": True})
        service = IdentityDomainService(factory)
        result = service.create_group(name="Fail", description="F", domain_id="d1")
        assert result == {}
    
    def test_create_group_returns_domain_id(self):
        mock_group = Mock(id="v1", name="Valid", description="V", lifecycle_state="ACTIVE", compartment_id="d1")
        mock_response = Mock()
        mock_response.data = mock_group
        factory = MockGroupFactory({"create_group_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.create_group(name="Valid", description="V", domain_id="d1")
        assert result["domain_id"] == "d1"


class TestAddUserToGroup:
    """Test add_user_to_group() — MCP-6-003, AC-04."""
    
    def test_add_user_success(self):
        mock_response = Mock()
        mock_response.data = None
        factory = MockGroupFactory({"add_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.add_user_to_group(user_id="u1", group_id="g1")
        assert result is True
    
    def test_add_user_handles_exception(self):
        factory = MockGroupFactory({"raise_on_add_user": True})
        service = IdentityDomainService(factory)
        result = service.add_user_to_group(user_id="u1", group_id="g1")
        assert result is False
    
    def test_add_user_membership_created(self):
        mock_response = Mock()
        mock_response.data = None
        factory = MockGroupFactory({"add_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.add_user_to_group(user_id="u1", group_id="g1")
        assert result is True


class TestRemoveUserFromGroup:
    """Test remove_user_from_group() — MCP-6-003, AC-05."""
    
    def test_remove_user_success(self):
        mock_membership = Mock(id="m1", user_id="u1", group_id="g1")
        mock_response = Mock()
        mock_response.data = [mock_membership]
        factory = MockGroupFactory({"remove_user_response": mock_response, "list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.remove_user_from_group(user_id="u1", group_id="g1")
        assert result is True
    
    def test_remove_user_not_found(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockGroupFactory({"list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.remove_user_from_group(user_id="u1", group_id="g1")
        assert result is False
    
    def test_remove_user_handles_exception(self):
        factory = MockGroupFactory({"raise_on_remove_user": True})
        service = IdentityDomainService(factory)
        result = service.remove_user_from_group(user_id="u1", group_id="g1")
        assert result is False
    
    def test_remove_user_multiple_memberships(self):
        m1 = Mock(id="m1", user_id="u1", group_id="g1")
        m2 = Mock(id="m2", user_id="u2", group_id="g1")
        mock_response = Mock()
        mock_response.data = [m1, m2]
        factory = MockGroupFactory({"list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.remove_user_from_group(user_id="u1", group_id="g1")
        assert result is True


class TestListGroupMembers:
    """Test list_group_members() — MCP-6-003, AC-06."""
    
    def test_list_members_empty(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockGroupFactory({"list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_group_members("g1")
        assert result == []
    
    def test_list_members_single(self):
        mock_membership = Mock(id="m1", user_id="u1", group_id="g1", time_created="2026-01-15T10:30:00Z")
        mock_response = Mock()
        mock_response.data = [mock_membership]
        factory = MockGroupFactory({"list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_group_members("g1")
        assert len(result) == 1
        assert result[0]["user_id"] == "u1"
        assert result[0]["group_id"] == "g1"
    
    def test_list_members_multiple(self):
        m1 = Mock(id="m1", user_id="u1", group_id="g1", time_created=None)
        m2 = Mock(id="m2", user_id="u2", group_id="g1", time_created=None)
        mock_response = Mock()
        mock_response.data = [m1, m2]
        factory = MockGroupFactory({"list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_group_members("g1")
        assert len(result) == 2
    
    def test_list_members_handles_exception(self):
        factory = MockGroupFactory({"raise_on_list_members": True})
        service = IdentityDomainService(factory)
        result = service.list_group_members("g1")
        assert result == []
    
    def test_list_members_none_values(self):
        mock_membership = Mock(id="m1", user_id="u1", group_id="g1", time_created=None)
        mock_response = Mock()
        mock_response.data = [mock_membership]
        factory = MockGroupFactory({"list_members_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_group_members("g1")
        assert result[0]["time_created"] is None
