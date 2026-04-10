"""OCI Instance Principal authentication provider.

Satisfies: AC-01 (instance_principal auth method), ADR-007 (OKE Workload Identity)
ADR-008: Python 3.11+ syntax.
"""

from __future__ import annotations

from oci.auth.signers import InstancePrincipalsSecurityTokenSigner


class InstancePrincipalAuth:
    """Authenticate using OCI Instance Principal (IMDS-based token exchange).

    Suitable for compute instances and OKE nodes running in OCI.
    No credentials file required — identity derived from instance metadata.

    Satisfies: AC-01, AC-06, ADR-007
    """

    def __init__(self) -> None:
        """Initialise Instance Principal signer.

        Raises:
            oci.exceptions.RequestException: If instance metadata service
                is unreachable (i.e. not running on an OCI instance).
        """
        # AC-01: instance principal signer — no config file needed
        # AC-06: credentials derived from instance metadata, never hardcoded
        # ADR-007: enables OKE Workload Identity pattern
        self._signer = InstancePrincipalsSecurityTokenSigner()

    def get_config(self) -> dict:  # AC-01: uniform interface
        """Return empty config — instance principals need no config dict."""
        return {}  # OCI SDK accepts empty config when signer is provided

    def get_signer(self) -> InstancePrincipalsSecurityTokenSigner:  # AC-01
        """Return the instance principal signer."""
        return self._signer
