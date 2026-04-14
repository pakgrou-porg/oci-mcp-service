"""Unit tests for Identity Provider Integration — MCP-6-004.

Requirements: ≥20 tests, >80% coverage
"""

import pytest
from unittest.mock import Mock
from mcp_service.tools.identity_providers import IdentityProviderService


class MockIdpFactory:
    """Mock client factory for IdP testing. MCP-6-004."""
    
    def __init__(self, client_data=None):
        self.client_data = client_data or {}
        self._mock_client = self._create_mock_client()
    
    def _create_mock_client(self):
        mock_client = Mock()
        d = self.client_data
        
        if d.get("raise_on_list_idps"):
            mock_client.list_identity_providers.side_effect = Exception("API Error")
        elif d.get("list_idps_response"):
            mock_client.list_identity_providers.return_value = d["list_idps_response"]
        
        if d.get("raise_on_get_idp"):
            mock_client.get_identity_provider.side_effect = Exception("API Error")
        elif d.get("not_found_on_get_idp"):
            mock_client.get_identity_provider.side_effect = Exception("404 Not Found")
        elif d.get("get_idp_response"):
            mock_client.get_identity_provider.return_value = d["get_idp_response"]
        
        if d.get("raise_on_list_mappings"):
            mock_client.list_idp_group_mappings.side_effect = Exception("API Error")
        elif d.get("list_mappings_response"):
            mock_client.list_idp_group_mappings.return_value = d["list_mappings_response"]
        
        if d.get("raise_on_create_mapping"):
            mock_client.create_idp_group_mapping.side_effect = Exception("API Error")
        elif d.get("create_mapping_response"):
            mock_client.create_idp_group_mapping.return_value = d["create_mapping_response"]
        
        return mock_client
    
    def get_client(self, client_type):
        return self._mock_client if client_type == "identitydomains" else None


