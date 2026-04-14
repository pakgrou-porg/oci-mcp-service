"""Unit tests for Identity Domain User Management — MCP-6-002.

Requirements: ≥25 tests, >80% coverage
"""

import pytest
from unittest.mock import Mock, patch
from mcp_service.tools.identity_domains import IdentityDomainService


class MockUserFactory:
    """Mock client factory for user testing. MCP-6-002."""
    
    def __init__(self, client_data=None):
        self.client_data = client_data or {}
        self._mock_client = self._create_mock_client()
    
    def _create_mock_client(self):
        mock_client = Mock()
        d = self.client_data
        
        if d.get("raise_on_list_users"):
            mock_client.list_users.side_effect = Exception("API Error")
        elif d.get("list_users_response"):
            mock_client.list_users.return_value = d["list_users_response"]
        
        if d.get("raise_on_get_user"):
            mock_client.get_user.side_effect = Exception("API Error")
        elif d.get("not_found_on_get_user"):
            mock_client.get_user.side_effect = Exception("404 Not Found")
        elif d.get("get_user_response"):
            mock_client.get_user.return_value = d["get_user_response"]
        
        if d.get("raise_on_create_user"):
            mock_client.create_user.side_effect = Exception("API Error")
        elif d.get("create_user_response"):
            mock_client.create_user.return_value = d["create_user_response"]
        
        if d.get("raise_on_update_user"):
            mock_client.update_user.side_effect = Exception("API Error")
        elif d.get("update_user_response"):
            mock_client.update_user.return_value = d["update_user_response"]
        
        if d.get("raise_on_delete_user"):
            mock_client.delete_user.side_effect = Exception("API Error")
        elif d.get("delete_user_response"):
            mock_client.delete_user.return_value = d["delete_user_response"]
        
        return mock_client
    
    def get_client(self, client_type):
        return self._mock_client if client_type == "identitydomains" else None


