"""Unit tests for MFA & Security Settings — MCP-6-006.

Requirements: ≥15 tests, >80% coverage
"""

import pytest
from unittest.mock import Mock
from mcp_service.tools.identity_domains import IdentityDomainService


class MockMfaFactory:
    """Mock client factory for MFA testing. MCP-6-006."""
    
    def __init__(self, client_data=None):
        self.client_data = client_data or {}
        self._mock_client = self._create_mock_client()
    
    def _create_mock_client(self):
        mock_client = Mock()
        d = self.client_data
        
        if d.get("raise_on_get_user"):
            mock_client.get_user.side_effect = Exception("API Error")
        elif d.get("get_user_response"):
            mock_client.get_user.return_value = d["get_user_response"]
        
        if d.get("raise_on_update_user"):
            mock_client.update_user.side_effect = Exception("API Error")
        elif d.get("update_user_response"):
            mock_client.update_user.return_value = d["update_user_response"]
        
        if d.get("raise_on_get_domain"):
            mock_client.get_identity_domain.side_effect = Exception("API Error")
        elif d.get("get_domain_response"):
            mock_client.get_identity_domain.return_value = d["get_domain_response"]
        
        if d.get("raise_on_update_domain"):
            mock_client.update_identity_domain.side_effect = Exception("API Error")
        elif d.get("update_domain_response"):
            mock_client.update_identity_domain.return_value = d["update_domain_response"]
        
        return mock_client
    
    def get_client(self, client_type):
        return self._mock_client if client_type == "identitydomains" else None


