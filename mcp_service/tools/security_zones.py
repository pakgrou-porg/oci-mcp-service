"""OCI Security Zones tools — MCP-3-002.

Provides Security Zone management for compartments including:
- List security zones
- Get security zone details
- Enable/create security zones
- Check security zone compliance
- List security zone recipes (policy sets)
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class SecurityZoneService:
    """Service for OCI Security Zones operations."""

    def __init__(self, factory):
        """Initialize with OCI client factory."""
        self._factory = factory
        self._client = None

    @property
    def client(self):
        """Lazy-init Cloud Guard client (Security Zones use the same API)."""
        if self._client is None:
            self._client = self._factory.get_client("cloud_guard")
        return self._client

    def list_security_zones(self, compartment_id: str, lifecycle_state: str = "ACTIVE") -> list:
        """List security zones in a compartment.
        
        Args:
            compartment_id: The OCID of the compartment.
            lifecycle_state: Filter by state (ACTIVE, CREATING, DELETED).
            
        Returns:
            List of security zone summaries.
        """
        try:
            response = self.client.list_security_zones(
                compartment_id=compartment_id,
                lifecycle_state=lifecycle_state,
            )
            return [
                {
                    "id": sz.id,
                    "display_name": sz.display_name,
                    "description": sz.description or "",
                    "compartment_id": sz.security_zone_target_id,
                    "recipe_id": sz.security_zone_recipe_id,
                    "lifecycle_state": sz.lifecycle_state,
                    "time_created": str(sz.time_created) if sz.time_created else None,
                }
                for sz in response.data
            ]
        except Exception as e:
            logger.error("Failed to list security zones: %s", e)
            return []

    def get_security_zone(self, security_zone_id: str) -> dict:
        """Get security zone details by OCID.
        
        Args:
            security_zone_id: The OCID of the security zone.
            
        Returns:
            Security zone details dict, or empty dict on error.
        """
        try:
            response = self.client.get_security_zone(security_zone_id=security_zone_id)
            sz = response.data
            return {
                "id": sz.id,
                "display_name": sz.display_name,
                "description": sz.description or "",
                "compartment_id": sz.compartment_id,
                "target_id": getattr(sz, "security_zone_target_id", None),
                "recipe_id": getattr(sz, "security_zone_recipe_id", None),
                "lifecycle_state": sz.lifecycle_state,
                "time_created": str(sz.time_created) if sz.time_created else None,
                "time_updated": str(sz.time_updated) if hasattr(sz, "time_updated") and sz.time_updated else None,
            }
        except Exception as e:
            logger.error("Failed to get security zone %s: %s", security_zone_id, e)
            return {}

    def create_security_zone(
        self,
        compartment_id: str,
        display_name: str,
        recipe_id: str,
        description: str = "",
    ) -> dict:
        """Create a security zone for a compartment.
        
        Args:
            compartment_id: Target compartment OCID.
            display_name: Human-readable name.
            recipe_id: Security zone recipe OCID to apply.
            description: Optional description.
            
        Returns:
            Created security zone details, or empty dict on error.
        """
        try:
            details = {
                "compartmentId": compartment_id,
                "displayName": display_name,
                "securityZoneRecipeId": recipe_id,
                "description": description,
            }
            response = self.client.create_security_zone(
                create_security_zone_details=details
            )
            sz = response.data
            return {
                "id": sz.id,
                "display_name": sz.display_name,
                "lifecycle_state": sz.lifecycle_state,
                "compartment_id": sz.compartment_id,
            }
        except Exception as e:
            logger.error("Failed to create security zone: %s", e)
            return {}

    def delete_security_zone(self, security_zone_id: str) -> bool:
        """Delete a security zone.
        
        Args:
            security_zone_id: The OCID of the security zone to delete.
            
        Returns:
            True if deleted successfully, False otherwise.
        """
        try:
            self.client.delete_security_zone(security_zone_id=security_zone_id)
            return True
        except Exception as e:
            logger.error("Failed to delete security zone %s: %s", security_zone_id, e)
            return False

    def list_security_recipes(self, compartment_id: str) -> list:
        """List available security zone recipes (policy sets).
        
        Args:
            compartment_id: The OCID of the compartment.
            
        Returns:
            List of recipe summaries.
        """
        try:
            response = self.client.list_security_recipes(
                compartment_id=compartment_id,
            )
            return [
                {
                    "id": r.id,
                    "display_name": r.display_name,
                    "description": r.description or "",
                    "owner": getattr(r, "owner", "CUSTOMER"),
                    "security_policies": getattr(r, "security_policies", []),
                    "lifecycle_state": r.lifecycle_state,
                }
                for r in response.data
            ]
        except Exception as e:
            logger.error("Failed to list security recipes: %s", e)
            return []

    def check_security_zone_compliance(self, security_zone_id: str) -> dict:
        """Check compliance status of a security zone.
        
        Args:
            security_zone_id: The OCID of the security zone.
            
        Returns:
            Compliance summary dict.
        """
        try:
            # Get zone details first
            zone = self.get_security_zone(security_zone_id)
            if not zone:
                return {"error": "Security zone not found"}
            
            # Get violations via Cloud Guard problems scoped to zone's compartment
            target_id = zone.get("target_id") or zone.get("compartment_id")
            if target_id:
                response = self.client.list_problems(
                    compartment_id=target_id,
                )
                problems = response.data
                violations = [
                    {
                        "id": p.id,
                        "description": getattr(p, "description", ""),
                        "risk_level": getattr(p, "risk_level", "UNKNOWN"),
                        "lifecycle_state": p.lifecycle_state,
                    }
                    for p in problems
                ]
            else:
                violations = []

            return {
                "security_zone_id": security_zone_id,
                "security_zone_name": zone.get("display_name", ""),
                "lifecycle_state": zone.get("lifecycle_state", ""),
                "total_violations": len(violations),
                "violations": violations[:50],  # Cap at 50
                "compliant": len(violations) == 0,
            }
        except Exception as e:
            logger.error("Failed to check compliance for %s: %s", security_zone_id, e)
            return {"error": str(e), "compliant": False}
