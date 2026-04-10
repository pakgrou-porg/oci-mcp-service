"""MCP Service configuration via pydantic-settings.

Satisfies: AC-5 (Configuration Management), AC-03 (OPA + Vault settings)
ADR-008: Python 3.11+ syntax.
ADR-006: OPA sidecar configuration.
ADR-004: Vault configuration.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Compute base directory for default paths
_BASE_DIR = Path(__file__).parent.parent.parent
class ServerSettings(BaseSettings):  # AC-5: pydantic settings class
    """Runtime configuration loaded from environment variables.

    All settings can be overridden via environment variables or a .env file.
    No hardcoded secrets — credentials injected at runtime only.
    """

    model_config = SettingsConfigDict(
        env_prefix="MCP_",  # AC-5: MCP_HOST, MCP_PORT, MCP_LOG_LEVEL
        env_file=".env",    # AC-5: .env support for development
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server binding
    host: str = "localhost"   # AC-5: default localhost
    port: int = 8080           # AC-5: default 8080
    log_level: str = "INFO"   # AC-5: default INFO

    # Service identity (ADR-002)
    service_name: str = "oci-admin-mcp"
    service_version: str = "0.1.0-sprint1"

    # mTLS certificate paths (ADR-003) — empty means mTLS disabled (dev)
    tls_cert_file: str = ""
    tls_key_file: str = ""
    tls_ca_file: str = ""  # CA cert for client verification
    mtls_verify_client: bool = True  # AC-01: require client cert when mTLS enabled

    # MCP transport path (ADR-003: HTTP+SSE)
    mcp_path: str = "/mcp"

    # CORS allowed origins (Security DoD: localhost only for dev)
    cors_origins: str = "http://localhost:3000,http://localhost:8080"

    oci_config_path: str = ""  # AC-06: path to OCI config file (defaults to oci_config in project root)
    oci_profile: str = "DEFAULT"  # OCI config profile name
    oci_region: str = "us-ashburn-1"  # fallback region for non-api-key auth
    oci_auth_method: Literal[  # AC-01: supported auth methods
        "api_key", "instance_principal", "resource_principal"
    ] = "api_key"

    # OPA sidecar — AC-03, ADR-006
    opa_url: str = "http://localhost:8181"
    opa_timeout: float = 5.0

    # Vault — AC-08, ADR-004
    vault_type: Literal["oci", "hashicorp"] = "oci"  # AC-08: Production vs Dev
    vault_oci_vault_id: str = ""  # AC-08: OCID of vault
    vault_oci_compartment_id: str = ""  # AC-08: for secret creation
    vault_oci_key_id: str = ""  # AC-08: for secret encryption
    vault_url: str = "http://localhost:8200"  # HashiCorp fallback
    vault_token: str = "dev-token"
    vault_kv_path: str = "oci-mcp"

    # Token Refresh (ADR-005)
    token_refresh_interval: int = 1800  # 30 minutes
    token_lifetime: int = 3600  # 1 hour (OCI STS default)
    token_refresh_window: int = 300  # 5 minutes before expiry


    @field_validator("log_level")  # AC-5: pydantic validation on startup
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Ensure log level is a valid Python logging level."""
        valid = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in valid:
            raise ValueError(f"log_level must be one of {valid}, got: {v!r}")
        return upper

    @field_validator("port")  # AC-5: validate port range
    @classmethod
    def validate_port(cls, v: int) -> int:
        """Ensure port is in valid range."""
        if not (1 <= v <= 65535):
            raise ValueError(f"port must be 1-65535, got: {v}")
        return v

    @property
    def mtls_enabled(self) -> bool:  # AC: mTLS enabled only when all 3 cert paths set
        """Return True when all mTLS certificate paths are configured."""
        return bool(self.tls_cert_file and self.tls_key_file and self.tls_ca_file)

    @property
    def cors_origins_list(self) -> list[str]:  # AC-3: CORS headers
        """Return parsed list of CORS allowed origins."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
