"""OCI IAM tools — MCP-3-003, MCP-6-005.


Provides Identity and Access Management operations:
- List/create/update/delete policies
- List/create groups
- Add/remove users from groups
- List users
- Evaluate policy statements
"""

import logging
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)


class IAMService:
    """Service for OCI IAM operations."""

    def __init__(self, factory):
        self._factory = factory
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = self._factory.get_client("identity")
        return self._client

    # ── Policies ──

    def list_policies(self, compartment_id: str) -> list:
        """List IAM policies in a compartment."""
        try:
            response = self.client.list_policies(compartment_id=compartment_id)
            return [
                {
                    "id": p.id,
                    "name": p.name,
                    "description": p.description or "",
                    "statements": p.statements,
                    "lifecycle_state": p.lifecycle_state,
                    "time_created": str(p.time_created) if p.time_created else None,
                    "compartment_id": p.compartment_id,
                }
                for p in response.data
            ]
        except Exception as e:
            logger.error("Failed to list policies: %s", e)
            return []

    def get_policy(self, policy_id: str) -> dict:
        """Get policy details by OCID."""
        try:
            response = self.client.get_policy(policy_id=policy_id)
            p = response.data
            return {
                "id": p.id,
                "name": p.name,
                "description": p.description or "",
                "statements": p.statements,
                "lifecycle_state": p.lifecycle_state,
                "time_created": str(p.time_created) if p.time_created else None,
                "compartment_id": p.compartment_id,
            }
        except Exception as e:
            logger.error("Failed to get policy %s: %s", policy_id, e)
            return {}

    def create_policy(
        self, compartment_id: str, name: str, statements: list, description: str = ""
    ) -> dict:
        """Create an IAM policy."""
        try:
            details = {
                "compartmentId": compartment_id,
                "name": name,
                "description": description,
                "statements": statements,
            }
            response = self.client.create_policy(create_policy_details=details)
            p = response.data
            return {
                "id": p.id,
                "name": p.name,
                "statements": p.statements,
                "lifecycle_state": p.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to create policy: %s", e)
            return {}

    def update_policy(
        self, policy_id: str, statements: list = None, description: str = None
    ) -> dict:
        """Update policy statements or description."""
        try:
            details = {}
            if statements is not None:
                details["statements"] = statements
            if description is not None:
                details["description"] = description
            response = self.client.update_policy(
                policy_id=policy_id, update_policy_details=details
            )
            p = response.data
            return {
                "id": p.id,
                "name": p.name,
                "statements": p.statements,
                "lifecycle_state": p.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to update policy %s: %s", policy_id, e)
            return {}

    def delete_policy(self, policy_id: str) -> bool:
        """Delete an IAM policy."""
        try:
            self.client.delete_policy(policy_id=policy_id)
            return True
        except Exception as e:
            logger.error("Failed to delete policy %s: %s", policy_id, e)
            return False

    # ── Groups ──

    def list_groups(self, compartment_id: str) -> list:
        """List IAM groups in a compartment."""
        try:
            response = self.client.list_groups(compartment_id=compartment_id)
            return [
                {
                    "id": g.id,
                    "name": g.name,
                    "description": g.description or "",
                    "lifecycle_state": g.lifecycle_state,
                    "time_created": str(g.time_created) if g.time_created else None,
                }
                for g in response.data
            ]
        except Exception as e:
            logger.error("Failed to list groups: %s", e)
            return []

    def create_group(
        self, compartment_id: str, name: str, description: str = ""
    ) -> dict:
        """Create an IAM group."""
        try:
            details = {
                "compartmentId": compartment_id,
                "name": name,
                "description": description,
            }
            response = self.client.create_group(create_group_details=details)
            g = response.data
            return {
                "id": g.id,
                "name": g.name,
                "lifecycle_state": g.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to create group: %s", e)
            return {}

    # ── Users ──

    def list_users(self, compartment_id: str) -> list:
        """List IAM users in a compartment."""
        try:
            response = self.client.list_users(compartment_id=compartment_id)
            return [
                {
                    "id": u.id,
                    "name": u.name,
                    "email": getattr(u, "email", ""),
                    "description": u.description or "",
                    "lifecycle_state": u.lifecycle_state,
                    "time_created": str(u.time_created) if u.time_created else None,
                }
                for u in response.data
            ]
        except Exception as e:
            logger.error("Failed to list users: %s", e)
            return []

    def add_user_to_group(self, user_id: str, group_id: str) -> dict:
        """Add a user to a group."""
        try:
            details = {"userId": user_id, "groupId": group_id}
            response = self.client.add_user_to_group(
                add_user_to_group_details=details
            )
            m = response.data
            return {
                "id": m.id,
                "user_id": m.user_id,
                "group_id": m.group_id,
                "lifecycle_state": m.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to add user to group: %s", e)
            return {}

    def remove_user_from_group(self, membership_id: str) -> bool:
        """Remove a user from a group by membership OCID."""
        try:
            self.client.remove_user_from_group(
                user_group_membership_id=membership_id
            )
            return True
        except Exception as e:
            logger.error("Failed to remove user from group: %s", e)
            return False

    # ── Policy Evaluation ──

    def evaluate_policy(
        self, compartment_id: str, action: str, resource_type: str
    ) -> dict:
        """Evaluate whether policies in a compartment permit a given action.
        
        Performs client-side statement analysis (not OCI API evaluation).
        """
        try:
            policies = self.list_policies(compartment_id)
            matching = []
            action_lower = action.lower()
            resource_lower = resource_type.lower()

            for policy in policies:
                for stmt in policy.get("statements", []):
                    stmt_lower = stmt.lower()
                    if action_lower in stmt_lower or resource_lower in stmt_lower:
                        matching.append({
                            "policy_name": policy["name"],
                            "policy_id": policy["id"],
                            "statement": stmt,
                        })

            return {
                "action": action,
                "resource_type": resource_type,
                "compartment_id": compartment_id,
                "matching_statements": matching,
                "total_matches": len(matching),
                "permitted": len(matching) > 0,
            }
        except Exception as e:
            logger.error("Failed to evaluate policy: %s", e)
            return {"error": str(e), "permitted": False}

    # ── Domain-Aware Policy Operations — MCP-6-005 ──

    def list_policies_by_domain(
        self,
        domain_id: str,
        compartment_id: str = None,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List policies scoped to identity domain. MCP-6-005, AC-01."""
        try:
            if compartment_id:
                response = self.client.list_policies(
                    compartment_id=compartment_id,
                    limit=limit,
                )
            else:
                response = self.client.list_policies(
                    compartment_id=domain_id,
                    limit=limit,
                )
            policies = []
            for p in response.data:
                if getattr(p, "lifecycle_state", "ACTIVE") == lifecycle_state:
                    policies.append({
                        "id": p.id,
                        "name": p.name or "",
                        "description": p.description or "",
                        "statements": p.statements or [],
                        "lifecycle_state": p.lifecycle_state,
                        "time_created": str(p.time_created) if p.time_created else None,
                        "compartment_id": p.compartment_id,
                        "domain_id": domain_id,
                    })
            return policies
        except Exception as e:
            logger.error("Failed to list policies by domain %s: %s", domain_id, e)
            return []

    def validate_policy_syntax(
        self,
        policy_text: str,
        domain_id: str = None,
    ) -> dict:
        """Validate policy statement syntax before creation. MCP-6-005, AC-02."""
        try:
            errors = []
            warnings = []
            
            if not policy_text or not policy_text.strip():
                errors.append("Policy text cannot be empty")
                return {
                    "valid": False,
                    "errors": errors,
                    "warnings": warnings,
                    "domain_id": domain_id,
                }
            
            statements = policy_text.split("\n") if "\n" in policy_text else [policy_text]
            statement_count = 0
            
            for stmt in statements:
                stmt = stmt.strip()
                if not stmt or stmt.startswith("#"):
                    continue
                
                statement_count += 1
                stmt_lower = stmt.lower()
                
                if not stmt_lower.startswith("allow") and not stmt_lower.startswith("deny"):
                    errors.append(f"Statement must start with ALLOW or DENY: {stmt[:50]}")
                
                if "group" not in stmt_lower:
                    warnings.append(f"Statement should specify a GROUP: {stmt[:50]}")
                
                if "manage" not in stmt_lower and "read" not in stmt_lower and "inspect" not in stmt_lower:
                    if "use" not in stmt_lower and "create" not in stmt_lower:
                        warnings.append(f"Statement should specify an action: {stmt[:50]}")
                
                if "in group" not in stmt_lower and "to manage" not in stmt_lower:
                    warnings.append(f"Statement may be malformed: {stmt[:50]}")
            
            if statement_count == 0:
                errors.append("No valid policy statements found")
            
            return {
                "valid": len(errors) == 0,
                "errors": errors,
                "warnings": warnings,
                "statement_count": statement_count,
                "domain_id": domain_id,
            }
        except Exception as e:
            logger.error("Failed to validate policy syntax: %s", e)
            return {
                "valid": False,
                "errors": [str(e)],
                "warnings": [],
                "domain_id": domain_id,
            }

    def policy_simulate(
        self,
        policy_text: str,
        user_id: str,
        resource: str,
        action: str = None,
        domain_id: str = None,
    ) -> dict:
        """Simulate policy effect without applying. MCP-6-005, AC-03."""
        try:
            validation = self.validate_policy_syntax(policy_text, domain_id)
            
            if not validation["valid"]:
                return {
                    "simulation_result": "INVALID",
                    "reason": "Policy syntax validation failed",
                    "validation_errors": validation["errors"],
                    "user_id": user_id,
                    "resource": resource,
                    "action": action,
                    "domain_id": domain_id,
                }
            
            effect = "DENY"
            matching_statement = None
            
            statements = policy_text.split("\n") if "\n" in policy_text else [policy_text]
            
            for stmt in statements:
                stmt = stmt.strip()
                if not stmt or stmt.startswith("#"):
                    continue
                
                stmt_lower = stmt.lower()
                resource_lower = resource.lower()
                
                if resource_lower in stmt_lower or "*" in stmt or "all" in stmt_lower:
                    if stmt_lower.startswith("allow"):
                        effect = "ALLOW"
                        matching_statement = stmt
                        break
                    elif stmt_lower.startswith("deny"):
                        effect = "DENY"
                        matching_statement = stmt
            
            return {
                "simulation_result": effect,
                "matching_statement": matching_statement,
                "user_id": user_id,
                "resource": resource,
                "action": action,
                "domain_id": domain_id,
                "validation_warnings": validation["warnings"],
            }
        except Exception as e:
            logger.error("Failed to simulate policy: %s", e)
            return {
                "simulation_result": "ERROR",
                "error": str(e),
                "user_id": user_id,
                "resource": resource,
                "action": action,
                "domain_id": domain_id,
            }