class TestListIdentityProviders:
    """Test list_identity_providers() — MCP-6-004, AC-01."""
    
    def test_list_idps_empty(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockIdpFactory({"list_idps_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers()
        assert result == []
    
    def test_list_idps_single_saml(self):
        mock_idp = Mock()
        mock_idp.id = "ocid1.idp.oc1..idp123"
        mock_idp.name = "SAML-Provider"
        mock_idp.description = "SAML 2.0 IdP"
        mock_idp.protocol = "SAML2"
        mock_idp.issuer_url = "https://idp.example.com"
        mock_idp.redirect_url = "https://redirect.example.com"
        mock_idp.lifecycle_state = "ACTIVE"
        mock_idp.time_created = "2026-01-15T10:30:00Z"
        
        mock_response = Mock()
        mock_response.data = [mock_idp]
        factory = MockIdpFactory({"list_idps_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers()
        assert len(result) == 1
        assert result[0]["id"] == "ocid1.idp.oc1..idp123"
        assert result[0]["protocol"] == "SAML2"
    
    def test_list_idps_single_oidc(self):
        mock_idp = Mock()
        mock_idp.id = "ocid1.idp.oc1..oidc123"
        mock_idp.name = "OIDC-Provider"
        mock_idp.description = "OIDC IdP"
        mock_idp.protocol = "OIDC"
        mock_idp.issuer_url = "https://oidc.example.com"
        mock_idp.redirect_url = None
        mock_idp.lifecycle_state = "ACTIVE"
        mock_idp.time_created = "2026-01-15T10:30:00Z"
        
        mock_response = Mock()
        mock_response.data = [mock_idp]
        factory = MockIdpFactory({"list_idps_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers()
        assert len(result) == 1
        assert result[0]["protocol"] == "OIDC"
    
    def test_list_idps_multiple(self):
        p1 = Mock(id="p1", name="P1", description="D1", protocol="SAML2", issuer_url="u1", redirect_url="r1", lifecycle_state="ACTIVE", time_created=None)
        p2 = Mock(id="p2", name="P2", description="D2", protocol="OIDC", issuer_url="u2", redirect_url=None, lifecycle_state="ACTIVE", time_created=None)
        mock_response = Mock()
        mock_response.data = [p1, p2]
        factory = MockIdpFactory({"list_idps_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers()
        assert len(result) == 2
    
    def test_list_idps_with_limit(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockIdpFactory({"list_idps_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers(limit=25)
        assert result == []
    
    def test_list_idps_handles_exception(self):
        factory = MockIdpFactory({"raise_on_list_idps": True})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers()
        assert result == []
    
    def test_list_idps_none_values(self):
        mock_idp = Mock()
        mock_idp.id = "p1"
        mock_idp.name = None
        mock_idp.description = None
        mock_idp.protocol = None
        mock_idp.issuer_url = None
        mock_idp.redirect_url = None
        mock_idp.lifecycle_state = "ACTIVE"
        mock_idp.time_created = None
        
        mock_response = Mock()
        mock_response.data = [mock_idp]
        factory = MockIdpFactory({"list_idps_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_identity_providers()
        assert len(result) == 1
        assert result[0]["name"] == ""
        assert result[0]["protocol"] == "SAML2"


class TestGetIdentityProvider:
    """Test get_identity_provider() — MCP-6-004, AC-02."""
    
    def test_get_idp_success(self):
        mock_idp = Mock()
        mock_idp.id = "ocid1.idp.oc1..idp123"
        mock_idp.name = "SAML-Provider"
        mock_idp.description = "SAML 2.0 IdP"
        mock_idp.protocol = "SAML2"
        mock_idp.issuer_url = "https://idp.example.com"
        mock_idp.redirect_url = "https://redirect.example.com"
        mock_idp.metadata_url = "https://metadata.example.com"
        mock_idp.lifecycle_state = "ACTIVE"
        mock_idp.time_created = "2026-01-15T10:30:00Z"
        
        mock_response = Mock()
        mock_response.data = mock_idp
        factory = MockIdpFactory({"get_idp_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.get_identity_provider("ocid1.idp.oc1..idp123")
        assert result["id"] == "ocid1.idp.oc1..idp123"
        assert result["protocol"] == "SAML2"
        assert result["metadata_url"] == "https://metadata.example.com"
    
    def test_get_idp_oidc(self):
        mock_idp = Mock()
        mock_idp.id = "oidc123"
        mock_idp.name = "OIDC-Provider"
        mock_idp.description = "OIDC IdP"
        mock_idp.protocol = "OIDC"
        mock_idp.issuer_url = "https://oidc.example.com"
        mock_idp.redirect_url = None
        mock_idp.metadata_url = None
        mock_idp.lifecycle_state = "ACTIVE"
        mock_idp.time_created = None
        
        mock_response = Mock()
        mock_response.data = mock_idp
        factory = MockIdpFactory({"get_idp_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.get_identity_provider("oidc123")
        assert result["protocol"] == "OIDC"
    
    def test_get_idp_not_found(self):
        factory = MockIdpFactory({"not_found_on_get_idp": True})
        service = IdentityProviderService(factory)
        result = service.get_identity_provider("nonexistent")
        assert result == {}
    
    def test_get_idp_handles_exception(self):
        factory = MockIdpFactory({"raise_on_get_idp": True})
        service = IdentityProviderService(factory)
        result = service.get_identity_provider("idp1")
        assert result == {}
    
    def test_get_idp_none_values(self):
        mock_idp = Mock()
        mock_idp.id = "p1"
        mock_idp.name = None
        mock_idp.description = None
        mock_idp.protocol = None
        mock_idp.issuer_url = None
        mock_idp.redirect_url = None
        mock_idp.metadata_url = None
        mock_idp.lifecycle_state = None
        mock_idp.time_created = None
        
        mock_response = Mock()
        mock_response.data = mock_idp
        factory = MockIdpFactory({"get_idp_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.get_identity_provider("p1")
        assert result["name"] == ""
        assert result["protocol"] == "SAML2"
        assert result["lifecycle_state"] == "ACTIVE"


class TestListIdpMappings:
    """Test list_idp_mappings() — MCP-6-004, AC-03."""
    
    def test_list_mappings_empty(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockIdpFactory({"list_mappings_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_idp_mappings("idp1")
        assert result == []
    
    def test_list_mappings_single(self):
        mock_mapping = Mock()
        mock_mapping.id = "map123"
        mock_mapping.identity_provider_id = "ocid1.idp.oc1..idp123"
        mock_mapping.idp_group_name = "Administrators"
        mock_mapping.oci_group_id = "ocid1.group.oc1..group123"
        mock_mapping.description = "Admin group mapping"
        mock_mapping.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = [mock_mapping]
        factory = MockIdpFactory({"list_mappings_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_idp_mappings("idp1")
        assert len(result) == 1
        assert result[0]["idp_group_name"] == "Administrators"
    
    def test_list_mappings_multiple(self):
        m1 = Mock(id="m1", identity_provider_id="idp1", idp_group_name="G1", oci_group_id="g1", description="D1", lifecycle_state="ACTIVE")
        m2 = Mock(id="m2", identity_provider_id="idp1", idp_group_name="G2", oci_group_id="g2", description="D2", lifecycle_state="ACTIVE")
        mock_response = Mock()
        mock_response.data = [m1, m2]
        factory = MockIdpFactory({"list_mappings_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_idp_mappings("idp1")
        assert len(result) == 2
    
    def test_list_mappings_handles_exception(self):
        factory = MockIdpFactory({"raise_on_list_mappings": True})
        service = IdentityProviderService(factory)
        result = service.list_idp_mappings("idp1")
        assert result == []
    
    def test_list_mappings_none_values(self):
        mock_mapping = Mock()
        mock_mapping.id = "m1"
        mock_mapping.identity_provider_id = "idp1"
        mock_mapping.idp_group_name = None
        mock_mapping.oci_group_id = "g1"
        mock_mapping.description = None
        mock_mapping.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = [mock_mapping]
        factory = MockIdpFactory({"list_mappings_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.list_idp_mappings("idp1")
        assert result[0]["idp_group_name"] == ""


class TestCreateIdpMapping:
    """Test create_idp_mapping() — MCP-6-004, AC-04."""
    
    def test_create_mapping_success(self):
        mock_mapping = Mock()
        mock_mapping.id = "newmap123"
        mock_mapping.identity_provider_id = "ocid1.idp.oc1..idp123"
        mock_mapping.idp_group_name = "NewGroup"
        mock_mapping.oci_group_id = "ocid1.group.oc1..group123"
        mock_mapping.description = "New mapping"
        mock_mapping.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_mapping
        factory = MockIdpFactory({"create_mapping_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.create_idp_mapping(
            idp_id="ocid1.idp.oc1..idp123",
            idp_group_name="NewGroup",
            oci_group_id="ocid1.group.oc1..group123",
            description="New mapping"
        )
        assert result["id"] == "newmap123"
        assert result["idp_group_name"] == "NewGroup"
    
    def test_create_mapping_minimal(self):
        mock_mapping = Mock()
        mock_mapping.id = "nm2"
        mock_mapping.identity_provider_id = "idp1"
        mock_mapping.idp_group_name = "Minimal"
        mock_mapping.oci_group_id = "g1"
        mock_mapping.description = ""
        mock_mapping.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_mapping
        factory = MockIdpFactory({"create_mapping_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.create_idp_mapping(
            idp_id="idp1",
            idp_group_name="Minimal",
            oci_group_id="g1"
        )
        assert result["id"] == "nm2"
    
    def test_create_mapping_handles_exception(self):
        factory = MockIdpFactory({"raise_on_create_mapping": True})
        service = IdentityProviderService(factory)
        result = service.create_idp_mapping(
            idp_id="idp1",
            idp_group_name="G",
            oci_group_id="g1"
        )
        assert result == {}
    
    def test_create_mapping_empty_description(self):
        mock_mapping = Mock()
        mock_mapping.id = "nm3"
        mock_mapping.identity_provider_id = "idp1"
        mock_mapping.idp_group_name = "TestGroup"
        mock_mapping.oci_group_id = "g1"
        mock_mapping.description = ""
        mock_mapping.lifecycle_state = "ACTIVE"
        
        mock_response = Mock()
        mock_response.data = mock_mapping
        factory = MockIdpFactory({"create_mapping_response": mock_response})
        service = IdentityProviderService(factory)
        result = service.create_idp_mapping(
            idp_id="idp1",
            idp_group_name="TestGroup",
            oci_group_id="g1",
            description=""
        )
        assert result["description"] == ""
