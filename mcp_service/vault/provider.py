"""VaultProvider abstraction for credential storage.

Satisfies: AC-01
ADR-004: VaultProvider (OCI Vault prod / HashiCorp dev).
"""

from abc import ABC, abstractmethod


class VaultProvider(ABC):
    """Abstract base class defining the contract for Vault implementations.

    Satisfies: AC-01
    """

    @abstractmethod
    def get_secret(self, path: str) -> dict:
        """Retrieve a secret from the vault.

        Args:
            path: The unique path/identifier for the secret.

        Returns:
            dict: The secret data as a dictionary.

        Satisfies: AC-01
        """
        pass

    @abstractmethod
    def put_secret(self, path: str, secret: dict) -> bool:
        """Store a secret in the vault.

        Args:
            path: The unique path/identifier for the secret.
            secret: The secret data to store.

        Returns:
            bool: True if successful, False otherwise.

        Satisfies: AC-01
        """
        pass

    @abstractmethod
    def rotate_secret(self, path: str) -> bool:
        """Rotate the secret at the given path.

        Args:
            path: The unique path/identifier for the secret to rotate.

        Returns:
            bool: True if rotation was successful, False otherwise.

        Satisfies: AC-01
        """
        pass
