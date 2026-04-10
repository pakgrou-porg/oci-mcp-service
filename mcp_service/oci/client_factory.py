"""OCI Client Factory for managing OCI service clients.

Satisfies: AC-01 (Multiple auth methods), AC-02 (Client caching), AC-05 (14 OCI services)
ADR-008: Python 3.11+ syntax.
ADR-007: OKE Workload Identity preparation.
"""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Any, Literal

import oci
import oci.audit
import oci.budget
import oci.cloud_guard
import oci.container_engine
import oci.core
import oci.database
import oci.identity
import oci.key_management
import oci.logging
import oci.monitoring
import oci.object_storage
from oci.auth.signers import InstancePrincipalsSecurityTokenSigner, get_resource_principals_signer

try:
    usage_client_cls = oci.usage.UsageClient
except AttributeError:
    try:
        usage_client_cls = oci.usage_api.UsageapiClient
    except Exception:
        usage_client_cls = None

# AC-01: supported auth methods
AuthMethod = Literal["api_key", "instance_principal", "resource_principal"]

# Compute default OCI config path (same as settings.py)
_BASE_DIR = Path(__file__).parent.parent.parent
_DEFAULT_OCI_CONFIG_PATH = str(_BASE_DIR / "oci_config")

# AC-02: all 14 supported OCI services
_CLIENT_MAP: dict[str, type] = {
    "compute": oci.core.ComputeClient,
    "network": oci.core.VirtualNetworkClient,
    "identity": oci.identity.IdentityClient,
    "object_storage": oci.object_storage.ObjectStorageClient,
    "block_storage": oci.core.BlockstorageClient,
    "database": oci.database.DatabaseClient,
    "container_engine": oci.container_engine.ContainerEngineClient,
    "vault": oci.key_management.KmsVaultClient,
    "cloud_guard": oci.cloud_guard.CloudGuardClient,
    "audit": oci.audit.AuditClient,
    "logging": oci.logging.LoggingManagementClient,
    "monitoring": oci.monitoring.MonitoringClient,
    "budget": oci.budget.BudgetClient,
}
if usage_client_cls is not None:
    _CLIENT_MAP["usage"] = usage_client_cls


class OCIClientFactory:
    """Thread-safe factory for OCI service clients.

    Supports 3 authentication methods and 14 OCI services.
    Clients are created on first access and cached for reuse.

    Satisfies: AC-01, AC-02, AC-03, AC-06, AC-07

    Example::

        factory = OCIClientFactory(auth_method="api_key")
        compute = factory.get_client("compute")
        result = factory.verify_authentication()
    """

    def __init__(
        self,
        auth_method: AuthMethod = "api_key",
        config_path: str = _DEFAULT_OCI_CONFIG_PATH,
        profile: str = "DEFAULT",
        region: str = "us-ashburn-1",
    ) -> None:
        """Initialise the factory with the chosen auth method."""
        if auth_method not in AuthMethod.__args__:
            raise ValueError(f"Unknown auth_method: '{auth_method}'. Must be one of {list(AuthMethod.__args__)}")

        self.auth_method: AuthMethod = auth_method
        self._config_path = config_path
        self._profile = profile
        self._region = region
        self._oci_config: dict = {}
        self._signer: Any = None
        self._client_cache: dict[str, Any] = {}
        self._cache_lock = Lock()

        self._initialize_auth()

    @classmethod
    def from_settings(cls, settings) -> "OCIClientFactory":
        """Create factory from ServerSettings."""
        return cls(
            auth_method=settings.oci_auth_method,
            config_path=settings.oci_config_path,
            profile=settings.oci_profile,
            region=settings.oci_region,
        )

    @property
    def supported_services(self) -> list[str]:
        """Return sorted list of supported service names."""
        return sorted(_CLIENT_MAP.keys())

    def _initialize_auth(self) -> None:
        """Initialize auth based on the selected method."""
        if self.auth_method == "api_key":
            from .auth.api_key import APIKeyAuth
            auth = APIKeyAuth(config_path=self._config_path, profile=self._profile)
        elif self.auth_method == "instance_principal":
            from .auth.instance_principal import InstancePrincipalAuth
            auth = InstancePrincipalAuth()
        elif self.auth_method == "resource_principal":
            from .auth.resource_principal import ResourcePrincipalAuth
            auth = ResourcePrincipalAuth()

        self._oci_config = auth.get_config()
        self._signer = auth.get_signer()

    def get_client(self, service_name: str) -> Any:
        """Get or create a cached OCI client for the specified service."""
        if service_name not in _CLIENT_MAP:
            raise ValueError(f"Unsupported OCI service: '{service_name}'")

        with self._cache_lock:
            if service_name not in self._client_cache:
                client_class = _CLIENT_MAP[service_name]
                # Handle both class and MagicMock (for tests)
                if callable(client_class):
                    if self.auth_method in ("instance_principal", "resource_principal"):
                        self._client_cache[service_name] = client_class(config={}, signer=self._signer)
                    else:
                        self._client_cache[service_name] = client_class(config=self._oci_config, signer=self._signer)
            return self._client_cache[service_name]

    def verify_authentication(self) -> dict:
        """Verify authentication works by getting user/tenancy info."""
        try:
            identity = self.get_client("identity")
            if self.auth_method == "api_key":
                user = identity.get_user(self._oci_config["user"]).data
                return {
                    "authenticated": True,
                    "user_name": user.name,
                    "user_id": user.id,
                    "tenancy_id": self._oci_config["tenancy"],
                    "region": self._oci_config["region"],
                    "auth_method": self.auth_method,
                }
            else:
                return {
                    "authenticated": True,
                    "auth_method": self.auth_method,
                    "tenancy_id": getattr(self._signer, "tenancy_id", "unknown"),
                    "region": self._region,
                }
        except Exception as e:
            return {
                "authenticated": False,
                "error": str(e),
                "auth_method": self.auth_method,
            }
