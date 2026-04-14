"""Unit tests for Identity Domain Service — MCP-6-001.

Tests cover:
- list_identity_domains()
- get_identity_domain()
- detect_primary_domain()
- list_secondary_domains()
- get_domain_type()

Requirements: ≥20 tests, >80% coverage
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from mcp_service.tools.identity_domains import IdentityDomainService


class MockDomainFactory:
    """Mock client factory for testing. MCP-6-001."""
    
    def __init__(self, client_data=None):
        self.client_data = client_data or {}
    
    def get_client(self, client_type):
        if client_type == "identitydomains":
            mock_client = Mock()
            if self.client_data.get("raise_on_list"):
                mock_client.list_identity_domains.side_effect = Exception("API Error")
            elif self.client_data.get("raise_on_get"):
                mock_client.get_identity_domain.side_effect = Exception("API Error")
            else:
                mock_client.list_identity_domains.return_value = self.client_data.get("list_response")
                mock_client.get_identity_domain.return_value = self.client_data.get("get_response")
            return mock_client
        return None


class TestIdentityDomainServiceInit:
    """Test IdentityDomainService initialization. MCP-6-001."""
    
    def test_init_with_factory(self):
        """Test service initializes with factory. Satisfies: MCP-6-001, AC-01."""
        factory = MockDomainFactory()
        service = IdentityDomainService(factory)
        assert service._factory is factory
        assert service._client is None
    
    def test_client_lazy_loading(self):
        """Test client is loaded on first access. Satisfies: MCP-6-001, AC-01."""
        factory = MockDomainFactory()
        service = IdentityDomainService(factory)
        assert service._client is None
        _ = service.client
        assert service._client is not None


class TestListIdentityDomains:
    """Test list_identity_domains() method. MCP-6-001."""
    
    def test_list_domains_empty(self):
        """Test listing returns empty list when no domains. Satisfies: MCP-6-001, AC-01."""
        mock_response = Mock()
        mock_response.data = []
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains()
        assert result == []
    
    def test_list_domains_single_primary(self):
        """Test listing returns single primary domain. Satisfies: MCP-6-001, AC-01."""
        mock_domain = Mock()
        mock_domain.id = "ocid1.identitydomain.oc1..primary123"
        mock_domain.display_name = "Primary Domain"
        mock_domain.description = "Primary OCI Native Domain"
        mock_domain.is_primary = True
        mock_domain.domain_type = "OCI_NATIVE"
        mock_domain.lifecycle_state = "ACTIVE"
        mock_domain.time_created = "2026-01-15T10:30:00Z"
        mock_domain.home_region = "us-ashburn-1"
        
        mock_response = Mock()
        mock_response.data = [mock_domain]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains()
        assert len(result) == 1
        assert result[0]["id"] == "ocid1.identitydomain.oc1..primary123"
        assert result[0]["display_name"] == "Primary Domain"
        assert result[0]["is_primary"] is True
        assert result[0]["domain_type"] == "OCI_NATIVE"
    
    def test_list_domains_multiple_mixed(self):
        """Test listing returns multiple domains with primary and secondary. Satisfies: MCP-6-001, AC-01."""
        mock_primary = Mock()
        mock_primary.id = "ocid1.identitydomain.oc1..primary123"
        mock_primary.display_name = "Primary"
        mock_primary.description = ""
        mock_primary.is_primary = True
        mock_primary.domain_type = "OCI_NATIVE"
        mock_primary.lifecycle_state = "ACTIVE"
        mock_primary.time_created = None
        mock_primary.home_region = "us-ashburn-1"
        
        mock_secondary = Mock()
        mock_secondary.id = "ocid1.identitydomain.oc1..secondary456"
        mock_secondary.display_name = "Federated Domain"
        mock_secondary.description = "AD FS Integration"
        mock_secondary.is_primary = False
        mock_secondary.domain_type = "FEDERATED"
        mock_secondary.lifecycle_state = "ACTIVE"
        mock_secondary.time_created = "2026-02-20T14:00:00Z"
        mock_secondary.home_region = "eu-frankfurt-1"
        
        mock_response = Mock()
        mock_response.data = [mock_primary, mock_secondary]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains()
        assert len(result) == 2
        assert result[0]["is_primary"] is True
        assert result[1]["is_primary"] is False
        assert result[1]["domain_type"] == "FEDERATED"
    
    def test_list_domains_with_lifecycle_filter(self):
        """Test listing with lifecycle_state filter. Satisfies: MCP-6-001, AC-01."""
        mock_response = Mock()
        mock_response.data = []
        mock_client = Mock()
        mock_client.list_identity_domains.return_value = mock_response
        factory = MockDomainFactory()
        factory._mock_client = mock_client
        factory.get_client = lambda ct: mock_client if ct == "identitydomains" else None
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains(lifecycle_state="CREATING")
        mock_client.list_identity_domains.assert_called_once_with(
            lifecycle_state="CREATING",
            limit=100,
        )
    
    def test_list_domains_with_limit(self):
        """Test listing with custom limit. Satisfies: MCP-6-001, AC-01."""
        mock_response = Mock()
        mock_response.data = []
        mock_client = Mock()
        mock_client.list_identity_domains.return_value = mock_response
        factory = MockDomainFactory()
        factory._mock_client = mock_client
        factory.get_client = lambda ct: mock_client if ct == "identitydomains" else None
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains(limit=50)
        mock_client.list_identity_domains.assert_called_once_with(
            lifecycle_state="ACTIVE",
            limit=50,
        )
    
    def test_list_domains_handles_exception(self):
        """Test listing handles API exception gracefully. Satisfies: MCP-6-001, AC-01."""
        factory = MockDomainFactory({"raise_on_list": True})
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains()
        assert result == []
    
    def test_list_domains_default_none_values(self):
        """Test listing handles None values in response. Satisfies: MCP-6-001, AC-01."""
        mock_domain = Mock()
        mock_domain.id = "ocid1.identitydomain.oc1..test123"
        mock_domain.display_name = None
        mock_domain.description = None
        mock_domain.is_primary = False
        mock_domain.domain_type = None
        mock_domain.lifecycle_state = "ACTIVE"
        mock_domain.time_created = None
        mock_domain.home_region = None
        
        mock_response = Mock()
        mock_response.data = [mock_domain]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.list_identity_domains()
        assert result[0]["display_name"] == ""
        assert result[0]["description"] == ""
        assert result[0]["domain_type"] == "OCI_NATIVE"


class TestGetIdentityDomain:
    """Test get_identity_domain() method. MCP-6-001."""
    
    def test_get_domain_success(self):
        """Test getting domain by OCID succeeds. Satisfies: MCP-6-001, AC-02."""
        mock_domain = Mock()
        mock_domain.id = "ocid1.identitydomain.oc1..domain123"
        mock_domain.display_name = "Test Domain"
        mock_domain.description = "Test Description"
        mock_domain.is_primary = False
        mock_domain.domain_type = "FEDERATED"
        mock_domain.lifecycle_state = "ACTIVE"
        mock_domain.time_created = "2026-03-01T12:00:00Z"
        mock_domain.home_region = "uk-london-1"
        mock_domain.url = "https://idcs-abc123.identity.oraclecloud.com"
        mock_domain.replica_regions = ["eu-frankfurt-1", "us-ashburn-1"]
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockDomainFactory({"get_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.get_identity_domain("ocid1.identitydomain.oc1..domain123")
        assert result["id"] == "ocid1.identitydomain.oc1..domain123"
        assert result["display_name"] == "Test Domain"
        assert result["is_primary"] is False
        assert result["url"] == "https://idcs-abc123.identity.oraclecloud.com"
        assert len(result["replica_regions"]) == 2
    
    def test_get_domain_empty_response(self):
        """Test getting domain returns empty dict on error. Satisfies: MCP-6-001, AC-02."""
        factory = MockDomainFactory({"raise_on_get": True})
        service = IdentityDomainService(factory)
        
        result = service.get_identity_domain("invalid-id")
        assert result == {}
    
    def test_get_domain_none_values(self):
        """Test getting domain handles None values. Satisfies: MCP-6-001, AC-02."""
        mock_domain = Mock()
        mock_domain.id = "ocid1.identitydomain.oc1..domain123"
        mock_domain.display_name = None
        mock_domain.description = None
        mock_domain.is_primary = None
        mock_domain.domain_type = None
        mock_domain.lifecycle_state = "ACTIVE"
        mock_domain.time_created = None
        mock_domain.home_region = None
        mock_domain.url = None
        mock_domain.replica_regions = None
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockDomainFactory({"get_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.get_identity_domain("ocid1.identitydomain.oc1..domain123")
        assert result["display_name"] == ""
        assert result["description"] == ""
        assert result["is_primary"] is False
        assert result["domain_type"] == "OCI_NATIVE"
        assert result["replica_regions"] == []


class TestDetectPrimaryDomain:
    """Test detect_primary_domain() method. MCP-6-001."""
    
    def test_detect_primary_found(self):
        """Test detecting primary domain when one exists. Satisfies: MCP-6-001, AC-03."""
        mock_primary = Mock()
        mock_primary.id = "ocid1.identitydomain.oc1..primary123"
        mock_primary.display_name = "Primary"
        mock_primary.description = ""
        mock_primary.is_primary = True
        mock_primary.domain_type = "OCI_NATIVE"
        mock_primary.lifecycle_state = "ACTIVE"
        mock_primary.time_created = None
        mock_primary.home_region = "us-ashburn-1"
        
        mock_response = Mock()
        mock_response.data = [mock_primary]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.detect_primary_domain()
        assert result == "ocid1.identitydomain.oc1..primary123"
    
    def test_detect_primary_not_found(self):
        """Test detecting primary returns None when no primary. Satisfies: MCP-6-001, AC-03."""
        mock_secondary = Mock()
        mock_secondary.id = "ocid1.identitydomain.oc1..secondary456"
        mock_secondary.display_name = "Secondary"
        mock_secondary.description = ""
        mock_secondary.is_primary = False
        mock_secondary.domain_type = "FEDERATED"
        mock_secondary.lifecycle_state = "ACTIVE"
        mock_secondary.time_created = None
        mock_secondary.home_region = "eu-frankfurt-1"
        
        mock_response = Mock()
        mock_response.data = [mock_secondary]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.detect_primary_domain()
        assert result is None
    
    def test_detect_primary_handles_exception(self):
        """Test detecting primary handles exception. Satisfies: MCP-6-001, AC-03."""
        factory = MockDomainFactory({"raise_on_list": True})
        service = IdentityDomainService(factory)
        
        result = service.detect_primary_domain()
        assert result is None


class TestListSecondaryDomains:
    """Test list_secondary_domains() method. MCP-6-001."""
    
    def test_list_secondary_only_secondaries(self):
        """Test listing secondary domains filters out primary. Satisfies: MCP-6-001, AC-04."""
        mock_primary = Mock()
        mock_primary.id = "ocid1.identitydomain.oc1..primary123"
        mock_primary.display_name = "Primary"
        mock_primary.is_primary = True
        mock_primary.domain_type = "OCI_NATIVE"
        mock_primary.lifecycle_state = "ACTIVE"
        mock_primary.time_created = None
        mock_primary.home_region = "us-ashburn-1"
        
        mock_secondary1 = Mock()
        mock_secondary1.id = "ocid1.identitydomain.oc1..secondary456"
        mock_secondary1.display_name = "Fed1"
        mock_secondary1.is_primary = False
        mock_secondary1.domain_type = "FEDERATED"
        mock_secondary1.lifecycle_state = "ACTIVE"
        mock_secondary1.time_created = None
        mock_secondary1.home_region = "eu-frankfurt-1"
        
        mock_secondary2 = Mock()
        mock_secondary2.id = "ocid1.identitydomain.oc1..secondary789"
        mock_secondary2.display_name = "Fed2"
        mock_secondary2.is_primary = False
        mock_secondary2.domain_type = "FEDERATED"
        mock_secondary2.lifecycle_state = "ACTIVE"
        mock_secondary2.time_created = None
        mock_secondary2.home_region = "uk-london-1"
        
        mock_response = Mock()
        mock_response.data = [mock_primary, mock_secondary1, mock_secondary2]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.list_secondary_domains()
        assert len(result) == 2
        assert all(not d["is_primary"] for d in result)
    
    def test_list_secondary_empty(self):
        """Test listing secondary returns empty when only primary exists. Satisfies: MCP-6-001, AC-04."""
        mock_primary = Mock()
        mock_primary.id = "ocid1.identitydomain.oc1..primary123"
        mock_primary.display_name = "Primary"
        mock_primary.is_primary = True
        mock_primary.domain_type = "OCI_NATIVE"
        mock_primary.lifecycle_state = "ACTIVE"
        mock_primary.time_created = None
        mock_primary.home_region = "us-ashburn-1"
        
        mock_response = Mock()
        mock_response.data = [mock_primary]
        factory = MockDomainFactory({"list_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.list_secondary_domains()
        assert result == []
    
    def test_list_secondary_handles_exception(self):
        """Test listing secondary handles exception. Satisfies: MCP-6-001, AC-04."""
        factory = MockDomainFactory({"raise_on_list": True})
        service = IdentityDomainService(factory)
        
        result = service.list_secondary_domains()
        assert result == []


class TestGetDomainType:
    """Test get_domain_type() method. MCP-6-001."""
    
    def test_get_domain_type_oci_native(self):
        """Test getting domain type returns OCI_NATIVE. Satisfies: MCP-6-001, AC-05."""
        mock_domain = Mock()
        mock_domain.id = "ocid1.identitydomain.oc1..native123"
        mock_domain.display_name = "Native"
        mock_domain.description = ""
        mock_domain.is_primary = True
        mock_domain.domain_type = "OCI_NATIVE"
        mock_domain.lifecycle_state = "ACTIVE"
        mock_domain.time_created = None
        mock_domain.home_region = "us-ashburn-1"
        mock_domain.url = None
        mock_domain.replica_regions = []
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockDomainFactory({"get_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.get_domain_type("ocid1.identitydomain.oc1..native123")
        assert result == "OCI_NATIVE"
    
    def test_get_domain_type_federated(self):
        """Test getting domain type returns FEDERATED. Satisfies: MCP-6-001, AC-05."""
        mock_domain = Mock()
        mock_domain.id = "ocid1.identitydomain.oc1..federated456"
        mock_domain.display_name = "Federated"
        mock_domain.description = "AD FS"
        mock_domain.is_primary = False
        mock_domain.domain_type = "FEDERATED"
        mock_domain.lifecycle_state = "ACTIVE"
        mock_domain.time_created = None
        mock_domain.home_region = "eu-frankfurt-1"
        mock_domain.url = None
        mock_domain.replica_regions = []
        
        mock_response = Mock()
        mock_response.data = mock_domain
        factory = MockDomainFactory({"get_response": mock_response})
        service = IdentityDomainService(factory)
        
        result = service.get_domain_type("ocid1.identitydomain.oc1..federated456")
        assert result == "FEDERATED"
    
    def test_get_domain_type_handles_exception(self):
        """Test getting domain type handles exception. Satisfies: MCP-6-001, AC-05."""
        factory = MockDomainFactory({"raise_on_get": True})
        service = IdentityDomainService(factory)
        
        result = service.get_domain_type("invalid-id")
        assert result == "OCI_NATIVE"  # Default on error