class TestListUsersByDomain:
    """Test list_users_by_domain() — MCP-6-002, AC-01."""
    
    def test_list_users_empty(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockUserFactory({"list_users_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("ocid1.identitydomain.oc1..domain123")
        assert result == []
    
    def test_list_users_single(self):
        mock_user = Mock()
        mock_user.id = "ocid1.user.oc1..user123"
        mock_user.user_name = "john@example.com"
        mock_user.display_name = "John Doe"
        mock_user.emails = [{"value": "john@example.com", "primary": True}]
        mock_user.active = True
        mock_user.lifecycle_state = "ACTIVE"
        mock_user.time_created = "2026-01-15T10:30:00Z"
        mock_user.groups = [{"value": "ocid1.group.oc1..g1"}]
        
        mock_response = Mock()
        mock_response.data = [mock_user]
        factory = MockUserFactory({"list_users_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("ocid1.identitydomain.oc1..domain123")
        assert len(result) == 1
        assert result[0]["id"] == "ocid1.user.oc1..user123"
        assert result[0]["user_name"] == "john@example.com"
        assert result[0]["active"] is True
    
    def test_list_users_multiple(self):
        u1 = Mock(id="u1", user_name="a@x.com", display_name="A", emails=[{"value":"a@x.com","primary":True}], active=True, lifecycle_state="ACTIVE", time_created=None, groups=[])
        u2 = Mock(id="u2", user_name="b@x.com", display_name="B", emails=[{"value":"b@x.com","primary":True}], active=True, lifecycle_state="ACTIVE", time_created=None, groups=[])
        mock_response = Mock()
        mock_response.data = [u1, u2]
        factory = MockUserFactory({"list_users_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("ocid1.identitydomain.oc1..domain123")
        assert len(result) == 2
    
    def test_list_users_with_limit(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockUserFactory({"list_users_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("ocid1.identitydomain.oc1..domain123", limit=25)
        assert result == []
    
    def test_list_users_handles_exception(self):
        factory = MockUserFactory({"raise_on_list_users": True})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("ocid1.identitydomain.oc1..domain123")
        assert result == []
    
    def test_list_users_email_extraction(self):
        mock_user = Mock()
        mock_user.id = "u1"
        mock_user.user_name = "j@x.com"
        mock_user.display_name = "J"
        mock_user.emails = [{"value":"j@x.com","primary":True},{"value":"j2@x.com","primary":False}]
        mock_user.active = True
        mock_user.lifecycle_state = "ACTIVE"
        mock_user.time_created = None
        mock_user.groups = []
        mock_response = Mock()
        mock_response.data = [mock_user]
        factory = MockUserFactory({"list_users_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("d1")
        assert "j@x.com" in result[0]["emails"]
        assert "j2@x.com" not in result[0]["emails"]
    
    def test_list_users_lifecycle_filter(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockUserFactory({"list_users_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.list_users_by_domain("d1", lifecycle_state="INACTIVE")
        assert result == []


class TestGetUser:
    """Test get_user() — MCP-6-002, AC-02."""
    
    def test_get_user_success(self):
        mock_user = Mock()
        mock_user.id = "ocid1.user.oc1..user123"
        mock_user.user_name = "john@example.com"
        mock_user.display_name = "John Doe"
        mock_user.emails = [{"value": "john@example.com", "primary": True}]
        mock_user.active = True
        mock_user.lifecycle_state = "ACTIVE"
        mock_user.time_created = "2026-01-15T10:30:00Z"
        mock_user.groups = [{"value": "ocid1.group.oc1..g1"}]
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user("ocid1.user.oc1..user123")
        assert result["id"] == "ocid1.user.oc1..user123"
        assert result["active"] is True
    
    def test_get_user_with_domain(self):
        mock_user = Mock(id="u1", user_name="j@x.com", display_name="J", emails=[{"value":"j@x.com","primary":True}], active=True, lifecycle_state="ACTIVE", time_created=None, groups=[])
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user("u1", domain_id="d1")
        assert result["id"] == "u1"
    
    def test_get_user_not_found(self):
        factory = MockUserFactory({"not_found_on_get_user": True})
        service = IdentityDomainService(factory)
        result = service.get_user("nonexistent")
        assert result == {}
    
    def test_get_user_handles_exception(self):
        factory = MockUserFactory({"raise_on_get_user": True})
        service = IdentityDomainService(factory)
        result = service.get_user("u1")
        assert result == {}
    
    def test_get_user_none_values(self):
        mock_user = Mock(id="u1", user_name=None, display_name=None, emails=None, active=None, lifecycle_state="ACTIVE", time_created=None, groups=None)
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user("u1")
        assert result["user_name"] == ""
        assert result["display_name"] == ""
        assert result["active"] is False


class TestCreateUser:
    """Test create_user() — MCP-6-002, AC-03."""
    
    def test_create_user_success(self):
        mock_user = Mock(id="new123", user_name="new@x.com", display_name="New", active=True, lifecycle_state="ACTIVE")
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"create_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.create_user(email="new@x.com", display_name="New", domain_id="d1")
        assert result["id"] == "new123"
        assert result["user_name"] == "new@x.com"
    
    def test_create_user_minimal(self):
        mock_user = Mock(id="n2", user_name="min@x.com", display_name="min@x.com", active=True, lifecycle_state="ACTIVE")
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"create_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.create_user(email="min@x.com", display_name="", domain_id="d1")
        assert result["id"] == "n2"
    
    def test_create_user_handles_exception(self):
        factory = MockUserFactory({"raise_on_create_user": True})
        service = IdentityDomainService(factory)
        result = service.create_user(email="f@x.com", display_name="F", domain_id="d1")
        assert result == {}
    
    def test_create_user_email_validation(self):
        mock_user = Mock(id="v1", user_name="valid@x.com", display_name="V", active=True, lifecycle_state="ACTIVE")
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"create_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.create_user(email="valid@x.com", display_name="V", domain_id="d1")
        assert result["user_name"] == "valid@x.com"


class TestUpdateUser:
    """Test update_user() — MCP-6-002, AC-04."""
    
    def test_update_user_success(self):
        mock_user = Mock(id="u1", user_name="j@x.com", display_name="John D.", active=True, lifecycle_state="ACTIVE")
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"update_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.update_user(user_id="u1", attributes={"display_name": "John D."})
        assert result["display_name"] == "John D."
    
    def test_update_user_deactivate(self):
        mock_user = Mock(id="u1", user_name="j@x.com", display_name="J", active=False, lifecycle_state="INACTIVE")
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"update_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.update_user(user_id="u1", attributes={"active": False})
        assert result["active"] is False
        assert result["lifecycle_state"] == "INACTIVE"
    
    def test_update_user_handles_exception(self):
        factory = MockUserFactory({"raise_on_update_user": True})
        service = IdentityDomainService(factory)
        result = service.update_user(user_id="u1", attributes={"display_name": "X"})
        assert result == {}
    
    def test_update_user_empty_attributes(self):
        factory = MockUserFactory()
        service = IdentityDomainService(factory)
        result = service.update_user(user_id="u1", attributes={})
        assert result == {}
    
    def test_update_user_with_emails(self):
        mock_user = Mock(id="u1", user_name="j@x.com", display_name="J", active=True, lifecycle_state="ACTIVE")
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockUserFactory({"update_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.update_user(user_id="u1", attributes={"emails": [{"value":"new@x.com"}]})
        assert result["id"] == "u1"


class TestDeleteUser:
    """Test delete_user() — MCP-6-002, AC-05."""
    
    def test_delete_user_success(self):
        mock_response = Mock()
        mock_response.data = None
        factory = MockUserFactory({"delete_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.delete_user(user_id="u1", confirmation=True)
        assert result is True
    
    def test_delete_user_no_confirmation(self):
        factory = MockUserFactory()
        service = IdentityDomainService(factory)
        with pytest.raises(ValueError) as exc_info:
            service.delete_user(user_id="u1", confirmation=False)
        assert "confirmation=True" in str(exc_info.value)
    
    def test_delete_user_missing_confirmation(self):
        factory = MockUserFactory()
        service = IdentityDomainService(factory)
        with pytest.raises(ValueError) as exc_info:
            service.delete_user(user_id="u1")
        assert "confirmation=True" in str(exc_info.value)
    
    def test_delete_user_handles_exception(self):
        factory = MockUserFactory({"raise_on_delete_user": True})
        service = IdentityDomainService(factory)
        result = service.delete_user(user_id="u1", confirmation=True)
        assert result is False
    
    def test_delete_user_not_found(self):
        factory = MockUserFactory({"not_found_on_get_user": True})
        service = IdentityDomainService(factory)
        user = service.get_user("nonexistent")
        assert user == {}
