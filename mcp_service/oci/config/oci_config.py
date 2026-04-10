"""OCI configuration loader utilities.

Satisfies: AC-05 (Settings integration), AC-06 (no hardcoded credentials)
ADR-008: Python 3.11+ syntax.
ADR-004: VaultProvider abstraction ready — config_path injected, never hardcoded.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal


AuthMethod = Literal["api_key", "instance_principal", "resource_principal"]


class OCIConfig:
    """Container for OCI runtime configuration values.

    Holds the resolved auth method, config path, profile, and region.
    All values originate from ServerSettings (env vars / .env file).

    Satisfies: AC-05, AC-06
    """

    def __init__(
        self,
        auth_method: AuthMethod = "api_key",
        config_path: str = "",
        profile: str = "DEFAULT",
        region: str = "us-ashburn-1",
    ) -> None:
        """Initialise OCI config container.

        Args:
            auth_method: One of api_key | instance_principal | resource_principal.
            config_path: Path to OCI config file (required for api_key auth).
            profile: OCI config profile name (used with api_key auth).
            region: OCI region identifier (fallback for non-api-key auth).
        """
        # AC-06: all values injected from settings, never hardcoded
        self.auth_method: AuthMethod = auth_method
        self.config_path: str = config_path
        self.profile: str = profile
        self.region: str = region

    def validate(self) -> None:  # AC-05: config validated before use
        """Validate configuration is coherent.

        Raises:
            ValueError: If api_key auth is selected but config_path is missing.
            FileNotFoundError: If config_path is set but file does not exist.
        """
        if self.auth_method == "api_key":  # AC-06: api_key needs a config file
            if not self.config_path:
                raise ValueError(
                    "oci_config_path must be set when oci_auth_method=api_key. "
                    "Set the MCP_OCI_CONFIG_PATH environment variable."
                )
            path = Path(self.config_path)
            if not path.exists():
                raise FileNotFoundError(
                    f"OCI config file not found: {self.config_path}. "
                    "Ensure the file exists or switch to instance_principal / "
                    "resource_principal auth."
                )

    @classmethod
    def from_settings(cls, settings: object) -> "OCIConfig":  # AC-05
        """Build OCIConfig from a ServerSettings instance.

        Args:
            settings: A ServerSettings instance with oci_* attributes.

        Returns:
            Populated OCIConfig ready for use by OCIClientFactory.
        """
        return cls(
            auth_method=settings.oci_auth_method,  # type: ignore[attr-defined]
            config_path=settings.oci_config_path,  # type: ignore[attr-defined]
            profile=settings.oci_profile,           # type: ignore[attr-defined]
            region=settings.oci_region,             # type: ignore[attr-defined]
        )
