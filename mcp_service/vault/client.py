"""Vault client for credential storage.

Satisfies: AC-04, AC-05, AC-06, AC-09
ADR-004: VaultProvider (OCI Vault prod / HashiCorp dev).
"""

import configparser
from pathlib import Path
from typing import Optional

from .provider import VaultProvider
from .providers.hashicorp_vault import HashiCorpVaultProvider
from .providers.oci_vault import OCIVaultProvider
from ..config.settings import ServerSettings


class VaultClient:
    """Factory-based Vault client. Satisfies: AC-04, AC-05, AC-06."""

    def __init__(self, settings: Optional[ServerSettings] = None) -> None:
        self.settings = settings or ServerSettings()
        self._provider: Optional[VaultProvider] = None

    def initialize(self) -> None:
        """Initialize the Vault provider based on settings.vault_type. AC-04"""
        vault_type = self.settings.vault_type

        if vault_type == "oci":
            self._provider = OCIVaultProvider(
                vault_id=self.settings.vault_oci_vault_id,
                compartment_id=self.settings.vault_oci_compartment_id,
                key_id=self.settings.vault_oci_key_id,
                config_profile=self.settings.oci_profile,
                config_file=self.settings.oci_config_path if self.settings.oci_config_path else None,
            )
        elif vault_type == "hashicorp":
            self._provider = HashiCorpVaultProvider(
                url=self.settings.vault_url,
                token=self.settings.vault_token,
                mount_point=self.settings.vault_kv_path,
            )
        else:
            raise ValueError(f"Unknown vault_type: {vault_type}")

    def disconnect(self) -> None:
        """Close Vault client resources. AC-09"""
        self._provider = None

    def is_healthy(self) -> bool:
        """Check Vault health. AC-02"""
        try:
            if self._provider is None:
                return False
            # Just try a basic read to verify connectivity
            self._provider.get_secret("health_check")
            return True
        except Exception:
            return False

    def get_secret(self, path: str) -> dict:
        """Get secret from Vault. AC-01"""
        if not self._provider:
            raise RuntimeError("Vault client not initialized")
        return self._provider.get_secret(path)

    def put_secret(self, path: str, secret: dict) -> bool:
        """Put secret to Vault. AC-01"""
        if not self._provider:
            raise RuntimeError("Vault client not initialized")
        return self._provider.put_secret(path, secret)

    def rotate_secret(self, path: str) -> bool:
        """Rotate secret in Vault. AC-01"""
        if not self._provider:
            raise RuntimeError("Vault client not initialized")
        return self._provider.rotate_secret(path)

    def get_oci_credentials(self, profile: Optional[str] = None) -> dict:
        """Retrieve OCI credentials from Vault. AC-05

        Returns {user, tenancy, fingerprint, key_file, region, key_content}.
        """
        p = profile or self.settings.oci_profile
        # AC-05: Retrieve stored credentials
        secret_path = f"oci/credentials/{p}"
        raw = self.get_secret(secret_path)

        expected_keys = {"user", "tenancy", "fingerprint", "key_file", "region", "key_content"}
        return {k: raw.get(k, "") for k in expected_keys}

    def store_oci_credentials(self, config_path: str) -> bool:
        """Store OCI credentials from file into Vault. AC-06

        Reads oci_config, stores each profile's keys as separate secrets.
        """
        path = Path(config_path).expanduser()
        if not path.exists():
            return False

        config = configparser.ConfigParser()
        config.read(path)

        # Handle DEFAULT profile (ConfigParser stores it in defaults(), not sections())
        profiles = list(config.sections())
        if config.defaults() and "DEFAULT" not in profiles:
            profiles.append("DEFAULT")

        for profile_name in profiles:
            secret_data = dict(config[profile_name])

            # Enhance with key_content if key_file exists, satisfying AC-05 requirement for content
            if "key_file" in secret_data:
                kf_path = Path(secret_data["key_file"]).expanduser()
                if kf_path.exists():
                    secret_data["key_content"] = kf_path.read_text()

            # AC-06: Store each profile as separate secret
            store_path = f"oci/credentials/{profile_name}"
            if not self.put_secret(store_path, secret_data):
                return False
        return True
