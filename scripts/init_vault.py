"""One-time CLI script to migrate OCI config file to Vault.

Task 6: Create CLI utility.
Satisfies: AC-06, AC-09.
ADR-004: Uses VaultClient factory to support both OCI and HashiCorp backends.
"""

import configparser
import os
import sys
import logging
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.absolute()))

from mcp_service.vault.client import VaultClient
from mcp_service.config.settings import ServerSettings

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def main() -> int:
    """Execute Vault migration and verification.

    Satisfies: AC-09
    """
    # Allow config path override via environment
    config_path = os.environ.get("OCI_CONFIG_PATH", "oci_config")
    if not os.path.exists(config_path):
        print(f"Error: OCI config file not found at {config_path}")
        return 1

    print(f"[INIT] Initializing Vault client...")
    settings = ServerSettings()
    client = VaultClient(settings)

    try:
        client.initialize()
        print(f"[INIT] Vault provider initialized: {settings.vault_type}")
    except Exception as e:
        print(f"[FAIL] Failed to initialize vault client: {e}")
        return 1

    print(f"[STORE] Storing credentials from {config_path}...")
    if not client.store_oci_credentials(config_path):
        print("[FAIL] Failed to store credentials.")
        return 1
    print("[STORE] Credentials stored successfully.")

    # Verification Phase
    print("[VERIFY] Checking retrieval...")
    config = configparser.ConfigParser()
    config.read(config_path)

    success = True
    for profile in config.sections():
        creds = client.get_oci_credentials(profile)
        # Basic validity check: user field must exist
        if not creds.get("user"):
            print(f"[FAIL] Verification failed for profile '{profile}': missing user key")
            success = False
        else:
            print(f"[PASS] Verification passed for profile '{profile}'")

    if success:
        print("[OK] Migration completed and verified.")
        return 0
    else:
        print("[WARN] Migration completed but verification failed for some profiles.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
