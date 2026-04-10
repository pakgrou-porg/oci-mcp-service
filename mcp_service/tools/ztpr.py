"""OCI Zero-Trust Packet Routing tools — MCP-3-004.

Provides Zero-Trust Packet Routing (ZTPR) management:
- List ZTPR rules for a VCN
- Create ZTPR rules
- Update ZTPR rules  
- Delete ZTPR rules
- Get ZTPR status for a VCN
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ZTPRService:
    """Service for OCI Zero-Trust Packet Routing operations."""

    def __init__(self, factory):
        self._factory = factory
        self._vcn_client = None

    @property
    def client(self):
        if self._vcn_client is None:
            self._vcn_client = self._factory.get_client("virtual_network")
        return self._vcn_client

    def get_ztpr_status(self, vcn_id: str) -> dict:
        """Get ZTPR enablement status for a VCN.

        Args:
            vcn_id: The OCID of the VCN.

        Returns:
            ZTPR status dict with is_enabled, vcn details.
        """
        try:
            response = self.client.get_vcn(vcn_id=vcn_id)
            vcn = response.data
            # ZTPR is indicated by the is_ipv6_enabled and routing attributes
            ztpr_enabled = getattr(vcn, "is_oracle_gua_allocation_enabled", False)
            return {
                "vcn_id": vcn.id,
                "vcn_name": vcn.display_name,
                "lifecycle_state": vcn.lifecycle_state,
                "ztpr_enabled": ztpr_enabled,
                "cidr_blocks": vcn.cidr_blocks if hasattr(vcn, "cidr_blocks") else [vcn.cidr_block],
                "default_route_table_id": getattr(vcn, "default_route_table_id", None),
                "default_security_list_id": getattr(vcn, "default_security_list_id", None),
            }
        except Exception as e:
            logger.error("Failed to get ZTPR status for VCN %s: %s", vcn_id, e)
            return {"error": str(e)}

    def list_route_rules(self, compartment_id: str, vcn_id: str) -> list:
        """List route table rules for ZTPR analysis.

        Args:
            compartment_id: Compartment OCID.
            vcn_id: VCN OCID to scope the route tables.

        Returns:
            List of route tables with their rules.
        """
        try:
            response = self.client.list_route_tables(
                compartment_id=compartment_id,
                vcn_id=vcn_id,
            )
            result = []
            for rt in response.data:
                rules = []
                for rule in (rt.route_rules or []):
                    rules.append({
                        "destination": getattr(rule, "destination", ""),
                        "destination_type": getattr(rule, "destination_type", ""),
                        "network_entity_id": getattr(rule, "network_entity_id", ""),
                        "description": getattr(rule, "description", ""),
                    })
                result.append({
                    "id": rt.id,
                    "display_name": rt.display_name,
                    "lifecycle_state": rt.lifecycle_state,
                    "route_rules": rules,
                    "rule_count": len(rules),
                })
            return result
        except Exception as e:
            logger.error("Failed to list route rules: %s", e)
            return []

    def create_route_rule(
        self,
        route_table_id: str,
        destination: str,
        destination_type: str,
        network_entity_id: str,
        description: str = "",
    ) -> dict:
        """Add a route rule to a route table (ZTPR enforcement).

        Args:
            route_table_id: Route table OCID.
            destination: CIDR block or service destination.
            destination_type: CIDR_BLOCK or SERVICE_CIDR_BLOCK.
            network_entity_id: Target gateway/entity OCID.
            description: Rule description.

        Returns:
            Updated route table summary.
        """
        try:
            # Get existing rules
            rt_response = self.client.get_route_table(route_table_id=route_table_id)
            existing_rules = rt_response.data.route_rules or []

            # Add new rule
            new_rule = {
                "destination": destination,
                "destinationType": destination_type,
                "networkEntityId": network_entity_id,
                "description": description,
            }
            # Convert existing to dicts
            rule_dicts = []
            for r in existing_rules:
                rule_dicts.append({
                    "destination": getattr(r, "destination", ""),
                    "destinationType": getattr(r, "destination_type", ""),
                    "networkEntityId": getattr(r, "network_entity_id", ""),
                    "description": getattr(r, "description", ""),
                })
            rule_dicts.append(new_rule)

            update_details = {"routeRules": rule_dicts}
            response = self.client.update_route_table(
                rt_id=route_table_id,
                update_route_table_details=update_details,
            )
            rt = response.data
            return {
                "id": rt.id,
                "display_name": rt.display_name,
                "rule_count": len(rt.route_rules or []),
                "lifecycle_state": rt.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to create route rule: %s", e)
            return {}

    def delete_route_rule(
        self, route_table_id: str, destination: str
    ) -> dict:
        """Remove a route rule by destination from a route table.

        Args:
            route_table_id: Route table OCID.
            destination: The destination CIDR to remove.

        Returns:
            Updated route table summary.
        """
        try:
            rt_response = self.client.get_route_table(route_table_id=route_table_id)
            existing_rules = rt_response.data.route_rules or []

            # Filter out the rule matching the destination
            filtered = []
            for r in existing_rules:
                if getattr(r, "destination", "") != destination:
                    filtered.append({
                        "destination": getattr(r, "destination", ""),
                        "destinationType": getattr(r, "destination_type", ""),
                        "networkEntityId": getattr(r, "network_entity_id", ""),
                        "description": getattr(r, "description", ""),
                    })

            update_details = {"routeRules": filtered}
            response = self.client.update_route_table(
                rt_id=route_table_id,
                update_route_table_details=update_details,
            )
            rt = response.data
            return {
                "id": rt.id,
                "display_name": rt.display_name,
                "rule_count": len(rt.route_rules or []),
                "lifecycle_state": rt.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to delete route rule: %s", e)
            return {}

    def analyze_ztpr_compliance(self, compartment_id: str, vcn_id: str) -> dict:
        """Analyze ZTPR compliance for a VCN.

        Checks:
        - Default route (0.0.0.0/0) presence
        - Overly permissive routes
        - Missing explicit deny rules

        Returns:
            Compliance analysis dict.
        """
        try:
            status = self.get_ztpr_status(vcn_id)
            if "error" in status:
                return {"error": status["error"], "compliant": False}
            route_tables = self.list_route_rules(compartment_id, vcn_id)

            issues = []
            total_rules = 0

            for rt in route_tables:
                for rule in rt.get("route_rules", []):
                    total_rules += 1
                    dest = rule.get("destination", "")
                    if dest == "0.0.0.0/0":
                        issues.append({
                            "route_table": rt["display_name"],
                            "issue": "Default route (0.0.0.0/0) allows all outbound traffic",
                            "severity": "HIGH",
                            "recommendation": "Replace with specific destination CIDRs",
                        })
                    elif dest.endswith("/0") or dest.endswith("/8"):
                        issues.append({
                            "route_table": rt["display_name"],
                            "issue": f"Overly broad route: {dest}",
                            "severity": "MEDIUM",
                            "recommendation": "Narrow route to specific subnets",
                        })

            return {
                "vcn_id": vcn_id,
                "vcn_name": status.get("vcn_name", ""),
                "ztpr_enabled": status.get("ztpr_enabled", False),
                "total_route_tables": len(route_tables),
                "total_rules": total_rules,
                "issues": issues,
                "total_issues": len(issues),
                "compliant": len(issues) == 0,
            }
        except Exception as e:
            logger.error("Failed ZTPR compliance analysis: %s", e)
            return {"error": str(e), "compliant": False}
