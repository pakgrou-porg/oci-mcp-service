"""OCI Identity Providers tools — MCP-6-004.

Provides Identity Provider operations:
- List all identity providers (SAML 2.0, OIDC)
- Get identity provider details
- List identity provider group mappings
- Create identity provider group mappings
"""

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class IdentityProviderService:
    """Service for OCI Identity Provider operations. MCP-6-004."""

    def __init__(self, factory):
        """Initialize with client factory. Satisfies: MCP-6-004."""
        self._factory = factory
        self._client = None

    @property
    def client(self):
        """Lazy-load identity providers client. Satisfies: MCP-6-004."""
        if self._client is None:
            self._client = self._factory.get_client("identitydomains")
        return self._client

    def list_identity_providers(
        self,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List all identity providers (SAML 2.0, OIDC). Satisfies: MCP-6-004, AC-01."""
        try:
            response = self.client.list_identity_providers(
                lifecycle_state=lifecycle_state,
                limit=limit,
            )
            providers = []
            for p in response.data:
                providers.append({
                    "id": p.id,
                    "name": p.name or "",
                    "description": p.description or "",
                    "protocol": getattr(p, "protocol", "SAML2") or "SAML2",
                    "issuer_url": getattr(p, "issuer_url", None),
                    "redirect_url": getattr(p, "redirect_url", None),
                    "lifecycle_state": getattr(p, "lifecycle_state", "ACTIVE"),
                    "time_created": str(p.time_created) if p.time_created else None,
                })
            return providers
        except Exception as e:
            logger.error("Failed to list identity providers: %s", e)
            return []

    def get_identity_provider(self, idp_id: str) -> dict:
        """Get identity provider details by OCID. Satisfies: MCP-6-004, AC-02."""
        try:
            response = self.client.get_identity_provider(idp_id=idp_id)
            p = response.data
            return {
                "id": p.id,
                "name": p.name or "",
                "description": p.description or "",
                "protocol": getattr(p, "protocol", "SAML2") or "SAML2",
                "issuer_url": getattr(p, "issuer_url", None),
                "redirect_url": getattr(p, "redirect_url", None),
                "metadata_url": getattr(p, "metadata_url", None),
                "lifecycle_state": getattr(p, "lifecycle_state", "ACTIVE") or "ACTIVE",
                "time_created": str(p.time_created) if p.time_created else None,
            }
        except Exception as e:
            logger.error("Failed to get identity provider %s: %s", idp_id, e)
            return {}

    def list_idp_mappings(self, idp_id: str) -> list:
        """List identity provider group mappings. Satisfies: MCP-6-004, AC-03."""
        try:
            response = self.client.list_idp_group_mappings(
                identity_provider_id=idp_id,
            )
            mappings = []
            for m in response.data:
                mappings.append({
                    "id": m.id,
                    "identity_provider_id": m.identity_provider_id,
                    "idp_group_name": m.idp_group_name or "",
                    "oci_group_id": m.oci_group_id,
                    "description": m.description or "",
                    "lifecycle_state": getattr(m, "lifecycle_state", "ACTIVE"),
                })
            return mappings
        except Exception as e:
            logger.error("Failed to list IdP mappings for %s: %s", idp_id, e)
            return []

    def create_idp_mapping(
        self,
        idp_id: str,
        idp_group_name: str,
        oci_group_id: str,
        description: str = "",
    ) -> dict:
        """Create identity provider group mapping. Satisfies: MCP-6-004, AC-04."""
        try:
            mapping_details = {
                "identity_provider_id": idp_id,
                "idp_group_name": idp_group_name,
                "oci_group_id": oci_group_id,
                "description": description or "",
            }
            response = self.client.create_idp_group_mapping(
                create_idp_group_mapping_details=mapping_details,
            )
            m = response.data
            return {
                "id": m.id,
                "identity_provider_id": m.identity_provider_id,
                "idp_group_name": m.idp_group_name or "",
                "oci_group_id": m.oci_group_id,
                "description": m.description or "",
                "lifecycle_state": getattr(m, "lifecycle_state", "ACTIVE"),
            }
        except Exception as e:
            logger.error("Failed to create IdP mapping for %s: %s", idp_id, e)
            return {}
