"""OCI Resource Principal authentication provider.

Satisfies: AC-01 (resource_principal auth method), ADR-007 (OKE Workload Identity)
ADR-008: Python 3.11+ syntax.
"""

from __future__ import annotations

from oci.auth.signers import get_resource_principals_signer


class ResourcePrincipalAuth:
    """Authenticate using OCI Resource Principal (OKE Workload Identity).

    Suitable for OKE pods and OCI Functions. Credentials are injected
    by the OCI runtime via RPST token and RPST private key env vars.
    No config file required.

    Satisfies: AC-01, AC-06, ADR-007
    """

    def __init__(self) -> None:
        """Initialise Resource Principal signer.

        Raises:
            EnvironmentError: If OCI_RESOURCE_PRINCIPAL_* environment
                variables are not set by the OCI runtime.
        """
        # AC-01: resource principal signer — OKE Workload Identity
        # AC-06: credentials injected by OCI runtime, never hardcoded
        # ADR-007: primary auth method for OKE production deployment
        self._signer = get_resource_principals_signer()

    def get_config(self) -> dict:  # AC-01: uniform interface
        """Return empty config — resource principals need no config dict."""
        return {}  # OCI SDK accepts empty config when signer is provided

    def get_signer(self):  # AC-01: uniform interface
        """Return the resource principal signer."""
        return self._signer