class TestGetUserMfaStatus:
    """Test get_user_mfa_status() — MCP-6-006, AC-01."""
    
    def test_get_mfa_status_enrolled(self):
        mock_user = Mock()
        mock_user.id = "user123"
        mock_user.mfa_status = "ENROLLED"
        mock_user.mfa_methods = ["TOTP"]
        mock_user.time_created = "2026-01-15T10:30:00Z"
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockMfaFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user_mfa_status("user123")
        
        assert result["mfa_enabled"] is True
        assert result["mfa_status"] == "ENROLLED"
        assert result["user_id"] == "user123"
    
    def test_get_mfa_status_not_enrolled(self):
        mock_user = Mock()
        mock_user.id = "user456"
        mock_user.mfa_status = "NOT_ENROLLED"
        mock_user.mfa_methods = []
        mock_user.time_created = None
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockMfaFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user_mfa_status("user456")
        
        assert result["mfa_enabled"] is False
        assert result["mfa_status"] == "NOT_ENROLLED"
    
    def test_get_mfa_status_verified(self):
        mock_user = Mock()
        mock_user.id = "user789"
        mock_user.mfa_status = "VERIFIED"
        mock_user.mfa_methods = ["TOTP", "SMS"]
        mock_user.time_created = "2026-01-15T10:30:00Z"
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockMfaFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user_mfa_status("user789")
        
        assert result["mfa_enabled"] is True
        assert result["mfa_status"] == "VERIFIED"
    
    def test_get_mfa_status_handles_exception(self):
        factory = MockMfaFactory({"raise_on_get_user": True})
        service = IdentityDomainService(factory)
        result = service.get_user_mfa_status("user123")
        
        assert result["mfa_enabled"] is False
        assert result["mfa_status"] == "UNKNOWN"
        assert "error" in result
    
    def test_get_mfa_status_none_values(self):
        mock_user = Mock()
        mock_user.id = "user123"
        mock_user.mfa_status = None
        mock_user.mfa_methods = None
        mock_user.time_created = None
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockMfaFactory({"get_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_user_mfa_status("user123")
        
        assert result["mfa_enabled"] is False
        assert result["mfa_status"] == "NOT_ENROLLED"
        assert result["mfa_methods"] == []


class TestEnableUserMfa:
    """Test enable_user_mfa() — MCP-6-006, AC-02."""
    
    def test_enable_mfa_success(self):
        mock_user = Mock()
        mock_user.id = "user123"
        mock_user.mfa_status = "ENROLLED"
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockMfaFactory({"update_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.enable_user_mfa("user123")
        
        assert result["mfa_enabled"] is True
        assert result["success"] is True
        assert result["user_id"] == "user123"
    
    def test_enable_mfa_handles_exception(self):
        factory = MockMfaFactory({"raise_on_update_user": True})
        service = IdentityDomainService(factory)
        result = service.enable_user_mfa("user123")
        
        assert result["mfa_enabled"] is False
        assert result["success"] is False
        assert "error" in result


class TestDisableUserMfa:
    """Test disable_user_mfa() — MCP-6-006, AC-03."""
    
    def test_disable_mfa_success(self):
        mock_user = Mock()
        mock_user.id = "user123"
        mock_user.mfa_status = "NOT_ENROLLED"
        
        mock_response = Mock()
        mock_response.data = mock_user
        factory = MockMfaFactory({"update_user_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.disable_user_mfa("user123", confirmation=True)
        
        assert result["mfa_enabled"] is False
        assert result["success"] is True
        assert result["user_id"] == "user123"
    
    def test_disable_mfa_requires_confirmation(self):
        factory = MockMfaFactory()
        service = IdentityDomainService(factory)
        
        with pytest.raises(ValueError) as exc_info:
            service.disable_user_mfa("user123", confirmation=False)
        
        assert "confirmation=True" in str(exc_info.value)
    
    def test_disable_mfa_no_confirmation_default(self):
        factory = MockMfaFactory()
        service = IdentityDomainService(factory)
        
        with pytest.raises(ValueError):
            service.disable_user_mfa("user123")
    
    def test_disable_mfa_handles_exception(self):
        factory = MockMfaFactory({"raise_on_update_user": True})
        service = IdentityDomainService(factory)
        result = service.disable_user_mfa("user123", confirmation=True)
        
        assert result["mfa_enabled"] is False
        assert result["success"] is False
        assert "error" in result


class TestGetIdentityDomainSecuritySettings:
    """Test get_identity_domain_security_settings() — MCP-6-006, AC-04."""
    
    def test_get_security_settings_success(self):
        mock_domain = Mock()
        mock_domain.id = "domain123"
        mock_domain.name = "PrimaryDomain"
        mock_domain.password_policy_min_length = 12
        mock_domain.password_policy_require_uppercase = True
        mock_domain.password_policy_require_lowercase = True
        mock_domain.password_policy_require_numbers = True
        mock_domain.password_policy_require_special = False
        mock_domain.password_policy_max_age = 60
        mock_domain.mfa_required = True
        mock_domain.mfa_allowed_methods = ["TOTP", "SMS"]
        mock_domain.session_timeout_minutes = 120
        mock_domain.idle_timeout_minutes = 30
        mock_domain.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockMfaFactory({"get_domain_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_identity_domain_security_settings("domain123")
        
        assert result["domain_id"] == "domain123"
        assert result["domain_name"] == "PrimaryDomain"
        assert result["password_policy"]["min_length"] == 12
        assert result["mfa_policy"]["required"] is True
        assert result["session_policy"]["timeout_minutes"] == 120
    
    def test_get_security_settings_handles_exception(self):
        factory = MockMfaFactory({"raise_on_get_domain": True})
        service = IdentityDomainService(factory)
        result = service.get_identity_domain_security_settings("domain123")
        
        assert result["domain_id"] == "domain123"
        assert "error" in result
    
    def test_get_security_settings_none_values(self):
        mock_domain = Mock()
        mock_domain.id = "domain123"
        mock_domain.name = None
        mock_domain.password_policy_min_length = None
        mock_domain.password_policy_require_uppercase = None
        mock_domain.password_policy_require_lowercase = None
        mock_domain.password_policy_require_numbers = None
        mock_domain.password_policy_require_special = None
        mock_domain.password_policy_max_age = None
        mock_domain.mfa_required = None
        mock_domain.mfa_allowed_methods = None
        mock_domain.session_timeout_minutes = None
        mock_domain.idle_timeout_minutes = None
        mock_domain.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockMfaFactory({"get_domain_response": mock_response})
        service = IdentityDomainService(factory)
        result = service.get_identity_domain_security_settings("domain123")
        
        assert result["domain_name"] == ""
        assert result["password_policy"]["min_length"] == 8
        assert result["mfa_policy"]["allowed_methods"] == ["TOTP"]


class TestUpdateIdentityDomainSecuritySettings:
    """Test update_identity_domain_security_settings() — MCP-6-006, AC-05."""
    
    def test_update_security_settings_success(self):
        mock_domain = Mock()
        mock_domain.id = "domain123"
        mock_domain.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockMfaFactory({"update_domain_response": mock_response})
        service = IdentityDomainService(factory)
        
        settings = {
            "password_policy": {"min_length": 14, "require_uppercase": True},
            "mfa_policy": {"required": True, "allowed_methods": ["TOTP"]},
            "session_policy": {"timeout_minutes": 90, "idle_timeout_minutes": 20},
        }
        result = service.update_identity_domain_security_settings(
            "domain123", settings, confirmation=True
        )
        
        assert result["domain_id"] == "domain123"
        assert result["success"] is True
        assert "password_policy" in result["updated_settings"]
    
    def test_update_security_settings_requires_confirmation(self):
        factory = MockMfaFactory()
        service = IdentityDomainService(factory)
        
        settings = {"password_policy": {"min_length": 14}}
        
        with pytest.raises(ValueError) as exc_info:
            service.update_identity_domain_security_settings(
                "domain123", settings, confirmation=False
            )
        
        assert "confirmation=True" in str(exc_info.value)
    
    def test_update_security_settings_no_confirmation_default(self):
        factory = MockMfaFactory()
        service = IdentityDomainService(factory)
        
        settings = {"password_policy": {"min_length": 14}}
        
        with pytest.raises(ValueError):
            service.update_identity_domain_security_settings("domain123", settings)
    
    def test_update_security_settings_partial_update(self):
        mock_domain = Mock()
        mock_domain.id = "domain123"
        mock_domain.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockMfaFactory({"update_domain_response": mock_response})
        service = IdentityDomainService(factory)
        
        settings = {"mfa_policy": {"required": True}}
        result = service.update_identity_domain_security_settings(
            "domain123", settings, confirmation=True
        )
        
        assert result["success"] is True
        assert "mfa_policy" in result["updated_settings"]
    
    def test_update_security_settings_handles_exception(self):
        factory = MockMfaFactory({"raise_on_update_domain": True})
        service = IdentityDomainService(factory)
        
        settings = {"password_policy": {"min_length": 14}}
        result = service.update_identity_domain_security_settings(
            "domain123", settings, confirmation=True
        )
        
        assert result["success"] is False
        assert "error" in result
