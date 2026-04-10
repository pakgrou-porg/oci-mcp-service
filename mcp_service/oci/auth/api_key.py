"""OCI API Key authentication provider.

Satisfies: AC-01 (api_key auth method), AC-06 (no hardcoded credentials)
ADR-008: Python 3.11+ syntax.
"""

from __future__ import annotations

import oci.config
import oci.signer


class APIKeyAuth:
    """Authenticate to OCI using a local API key configuration file.

    Satisfies: AC-01, AC-06
    """

    def __init__(self, config_path: str, profile: str = "DEFAULT") -> None:
        """Initialise API key auth from OCI config file.

        Args:
            config_path: Absolute path to the OCI config file.
            profile: Profile name within the config file.

        Raises:
            oci.exceptions.ConfigFileNotFound: If config_path does not exist.
            oci.exceptions.InvalidConfig: If required config keys are missing.
        """
        # AC-06: credentials loaded from file, never hardcoded
        self._config: dict = oci.config.from_file(
            file_location=config_path,
            profile_name=profile,
        )
        # AC-01: build Signer from config values
        self._signer = oci.signer.Signer(
            tenancy=self._config["tenancy"],
            user=self._config["user"],
            fingerprint=self._config["fingerprint"],
            private_key_file_location=self._config["key_file"],
            pass_phrase=self._config.get("pass_phrase"),
        )

    def get_config(self) -> dict:  # AC-01: uniform interface
        """Return the parsed OCI config dict."""
        return self._config

    def get_signer(self) -> oci.signer.Signer:  # AC-01: uniform interface
        """Return the OCI request signer."""
        return self._signer
