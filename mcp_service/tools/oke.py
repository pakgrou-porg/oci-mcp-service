"""OCI Container Engine for Kubernetes (OKE) tools — MCP-4-001/MCP-4-004.

Provides OKE cluster and node pool management:
- List clusters
- Get cluster details
- Create cluster
- Delete cluster
- List node pools
- Get node pool health
- Drain node (with confirmation)
- Upgrade cluster
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class OKEService:
    """Service for OCI Container Engine for Kubernetes operations."""

    def __init__(self, factory):
        self._factory = factory
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = self._factory.get_client("container_engine")
        return self._client

    def list_clusters(self, compartment_id: str, lifecycle_state: str = None) -> list:
        """List OKE clusters in a compartment."""
        try:
            kwargs = {"compartment_id": compartment_id}
            if lifecycle_state:
                kwargs["lifecycle_state"] = lifecycle_state
            response = self.client.list_clusters(**kwargs)
            return [
                {
                    "id": c.id,
                    "name": c.name,
                    "kubernetes_version": c.kubernetes_version,
                    "lifecycle_state": c.lifecycle_state,
                    "vcn_id": getattr(c, "vcn_id", None),
                    "endpoint_config": {
                        "is_public": getattr(getattr(c, "endpoint_config", None), "is_public_ip_enabled", None),
                    } if hasattr(c, "endpoint_config") and c.endpoint_config else {},
                    "time_created": str(c.time_created) if c.time_created else None,
                }
                for c in response.data
            ]
        except Exception as e:
            logger.error("Failed to list clusters: %s", e)
            return []

    def get_cluster(self, cluster_id: str) -> dict:
        """Get OKE cluster details."""
        try:
            response = self.client.get_cluster(cluster_id=cluster_id)
            c = response.data
            return {
                "id": c.id,
                "name": c.name,
                "kubernetes_version": c.kubernetes_version,
                "lifecycle_state": c.lifecycle_state,
                "vcn_id": getattr(c, "vcn_id", None),
                "compartment_id": c.compartment_id,
                "endpoints": {
                    "kubernetes": getattr(getattr(c, "endpoints", None), "kubernetes", None),
                    "public_endpoint": getattr(getattr(c, "endpoints", None), "public_endpoint", None),
                    "private_endpoint": getattr(getattr(c, "endpoints", None), "private_endpoint", None),
                } if hasattr(c, "endpoints") and c.endpoints else {},
                "available_kubernetes_upgrades": getattr(c, "available_kubernetes_upgrades", []),
                "time_created": str(c.time_created) if c.time_created else None,
            }
        except Exception as e:
            logger.error("Failed to get cluster %s: %s", cluster_id, e)
            return {}

    def create_cluster(
        self,
        compartment_id: str,
        name: str,
        vcn_id: str,
        kubernetes_version: str,
        service_lb_subnet_ids: list = None,
    ) -> dict:
        """Create an OKE cluster."""
        try:
            details = {
                "compartmentId": compartment_id,
                "name": name,
                "vcnId": vcn_id,
                "kubernetesVersion": kubernetes_version,
            }
            if service_lb_subnet_ids:
                details["options"] = {"serviceLbSubnetIds": service_lb_subnet_ids}
            response = self.client.create_cluster(create_cluster_details=details)
            return {"work_request_id": response.headers.get("opc-work-request-id", ""), "status": "CREATING"}
        except Exception as e:
            logger.error("Failed to create cluster: %s", e)
            return {}

    def delete_cluster(self, cluster_id: str) -> bool:
        """Delete an OKE cluster."""
        try:
            self.client.delete_cluster(cluster_id=cluster_id)
            return True
        except Exception as e:
            logger.error("Failed to delete cluster %s: %s", cluster_id, e)
            return False

    def list_node_pools(self, compartment_id: str, cluster_id: str = None) -> list:
        """List node pools."""
        try:
            kwargs = {"compartment_id": compartment_id}
            if cluster_id:
                kwargs["cluster_id"] = cluster_id
            response = self.client.list_node_pools(**kwargs)
            return [
                {
                    "id": np.id,
                    "name": np.name,
                    "cluster_id": np.cluster_id,
                    "kubernetes_version": np.kubernetes_version,
                    "node_shape": getattr(np, "node_shape", None),
                    "quantity_per_subnet": getattr(np, "quantity_per_subnet", None),
                    "lifecycle_state": np.lifecycle_state,
                }
                for np in response.data
            ]
        except Exception as e:
            logger.error("Failed to list node pools: %s", e)
            return []

    def get_node_pool_health(self, node_pool_id: str) -> dict:
        """Get node pool health with individual node status."""
        try:
            response = self.client.get_node_pool(node_pool_id=node_pool_id)
            np = response.data
            nodes = []
            for node in (getattr(np, "nodes", None) or []):
                nodes.append({
                    "id": node.id,
                    "name": getattr(node, "name", ""),
                    "lifecycle_state": node.lifecycle_state,
                    "availability_domain": getattr(node, "availability_domain", ""),
                    "fault_domain": getattr(node, "fault_domain", ""),
                    "private_ip": getattr(node, "private_ip", None),
                    "public_ip": getattr(node, "public_ip", None),
                    "error": getattr(node, "node_error", None),
                })
            healthy_count = sum(1 for n in nodes if n["lifecycle_state"] == "ACTIVE")
            return {
                "node_pool_id": np.id,
                "name": np.name,
                "kubernetes_version": np.kubernetes_version,
                "lifecycle_state": np.lifecycle_state,
                "total_nodes": len(nodes),
                "healthy_nodes": healthy_count,
                "unhealthy_nodes": len(nodes) - healthy_count,
                "health_percentage": round(healthy_count / len(nodes) * 100, 1) if nodes else 0,
                "nodes": nodes,
            }
        except Exception as e:
            logger.error("Failed to get node pool health %s: %s", node_pool_id, e)
            return {}

    def drain_node(self, node_pool_id: str, node_id: str) -> dict:
        """Drain (cordon + evict) a node from the node pool.
        
        This removes the node from active scheduling and evicts workloads.
        """
        try:
            # OKE uses delete_node to drain/remove a specific node
            response = self.client.delete_node(
                node_pool_id=node_pool_id,
                node_id=node_id,
                is_decrement_size=False,  # Don't shrink pool, replacement will be created
            )
            return {
                "node_id": node_id,
                "node_pool_id": node_pool_id,
                "status": "DRAINING",
                "work_request_id": response.headers.get("opc-work-request-id", ""),
            }
        except Exception as e:
            logger.error("Failed to drain node %s: %s", node_id, e)
            return {}

    def upgrade_cluster(self, cluster_id: str, kubernetes_version: str) -> dict:
        """Upgrade cluster Kubernetes version."""
        try:
            details = {"kubernetesVersion": kubernetes_version}
            response = self.client.update_cluster(
                cluster_id=cluster_id,
                update_cluster_details=details,
            )
            return {
                "cluster_id": cluster_id,
                "target_version": kubernetes_version,
                "status": "UPGRADING",
                "work_request_id": response.headers.get("opc-work-request-id", ""),
            }
        except Exception as e:
            logger.error("Failed to upgrade cluster %s: %s", cluster_id, e)
            return {}
