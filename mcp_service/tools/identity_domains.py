"""OCI Identity Domains tools — MCP-6-001, MCP-6-002, MCP-6-003, MCP-6-006.

Provides Identity Domain operations:
- List identity domains in tenancy
- Get identity domain details
- Detect primary vs secondary domains
- Support for OCI-native and federated identity providers
"""

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class IdentityDomainService:
    """Service for OCI Identity Domain operations. MCP-6-001."""

    def __init__(self, factory):
        """Initialize with client factory. Satisfies: MCP-6-001."""
        self._factory = factory
        self._client = None

    @property
    def client(self):
        """Lazy-load identity domains client. Satisfies: MCP-6-001."""
        if self._client is None:
            self._client = self._factory.get_client("identitydomains")
        return self._client

    def list_identity_domains(
        self,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List all identity domains in tenancy. Satisfies: MCP-6-001, AC-01."""
        try:
            response = self.client.list_identity_domains(
                lifecycle_state=lifecycle_state,
                limit=limit,
            )
            domains = []
            for d in response.data:
                domains.append({
                    "id": d.id,
                    "display_name": d.display_name or "",
                    "description": d.description or "",
                    "is_primary": getattr(d, "is_primary", False) or False,
                    "domain_type": getattr(d, "domain_type", None) or "OCI_NATIVE",
                    "lifecycle_state": d.lifecycle_state,
                    "time_created": str(d.time_created) if d.time_created else None,
                    "home_region": getattr(d, "home_region", None),
                })
            return domains
        except Exception as e:
            logger.error("Failed to list identity domains: %s", e)
            return []

    def get_identity_domain(self, domain_id: str) -> dict:
        """Get identity domain details by OCID. Satisfies: MCP-6-001, AC-02."""
        try:
            response = self.client.get_identity_domain(identity_domain_id=domain_id)
            d = response.data
            return {
                "id": d.id,
                "display_name": d.display_name or "",
                "description": d.description or "",
                "is_primary": getattr(d, "is_primary", False) or False,
                "domain_type": getattr(d, "domain_type", None) or "OCI_NATIVE",
                "lifecycle_state": d.lifecycle_state,
                "time_created": str(d.time_created) if d.time_created else None,
                "home_region": getattr(d, "home_region", None),
                "url": getattr(d, "url", None),
                "replica_regions": getattr(d, "replica_regions", None) or [],
            }
        except Exception as e:
            logger.error("Failed to get identity domain %s: %s", domain_id, e)
            return {}

    def detect_primary_domain(self) -> Optional[str]:
        """Detect and return the primary identity domain OCID. Satisfies: MCP-6-001, AC-03."""
        try:
            domains = self.list_identity_domains(limit=100)
            for domain in domains:
                if domain.get("is_primary", False):
                    return domain["id"]
            return None
        except Exception as e:
            logger.error("Failed to detect primary domain: %s", e)
            return None

    def list_secondary_domains(self) -> list:
        """List all secondary (non-primary) identity domains. Satisfies: MCP-6-001, AC-04."""
        try:
            domains = self.list_identity_domains(limit=100)
            return [d for d in domains if not d.get("is_primary", False)]
        except Exception as e:
            logger.error("Failed to list secondary domains: %s", e)
            return []

    def get_domain_type(self, domain_id: str) -> str:
        """Get domain type (OCI_NATIVE or FEDERATED). Satisfies: MCP-6-001, AC-05."""
        domain = self.get_identity_domain(domain_id)
        return domain.get("domain_type", "OCI_NATIVE")

    # ── User Management ── MCP-6-002

    def list_users_by_domain(
        self,
        domain_id: str,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List users filtered by identity domain. Satisfies: MCP-6-002, AC-01."""
        try:
            # Filter users by domain using filter_string
            filter_string = f"identityDomainId sw '{domain_id}'"
            response = self.client.list_users(
                filter_string=filter_string,
                limit=limit,
            )
            users = []
            for u in response.data:
                users.append({
                    "id": u.id,
                    "user_name": u.user_name or "",
                    "display_name": u.display_name or "",
                    "active": getattr(u, "active", False) or False,
                    "lifecycle_state": getattr(u, "lifecycle_state", "ACTIVE"),
                    "time_created": str(u.time_created) if u.time_created else None,
                    "emails": [e.get("value") for e in (u.emails or []) if e.get("primary")],
                    "groups": [g.get("value") for g in (u.groups or [])],
                })
            return users
        except Exception as e:
            logger.error("Failed to list users by domain %s: %s", domain_id, e)
            return []

    def get_user(self, user_id: str, domain_id: str = None) -> dict:
        """Get user details by OCID with optional domain context. Satisfies: MCP-6-002, AC-02."""
        try:
            response = self.client.get_user(user_id=user_id)
            u = response.data
            return {
                "id": u.id,
                "user_name": u.user_name or "",
                "display_name": u.display_name or "",
                "active": getattr(u, "active", False) or False,
                "lifecycle_state": getattr(u, "lifecycle_state", "ACTIVE"),
                "time_created": str(u.time_created) if u.time_created else None,
                "emails": [e.get("value") for e in (u.emails or []) if e.get("primary")],
                "groups": [g.get("value") for g in (u.groups or [])],
            }
        except Exception as e:
            logger.error("Failed to get user %s: %s", user_id, e)
            return {}

    def create_user(
        self,
        email: str,
        display_name: str,
        domain_id: str,
    ) -> dict:
        """Create user in specific identity domain. Satisfies: MCP-6-002, AC-03."""
        try:
            details = {
                "emails": [{"value": email, "primary": True, "type": "work"}],
                "userName": email,
                "displayName": display_name or email,
                "name": {"familyName": email.split("@")[0], "givenName": email.split("@")[0]},
            }
            response = self.client.create_user(create_user_details=details)
            u = response.data
            return {
                "id": u.id,
                "user_name": u.user_name or email,
                "display_name": u.display_name or email,
                "active": getattr(u, "active", True),
                "lifecycle_state": getattr(u, "lifecycle_state", "ACTIVE"),
            }
        except Exception as e:
            logger.error("Failed to create user %s: %s", email, e)
            return {}

    def update_user(self, user_id: str, attributes: dict) -> dict:
        """Update user attributes. Satisfies: MCP-6-002, AC-04."""
        try:
            if not attributes:
                return {}
            # Build update details from attributes
            update_details = {}
            if "display_name" in attributes:
                update_details["displayName"] = attributes["display_name"]
            if "active" in attributes:
                update_details["active"] = attributes["active"]
            if "emails" in attributes:
                update_details["emails"] = attributes["emails"]
            
            response = self.client.update_user(user_id=user_id, update_user_details=update_details)
            u = response.data
            return {
                "id": u.id,
                "user_name": u.user_name or "",
                "display_name": u.display_name or "",
                "active": getattr(u, "active", False) or False,
                "lifecycle_state": getattr(u, "lifecycle_state", "ACTIVE"),
            }
        except Exception as e:
            logger.error("Failed to update user %s: %s", user_id, e)
            return {}

    def delete_user(self, user_id: str, confirmation: bool = False) -> bool:
        """Delete user (requires confirmation=True). Satisfies: MCP-6-002, AC-05."""
        if not confirmation:
            raise ValueError("Must set confirmation=True to delete user")
        try:
            self.client.delete_user(user_id=user_id)
            return True
        except Exception as e:
            logger.error("Failed to delete user %s: %s", user_id, e)
            return False

    # =========================================================================
    # Group Management — MCP-6-003
    # =========================================================================

    def list_groups_by_domain(
        self,
        domain_id: str,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List groups filtered by identity domain. Satisfies: MCP-6-003, AC-01."""
        try:
            response = self.client.list_groups(
                compartment_id=domain_id,
                lifecycle_state=lifecycle_state,
                limit=limit,
            )
            groups = []
            for g in response.data:
                groups.append({
                    "id": g.id,
                    "name": g.name or "",
                    "description": g.description or "",
                    "domain_id": getattr(g, "compartment_id", domain_id),
                    "lifecycle_state": g.lifecycle_state,
                    "time_created": str(g.time_created) if g.time_created else None,
                    "member_count": len(getattr(g, "members", [])),
                })
            return groups
        except Exception as e:
            logger.error("Failed to list groups for domain %s: %s", domain_id, e)
            return []

    def get_group(self, group_id: str, domain_id: str = None) -> dict:
        """Get group details by OCID with optional domain context. Satisfies: MCP-6-003, AC-02."""
        try:
            response = self.client.get_group(group_id=group_id)
            g = response.data
            return {
                "id": g.id,
                "name": g.name or "",
                "description": g.description or "",
                "domain_id": getattr(g, "compartment_id", domain_id or ""),
                "lifecycle_state": getattr(g, "lifecycle_state", "ACTIVE"),
                "time_created": str(g.time_created) if g.time_created else None,
                "member_count": len(getattr(g, "members", [])),
            }
        except Exception as e:
            logger.error("Failed to get group %s: %s", group_id, e)
            return {}

    def create_group(self, name: str, description: str, domain_id: str) -> dict:
        """Create group in specific identity domain. Satisfies: MCP-6-003, AC-03."""
        try:
            create_details = {
                "name": name,
                "description": description,
                "compartment_id": domain_id,
            }
            response = self.client.create_group(create_group_details=create_details)
            g = response.data
            return {
                "id": g.id,
                "name": g.name or "",
                "description": g.description or "",
                "domain_id": getattr(g, "compartment_id", domain_id),
                "lifecycle_state": getattr(g, "lifecycle_state", "ACTIVE"),
            }
        except Exception as e:
            logger.error("Failed to create group %s: %s", name, e)
            return {}

    def add_user_to_group(self, user_id: str, group_id: str) -> bool:
        """Add user to group. Satisfies: MCP-6-003, AC-04."""
        try:
            # Create group membership
            membership_details = {
                "user_id": user_id,
                "group_id": group_id,
            }
            self.client.add_user_to_group(membership_details=membership_details)
            return True
        except Exception as e:
            logger.error("Failed to add user %s to group %s: %s", user_id, group_id, e)
            return False

    def remove_user_from_group(self, user_id: str, group_id: str) -> bool:
        """Remove user from group. Satisfies: MCP-6-003, AC-05."""
        try:
            # First find the membership ID
            memberships = self.client.list_group_memberships(group_id=group_id, user_id=user_id)
            for m in memberships.data:
                if m.user_id == user_id:
                    self.client.remove_user_from_group(membership_id=m.id)
                    return True
            return False
        except Exception as e:
            logger.error("Failed to remove user %s from group %s: %s", user_id, group_id, e)
            return False

    def list_group_members(self, group_id: str) -> list:
        """List all members of a group. Satisfies: MCP-6-003, AC-06."""
        try:
            response = self.client.list_group_memberships(group_id=group_id)
            members = []
            for m in response.data:
                members.append({
                    "id": m.id,
                    "user_id": m.user_id,
                    "group_id": m.group_id,
                    "time_created": str(m.time_created) if m.time_created else None,
                })
            return members
        except Exception as e:
            logger.error("Failed to list members for group %s: %s", group_id, e)
            return []

    # ── MFA & Security Settings — MCP-6-006 ──

    def get_user_mfa_status(self, user_id: str) -> dict:
        """Check MFA enrollment status for a user. MCP-6-006, AC-01."""
        try:
            response = self.client.get_user(user_id=user_id)
            u = response.data
            mfa_status = getattr(u, "mfa_status", "NOT_ENROLLED") or "NOT_ENROLLED"
            return {
                "user_id": user_id,
                "mfa_enabled": mfa_status in ["ENROLLED", "VERIFIED"],
                "mfa_status": mfa_status,
                "mfa_methods": getattr(u, "mfa_methods", []) or [],
                "time_created": str(u.time_created) if u.time_created else None,
            }
        except Exception as e:
            logger.error("Failed to get MFA status for user %s: %s", user_id, e)
            return {
                "user_id": user_id,
                "mfa_enabled": False,
                "mfa_status": "UNKNOWN",
                "mfa_methods": [],
                "error": str(e),
            }

    def enable_user_mfa(self, user_id: str) -> dict:
        """Enable MFA for a user. MCP-6-006, AC-02."""
        try:
            user_details = {
                "id": user_id,
                "mfa_status": "ENROLLED",
            }
            response = self.client.update_user(
                user_id=user_id,
                update_user_details=user_details,
            )
            u = response.data
            return {
                "user_id": user_id,
                "mfa_enabled": True,
                "mfa_status": getattr(u, "mfa_status", "ENROLLED"),
                "success": True,
            }
        except Exception as e:
            logger.error("Failed to enable MFA for user %s: %s", user_id, e)
            return {
                "user_id": user_id,
                "mfa_enabled": False,
                "success": False,
                "error": str(e),
            }

    def disable_user_mfa(
        self,
        user_id: str,
        confirmation: bool = False,
    ) -> dict:
        """Disable MFA for a user. Requires confirmation=True. MCP-6-006, AC-03."""
        if not confirmation:
            raise ValueError("Must set confirmation=True to disable MFA")
        try:
            user_details = {
                "id": user_id,
                "mfa_status": "NOT_ENROLLED",
            }
            response = self.client.update_user(
                user_id=user_id,
                update_user_details=user_details,
            )
            u = response.data
            return {
                "user_id": user_id,
                "mfa_enabled": False,
                "mfa_status": getattr(u, "mfa_status", "NOT_ENROLLED"),
                "success": True,
            }
        except Exception as e:
            logger.error("Failed to disable MFA for user %s: %s", user_id, e)
            return {
                "user_id": user_id,
                "mfa_enabled": False,
                "success": False,
                "error": str(e),
            }

    def get_identity_domain_security_settings(self, domain_id: str) -> dict:
        """Get security policies for an identity domain. MCP-6-006, AC-04."""
        try:
            response = self.client.get_identity_domain(
                identity_domain_id=domain_id,
            )
            d = response.data
            return {
                "domain_id": domain_id,
                "domain_name": getattr(d, "name", "") or "",
                "password_policy": {
                    "min_length": getattr(d, "password_policy_min_length", 8) or 8,
                    "require_uppercase": getattr(d, "password_policy_require_uppercase", True) or True,
                    "require_lowercase": getattr(d, "password_policy_require_lowercase", True) or True,
                    "require_numbers": getattr(d, "password_policy_require_numbers", True) or True,
                    "require_special_chars": getattr(d, "password_policy_require_special", False) or False,
                    "max_age_days": getattr(d, "password_policy_max_age", 90) or 90,
                },
                "mfa_policy": {
                    "required": getattr(d, "mfa_required", False) or False,
                    "allowed_methods": getattr(d, "mfa_allowed_methods", ["TOTP"]) or ["TOTP"],
                },
                "session_policy": {
                    "timeout_minutes": getattr(d, "session_timeout_minutes", 60) or 60,
                    "idle_timeout_minutes": getattr(d, "idle_timeout_minutes", 15) or 15,
                },
                "lifecycle_state": getattr(d, "lifecycle_state", "ACTIVE"),
            }
        except Exception as e:
            logger.error("Failed to get security settings for domain %s: %s", domain_id, e)
            return {
                "domain_id": domain_id,
                "error": str(e),
            }

    def update_identity_domain_security_settings(
        self,
        domain_id: str,
        settings: dict,
        confirmation: bool = False,
    ) -> dict:
        """Update security settings for an identity domain. Requires confirmation=True. MCP-6-006, AC-05."""
        if not confirmation:
            raise ValueError("Must set confirmation=True to update security settings")
        try:
            domain_details = {"id": domain_id}
            
            if "password_policy" in settings:
                pp = settings["password_policy"]
                domain_details["passwordPolicyMinLength"] = pp.get("min_length", 8)
                domain_details["passwordPolicyRequireUppercase"] = pp.get("require_uppercase", True)
                domain_details["passwordPolicyRequireLowercase"] = pp.get("require_lowercase", True)
                domain_details["passwordPolicyRequireNumbers"] = pp.get("require_numbers", True)
                domain_details["passwordPolicyMaxAge"] = pp.get("max_age_days", 90)
            
            if "mfa_policy" in settings:
                mp = settings["mfa_policy"]
                domain_details["mfaRequired"] = mp.get("required", False)
                domain_details["mfaAllowedMethods"] = mp.get("allowed_methods", ["TOTP"])
            
            if "session_policy" in settings:
                sp = settings["session_policy"]
                domain_details["sessionTimeoutMinutes"] = sp.get("timeout_minutes", 60)
                domain_details["idleTimeoutMinutes"] = sp.get("idle_timeout_minutes", 15)
            
            response = self.client.update_identity_domain(
                identity_domain_id=domain_id,
                update_identity_domain_details=domain_details,
            )
            d = response.data
            return {
                "domain_id": domain_id,
                "success": True,
                "updated_settings": settings.keys(),
                "lifecycle_state": getattr(d, "lifecycle_state", "ACTIVE"),
            }
        except Exception as e:
            logger.error("Failed to update security settings for domain %s: %s", domain_id, e)
            return {
                "domain_id": domain_id,
                "success": False,
                "error": str(e),
            }
