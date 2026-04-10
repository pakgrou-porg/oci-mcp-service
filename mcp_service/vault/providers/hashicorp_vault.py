"""HashiCorp Vault Provider implementation.

Satisfies: AC-03
ADR-004: HashiCorp Vault for development environments.
"""

import logging
from typing import Optional

import hvac

from ..provider import VaultProvider

logger = logging.getLogger(__name__)


class HashiCorpVaultProvider(VaultProvider):
    """VaultProvider implementation using HashiCorp Vault KV v2 API.

    Satisfies: AC-03
    """

    def __init__(
        self,
        url: str,
        token: str,
        mount_point: str = "secret",
    ) -> None:
        """Initialize HashiCorp Vault provider.

        Args:
            url: Vault URL.
            token: Authentication token.
            mount_point: KV v2 mount point (default: secret).

        Satisfies: AC-03
        """
        self._client = hvac.Client(url=url, token=token)
        self._mount_point = mount_point

    def get_kv_secret(self, path: str) -> dict:
        """Retrieve secret from KV v2.

        Satisfies: AC-03
        """
        try:
            response = self._client.secrets.kv.v2.read_secret_version(
                path=path, mount_point=self._mount_point
            )
            return response.get("data", {}).get("data", {})
        except Exception as e:
            logger.error(f"HashiCorp Vault get failed for {path}: {e}")
            return {}

    def put_kv_secret(self, path: str, secret: dict) -> bool:
        """Store secret in KV v2.

        Satisfies: AC-03
        """
        try:
            self._client.secrets.kv.v2.create_or_update_secret(
                path=path, secret=secret, mount_point=self._mount_point
            )
            return True
        except Exception as e:
            logger.error(f"HashiCorp Vault put failed for {path}: {e}")
            return False

    def rotate_kv_secret(self, path: str) -> bool:
        """Rotate secret by creating a new version (KV v2 behavior).

        Satisfies: AC-03
        """
        try:
            current = self.get_kv_secret(path)
            if not current:
                return False
            # Writing back bumps the version in KV v2
            return self.put_kv_secret(path, current)
        except Exception as e:
            logger.error(f"HashiCorp Vault rotate failed for {path}: {e}")
            return False

    # VaultProvider Interface Implementation (AC-01)

    def get_secret(self, path: str) -> dict:
        """AC-01: Retrieve secret via path."""
        return self.get_kv_secret(path)

    def put_secret(self, path: str, secret: dict) -> bool:
        """AC-01: Store secret via path."""
        return self.put_kv_secret(path, secret)

    def rotate_secret(self, path: str) -> bool:
        """AC-01: Rotate secret via path."""
        return self.rotate_kv_secret(path)
