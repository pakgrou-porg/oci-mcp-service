"""Unit tests for IAM Enhanced Policy Management — MCP-6-005.

Requirements: ≥20 tests, >80% coverage
"""

import pytest
from unittest.mock import Mock
from mcp_service.tools.iam import IAMService


class MockIamFactory:
    """Mock client factory for IAM testing. MCP-6-005."""
    
    def __init__(self, client_data=None):
        self.client_data = client_data or {}
        self._mock_client = self._create_mock_client()
    
    def _create_mock_client(self):
        mock_client = Mock()
        d = self.client_data
        
        if d.get("raise_on_list_policies"):
            mock_client.list_policies.side_effect = Exception("API Error")
        elif d.get("list_policies_response"):
            mock_client.list_policies.return_value = d["list_policies_response"]
        
        return mock_client
    
    def get_client(self, client_type):
        return self._mock_client if client_type == "identity" else None


class TestListPoliciesByDomain:
    """Test list_policies_by_domain() — MCP-6-005, AC-01."""
    
    def test_list_policies_by_domain_empty(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockIamFactory({"list_policies_response": mock_response})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1")
        assert result == []
    
    def test_list_policies_by_domain_single(self):
        mock_policy = Mock()
        mock_policy.id = "ocid1.policy.oc1..pol123"
        mock_policy.name = "AllowAdmins"
        mock_policy.description = "Allow admins to manage resources"
        mock_policy.statements = ["Allow group admins to manage all-resources in compartment abc123"]
        mock_policy.lifecycle_state = "ACTIVE"
        mock_policy.time_created = "2026-01-15T10:30:00Z"
        mock_policy.compartment_id = "ocid1.compartment.oc1..comp123"
        
        mock_response = Mock()
        mock_response.data = [mock_policy]
        factory = MockIamFactory({"list_policies_response": mock_response})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1")
        assert len(result) == 1
        assert result[0]["id"] == "ocid1.policy.oc1..pol123"
        assert result[0]["domain_id"] == "domain1"
    
    def test_list_policies_by_domain_multiple(self):
        p1 = Mock(id="p1", name="P1", description="D1", statements=["s1"], lifecycle_state="ACTIVE", time_created=None, compartment_id="c1")
        p2 = Mock(id="p2", name="P2", description="D2", statements=["s2"], lifecycle_state="ACTIVE", time_created=None, compartment_id="c2")
        mock_response = Mock()
        mock_response.data = [p1, p2]
        factory = MockIamFactory({"list_policies_response": mock_response})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1")
        assert len(result) == 2
    
    def test_list_policies_by_domain_filters_lifecycle_state(self):
        p1 = Mock()
        p1.id = "p1"
        p1.name = "P1"
        p1.description = "D1"
        p1.statements = []
        p1.lifecycle_state = "ACTIVE"
        p1.time_created = None
        p1.compartment_id = "c1"
        
        p2 = Mock()
        p2.id = "p2"
        p2.name = "P2"
        p2.description = "D2"
        p2.statements = []
        p2.lifecycle_state = "DELETING"
        p2.time_created = None
        p2.compartment_id = "c2"
        
        mock_response = Mock()
        mock_response.data = [p1, p2]
        factory = MockIamFactory({"list_policies_response": mock_response})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1", lifecycle_state="ACTIVE")
        assert len(result) == 1
        assert result[0]["name"] == "P1"
    
    def test_list_policies_by_domain_with_compartment_id(self):
        mock_response = Mock()
        mock_response.data = []
        factory = MockIamFactory({"list_policies_response": mock_response})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1", compartment_id="comp1")
        assert result == []
    
    def test_list_policies_by_domain_handles_exception(self):
        factory = MockIamFactory({"raise_on_list_policies": True})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1")
        assert result == []
    
    def test_list_policies_by_domain_none_values(self):
        mock_policy = Mock()
        mock_policy.id = "p1"
        mock_policy.name = None
        mock_policy.description = None
        mock_policy.statements = None
        mock_policy.lifecycle_state = "ACTIVE"
        mock_policy.time_created = None
        mock_policy.compartment_id = "c1"
        
        mock_response = Mock()
        mock_response.data = [mock_policy]
        factory = MockIamFactory({"list_policies_response": mock_response})
        service = IAMService(factory)
        result = service.list_policies_by_domain("domain1")
        assert len(result) == 1
        assert result[0]["name"] == ""
        assert result[0]["statements"] == []


class TestValidatePolicySyntax:
    """Test validate_policy_syntax() — MCP-6-005, AC-02."""
    
    def test_validate_empty_policy(self):
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax("")
        assert result["valid"] is False
        assert len(result["errors"]) > 0
        assert "empty" in result["errors"][0].lower()
    
    def test_validate_whitespace_only(self):
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax("   \n\n  ")
        assert result["valid"] is False
    
    def test_validate_valid_allow_statement(self):
        policy = "Allow group admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is True
        assert result["statement_count"] == 1
    
    def test_validate_valid_deny_statement(self):
        policy = "Deny group users to delete buckets in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is True
    
    def test_validate_invalid_statement_no_allow_deny(self):
        policy = "Grant group admins to manage resources"
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is False
        assert any("ALLOW or DENY" in e for e in result["errors"])
    
    def test_validate_multiple_statements(self):
        policy = """Allow group admins to manage all-resources in compartment abc123
Allow group devs to read instances in compartment abc123"""
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is True
        assert result["statement_count"] == 2
    
    def test_validate_with_comments(self):
        policy = """# This is a comment
Allow group admins to manage all-resources in compartment abc123
# Another comment"""
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is True
        assert result["statement_count"] == 1
    
    def test_validate_warning_no_group(self):
        policy = "Allow admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is True
        assert any("GROUP" in w for w in result["warnings"])
    
    def test_validate_warning_no_action(self):
        policy = "Allow group admins all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy)
        assert result["valid"] is True
        assert any("action" in w.lower() for w in result["warnings"])
    
    def test_validate_with_domain_id(self):
        policy = "Allow group admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.validate_policy_syntax(policy, domain_id="domain1")
        assert result["domain_id"] == "domain1"


class TestPolicySimulate:
    """Test policy_simulate() — MCP-6-005, AC-03."""
    
    def test_simulate_invalid_policy(self):
        policy = "Invalid policy statement"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="ocid1.bucket.oc1..bucket123",
            action="DELETE"
        )
        assert result["simulation_result"] == "INVALID"
        assert "validation_errors" in result
    
    def test_simulate_allow_effect(self):
        policy = "Allow group admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="ocid1.bucket.oc1..bucket123",
            action="DELETE"
        )
        assert result["simulation_result"] == "ALLOW"
        assert result["matching_statement"] is not None
    
    def test_simulate_deny_effect(self):
        policy = "Deny group users to delete buckets in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="ocid1.bucket.oc1..bucket123",
            action="DELETE"
        )
        assert result["simulation_result"] == "DENY"
    
    def test_simulate_with_wildcard(self):
        policy = "Allow group admins to manage * in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="ocid1.bucket.oc1..bucket123",
            action="DELETE"
        )
        assert result["simulation_result"] == "ALLOW"
    
    def test_simulate_with_all_keyword(self):
        policy = "Allow group admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="ocid1.bucket.oc1..bucket123",
            action="DELETE"
        )
        assert result["simulation_result"] == "ALLOW"
    
    def test_simulate_returns_user_id(self):
        policy = "Allow group admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user123",
            resource="resource1",
            action="ACTION1"
        )
        assert result["user_id"] == "user123"
    
    def test_simulate_returns_domain_id(self):
        policy = "Allow group admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="resource1",
            action="ACTION1",
            domain_id="domain1"
        )
        assert result["domain_id"] == "domain1"
    
    def test_simulate_returns_validation_warnings(self):
        policy = "Allow admins to manage all-resources in compartment abc123"
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=policy,
            user_id="user1",
            resource="resource1"
        )
        assert "validation_warnings" in result
    
    def test_simulate_error_handling(self):
        service = IAMService(MockIamFactory())
        result = service.policy_simulate(
            policy_text=None,
            user_id="user1",
            resource="resource1"
        )
        assert result["simulation_result"] in ["INVALID", "ERROR"]
