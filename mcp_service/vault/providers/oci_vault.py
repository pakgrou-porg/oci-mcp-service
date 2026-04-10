"""OCI Vault Provider implementation.

Satisfies: AC-02, AC-07
ADR-004: OCI Vault primary for production.
"""

import base64
import json
import logging
from typing import Optional

import oci

from ..provider import VaultProvider

logger = logging.getLogger(__name__)


class OCIVaultProvider(VaultProvider):
    """VaultProvider implementation using OCI Vault and Secrets services.

    Satisfies: AC-02, AC-07
    """

    def __init__(
        self,
        vault_id: str,
        compartment_id: str,
        key_id: str,
        config_profile: str = "DEFAULT",
        config_file: Optional[str] = None,
    ) -> None:
        """Initialize OCI Vault provider.

        Args:
            vault_id: OCID of the Vault.
            compartment_id: Compartment ID for secret creation.
            key_id: OCID of the Master Encryption Key.
            config_profile: OCI config profile name.
            config_file: Path to OCI config file.

        Satisfies: AC-02
        """
        self.vault_id = vault_id
        self.compartment_id = compartment_id
        self.key_id = key_id

        oci_config = oci.config.from_file(config_file or "~/.oci/config", config_profile)
        self._secrets_client = oci.secrets.SecretsClient(oci_config)
        self._vaults_client = oci.vault.VaultsClient(oci_config)

    def get_oci_secret(self, secret_id: str) -> dict:
        """Retrieve and decode a secret from OCI Vault.

        Satisfies: AC-02, AC-07
        """
        try:
            response = self._secrets_client.get_secret_bundle(secret_id)
            # AC-07: OCI secrets are Base64 encoded
            raw = response.data.secret_bundle_content.content
            decoded = base64.b64decode(raw).decode("utf-8")

            # Try to return as JSON dict if applicable
            try:
                return json.loads(decoded)
            except (json.JSONDecodeError, TypeError):
                return {"value": decoded}
        except Exception as e:
            logger.error(f"Failed to get OCI secret {secret_id}: {e}")
            return {}

    def create_oci_secret(self, secret_name: str, secret_content: dict) -> bool:
        """Create a new secret in OCI Vault.

        Satisfies: AC-02, AC-07
        """
        try:
            content_str = json.dumps(secret_content)
            # AC-07: Base64 encode before sending to OCI Vault
            encoded = base64.b64encode(content_str.encode("utf-8")).decode("utf-8")

            details = oci.vault.models.CreateSecretDetails(
                compartment_id=self.compartment_id,
                vault_id=self.vault_id,
                key_id=self.key_id,
                secret_content=oci.vault.models.Base64SecretContentDetails(content=encoded),
                secret_name=secret_name,
            )
            self._vaults_client.create_secret(create_secret_details=details)
            return True
        except Exception as e:
            logger.error(f"Failed to create OCI secret {secret_name}: {e}")
            return False

    def rotate_oci_secret(self, secret_id: str, new_content: dict) -> bool:
        """Rotate a secret in OCI Vault with new content.

        Satisfies: AC-02
        """
        try:
            content_str = json.dumps(new_content)
            encoded = base64.b64encode(content_str.encode("utf-8")).decode("utf-8")

            details = oci.vault.models.UpdateSecretDetails(
                secret_content=oci.vault.models.Base64SecretContentDetails(content=encoded)
            )
            self._vaults_client.update_secret(secret_id, update_secret_details=details)
            return True
        except Exception as e:
            logger.error(f"Failed to rotate OCI secret {secret_id}: {e}")
            return False

    # VaultProvider interface implementation

    def get_secret(self, path: str) -> dict:
        """AC-01: Retrieve secret via path (secret_id)."""
        return self.get_oci_secret(path)

    def put_secret(self, path: str, secret: dict) -> bool:
        """AC-01: Store secret."""
        return self.create_oci_secret(path, secret)

    def rotate_secret(self, path: str) -> bool:
        """AC-01: Rotate secret. Note: requires explicit value for OCI, returning False for generic interface."""
        logger.warning("Generic rotate_secret called on OCIVaultProvider. Requires new content.")
        return False
