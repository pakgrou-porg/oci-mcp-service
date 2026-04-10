"""Tests for OKE (Kubernetes) tools — MCP-4-001/MCP-4-004."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.oke import OKEService

class MockCluster:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.cluster.oc1..test")
        self.name = kw.get("name", "TestCluster")
        self.kubernetes_version = kw.get("kubernetes_version", "v1.28.2")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.vcn_id = kw.get("vcn_id", "ocid1.vcn.oc1..test")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")
        self.endpoint_config = None
        self.endpoints = None
        self.available_kubernetes_upgrades = kw.get("upgrades", ["v1.29.1"])
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")

class MockNodePool:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.nodepool.oc1..test")
        self.name = kw.get("name", "pool1")
        self.cluster_id = kw.get("cluster_id", "ocid1.cluster.oc1..test")
        self.kubernetes_version = kw.get("kubernetes_version", "v1.28.2")
        self.node_shape = kw.get("node_shape", "VM.Standard.E4.Flex")
        self.quantity_per_subnet = kw.get("quantity_per_subnet", 1)
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.nodes = kw.get("nodes", [])

class MockNode:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.node.oc1..test")
        self.name = kw.get("name", "node-1")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.availability_domain = kw.get("ad", "AD-1")
        self.fault_domain = kw.get("fd", "FD-1")
        self.private_ip = kw.get("private_ip", "10.0.1.5")
        self.public_ip = kw.get("public_ip", None)
        self.node_error = kw.get("error", None)

class MockResponse:
    def __init__(self, data, headers=None):
        self.data = data
        self.headers = headers or {}

@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f

@pytest.fixture
def service(factory):
    return OKEService(factory)

class TestListClusters:
    def test_returns_clusters(self, service):
        service.client.list_clusters.return_value = MockResponse([MockCluster(), MockCluster(name="C2")])
        result = service.list_clusters("comp-id")
        assert len(result) == 2
        assert result[0]["name"] == "TestCluster"

    def test_empty(self, service):
        service.client.list_clusters.return_value = MockResponse([])
        assert service.list_clusters("c") == []

    def test_error(self, service):
        service.client.list_clusters.side_effect = Exception("fail")
        assert service.list_clusters("c") == []

    def test_with_state_filter(self, service):
        service.client.list_clusters.return_value = MockResponse([])
        service.list_clusters("c", lifecycle_state="ACTIVE")
        service.client.list_clusters.assert_called_with(compartment_id="c", lifecycle_state="ACTIVE")

class TestGetCluster:
    def test_returns_details(self, service):
        service.client.get_cluster.return_value = MockResponse(MockCluster(name="Prod"))
        result = service.get_cluster("c-id")
        assert result["name"] == "Prod"
        assert result["kubernetes_version"] == "v1.28.2"

    def test_error(self, service):
        service.client.get_cluster.side_effect = Exception("fail")
        assert service.get_cluster("c") == {}

class TestCreateCluster:
    def test_creates(self, service):
        service.client.create_cluster.return_value = MockResponse(None, {"opc-work-request-id": "wr-123"})
        result = service.create_cluster("comp", "NewCluster", "vcn-id", "v1.28.2")
        assert result["work_request_id"] == "wr-123"

    def test_error(self, service):
        service.client.create_cluster.side_effect = Exception("fail")
        assert service.create_cluster("c", "n", "v", "k") == {}

class TestDeleteCluster:
    def test_deletes(self, service):
        service.client.delete_cluster.return_value = MockResponse(None)
        assert service.delete_cluster("c-id") is True

    def test_error(self, service):
        service.client.delete_cluster.side_effect = Exception("fail")
        assert service.delete_cluster("c") is False

class TestListNodePools:
    def test_returns_pools(self, service):
        service.client.list_node_pools.return_value = MockResponse([MockNodePool()])
        result = service.list_node_pools("comp")
        assert len(result) == 1
        assert result[0]["node_shape"] == "VM.Standard.E4.Flex"

    def test_error(self, service):
        service.client.list_node_pools.side_effect = Exception("fail")
        assert service.list_node_pools("c") == []

class TestGetNodePoolHealth:
    def test_all_healthy(self, service):
        nodes = [MockNode(), MockNode(id="n2", name="node-2")]
        np = MockNodePool(nodes=nodes)
        service.client.get_node_pool.return_value = MockResponse(np)
        result = service.get_node_pool_health("np-id")
        assert result["total_nodes"] == 2
        assert result["healthy_nodes"] == 2
        assert result["health_percentage"] == 100.0

    def test_unhealthy_node(self, service):
        nodes = [MockNode(), MockNode(id="n2", lifecycle_state="FAILED")]
        np = MockNodePool(nodes=nodes)
        service.client.get_node_pool.return_value = MockResponse(np)
        result = service.get_node_pool_health("np-id")
        assert result["unhealthy_nodes"] == 1
        assert result["health_percentage"] == 50.0

    def test_error(self, service):
        service.client.get_node_pool.side_effect = Exception("fail")
        assert service.get_node_pool_health("np") == {}

class TestDrainNode:
    def test_drains(self, service):
        service.client.delete_node.return_value = MockResponse(None, {"opc-work-request-id": "wr-456"})
        result = service.drain_node("np-id", "node-id")
        assert result["status"] == "DRAINING"

    def test_error(self, service):
        service.client.delete_node.side_effect = Exception("fail")
        assert service.drain_node("np", "n") == {}

class TestUpgradeCluster:
    def test_upgrades(self, service):
        service.client.update_cluster.return_value = MockResponse(None, {"opc-work-request-id": "wr-789"})
        result = service.upgrade_cluster("c-id", "v1.29.1")
        assert result["target_version"] == "v1.29.1"
        assert result["status"] == "UPGRADING"

    def test_error(self, service):
        service.client.update_cluster.side_effect = Exception("fail")
        assert service.upgrade_cluster("c", "v") == {}
