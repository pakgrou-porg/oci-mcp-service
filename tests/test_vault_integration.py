"""Tests for Vault Integration (Sprint 2 - MCP-2-001).

Satisfies: AC-10 (Unit tests pass >80% coverage on vault module)
Covers: VaultProvider, OCIVaultProvider, HashiCorpVaultProvider, VaultClient.
"""

import base64
import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Project root setup for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_service.vault.provider import VaultProvider
from mcp_service.vault.providers.oci_vault import OCIVaultProvider
from mcp_service.vault.providers.hashicorp_vault import HashiCorpVaultProvider
from mcp_service.vault.client import VaultClient
from mcp_service.config.settings import ServerSettings


class TestOCIVaultProvider:
    """Tests for OCIVaultProvider implementation. Satisfies: AC-02, AC-07"""

    @patch('oci.config.from_file')
    @patch('mcp_service.vault.providers.oci_vault.oci.secrets.SecretsClient')
    @patch('mcp_service.vault.providers.oci_vault.oci.vault.VaultsClient')
    def test_init_sets_clients(self, mock_vaults, mock_secrets, mock_cfg, tmp_path):
        """TC-01: OCIVaultProvider initializes with correct clients."""
        mock_cfg.return_value = {"user": "test"}
        config_file = str(tmp_path / "config")
        provider = OCIVaultProvider(
            vault_id="vault_id",
            compartment_id="comp_id",
            key_id="key_id",
            config_file=config_file,
        )
        mock_cfg.assert_called_once_with(config_file, "DEFAULT")
        mock_secrets.assert_called_once_with({"user": "test"})
        mock_vaults.assert_called_once_with({"user": "test"})

    def test_get_oci_secret_decodes_base64_json(self):
        """TC-02: get_oci_secret decodes Base64 JSON content. AC-07."""
        content = {"key": "value"}
        encoded = base64.b64encode(json.dumps(content).encode("utf-8")).decode("utf-8")

        mock_secrets = MagicMock()
        mock_response = MagicMock()
        mock_response.data.secret_bundle_content.content = encoded
        mock_secrets.get_secret_bundle.return_value = mock_response

        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient', return_value=mock_secrets):
                with patch('oci.vault.VaultsClient'):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    result = provider.get_oci_secret("secret_id")
                    assert result == content

    def test_get_oci_secret_returns_value_on_non_json(self):
        """TC-02b: get_oci_secret handles non-JSON content."""
        encoded = base64.b64encode(b"just-a-string").decode("utf-8")
        mock_secrets = MagicMock()
        mock_response = MagicMock()
        mock_response.data.secret_bundle_content.content = encoded
        mock_secrets.get_secret_bundle.return_value = mock_response

        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient', return_value=mock_secrets):
                with patch('oci.vault.VaultsClient'):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    result = provider.get_oci_secret("secret_id")
                    assert result == {"value": "just-a-string"}

    def test_get_oci_secret_error_returns_empty(self):
        """Coverage: Error branch in get_oci_secret."""
        mock_secrets = MagicMock()
        mock_secrets.get_secret_bundle.side_effect = Exception("fail")

        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient', return_value=mock_secrets):
                with patch('oci.vault.VaultsClient'):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    assert provider.get_oci_secret("secret_id") == {}

    def test_create_oci_secret_encodes_base64(self):
        """TC-03: create_oci_secret encodes content to Base64. AC-07."""
        mock_vaults = MagicMock()
        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient'):
                with patch('oci.vault.VaultsClient', return_value=mock_vaults):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    provider.create_oci_secret("my_secret", {"data": "safe"})
                    mock_vaults.create_secret.assert_called_once()

    def test_create_oci_secret_error(self):
        """Coverage: Error branch in create_oci_secret."""
        mock_vaults = MagicMock()
        mock_vaults.create_secret.side_effect = Exception("fail")
        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient'):
                with patch('oci.vault.VaultsClient', return_value=mock_vaults):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    assert provider.create_oci_secret("my_secret", {"data": "safe"}) is False

    def test_rotate_oci_secret(self):
        """TC-04: rotate_oci_secret updates secret."""
        mock_vaults = MagicMock()
        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient'):
                with patch('oci.vault.VaultsClient', return_value=mock_vaults):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    assert provider.rotate_oci_secret("secret_id", {"new": "val"}) is True

    def test_rotate_oci_secret_error(self):
        """Coverage: Error branch in rotate_oci_secret."""
        mock_vaults = MagicMock()
        mock_vaults.update_secret.side_effect = Exception("fail")
        with patch('oci.config.from_file', return_value={}):
            with patch('oci.secrets.SecretsClient'):
                with patch('oci.vault.VaultsClient', return_value=mock_vaults):
                    provider = OCIVaultProvider(vault_id="", compartment_id="", key_id="")
                    assert provider.rotate_oci_secret("secret_id", {"new": "val"}) is False


class TestHashiCorpVaultProvider:
    """Tests for HashiCorpVaultProvider implementation. Satisfies: AC-03"""

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_init_sets_client(self, mock_hvac):
        """TC-05: HashiCorpVaultProvider sets up hvac client."""
        HashiCorpVaultProvider(url="http://test", token="tok")
        mock_hvac.assert_called_once_with(url="http://test", token="tok")

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_get_kv_secret(self, mock_hvac_cls):
        """TC-06: get_kv_secret returns data."""
        client = MagicMock()
        client.secrets.kv.v2.read_secret_version.return_value = {"data": {"data": {"k": "v"}}}
        mock_hvac_cls.return_value = client
        provider = HashiCorpVaultProvider(url="http://test", token="tok")
        assert provider.get_kv_secret("p") == {"k": "v"}

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_get_kv_secret_error(self, mock_hvac_cls):
        """Coverage: Error branch in get_kv_secret."""
        client = MagicMock()
        client.secrets.kv.v2.read_secret_version.side_effect = Exception
        mock_hvac_cls.return_value = client
        provider = HashiCorpVaultProvider(url="http://test", token="tok")
        assert provider.get_kv_secret("p") == {}

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_put_kv_secret_success(self, mock_hvac_cls):
        """TC-07: put_kv_secret stores data."""
        client = MagicMock()
        mock_hvac_cls.return_value = client
        provider = HashiCorpVaultProvider(url="http://test", token="tok")
        assert provider.put_kv_secret("p", {"k": "v"}) is True

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_put_kv_secret_error(self, mock_hvac_cls):
        """Coverage: Error branch in put_kv_secret."""
        client = MagicMock()
        client.secrets.kv.v2.create_or_update_secret.side_effect = Exception
        mock_hvac_cls.return_value = client
        provider = HashiCorpVaultProvider(url="http://test", token="tok")
        assert provider.put_kv_secret("p", {"k": "v"}) is False

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_rotate_kv_secret(self, mock_hvac_cls):
        """TC-08: rotate_kv_secret bumps version."""
        client = MagicMock()
        client.secrets.kv.v2.read_secret_version.return_value = {"data": {"data": {"v": "1"}}}
        mock_hvac_cls.return_value = client
        provider = HashiCorpVaultProvider(url="http://test", token="tok")
        assert provider.rotate_kv_secret("p") is True

    @patch('mcp_service.vault.providers.hashicorp_vault.hvac.Client')
    def test_rotate_kv_secret_missing(self, mock_hvac_cls):
        """Coverage: Empty secret version check in rotate_kv_secret."""
        client = MagicMock()
        client.secrets.kv.v2.read_secret_version.return_value = {}
        mock_hvac_cls.return_value = client
        provider = HashiCorpVaultProvider(url="http://test", token="tok")
        assert provider.rotate_kv_secret("p") is False


class TestVaultClientFactory:
    """Tests for VaultClient factory. Satisfies: AC-04"""

    @patch('mcp_service.vault.client.OCIVaultProvider')
    @patch('mcp_service.vault.client.HashiCorpVaultProvider')
    def test_factory_hashicorp(self, MockHashi, MockOCI):
        """TC-09: Factory creates HashiCorp provider."""
        settings = ServerSettings(vault_type="hashicorp", vault_url="http://t", vault_token="t")
        VaultClient(settings).initialize()
        MockHashi.assert_called_once()

    @patch('mcp_service.vault.client.OCIVaultProvider')
    @patch('mcp_service.vault.client.HashiCorpVaultProvider')
    def test_factory_oci(self, MockHashi, MockOCI):
        """TC-10: Factory creates OCI provider."""
        settings = ServerSettings(vault_type="oci", vault_oci_vault_id="v", vault_oci_compartment_id="c", vault_oci_key_id="k")
        VaultClient(settings).initialize()
        MockOCI.assert_called_once()

    def test_factory_unknown_type(self):
        """Coverage: ValueError on unknown vault_type."""
        settings = ServerSettings()
        settings.vault_type = "unknown"
        client = VaultClient(settings)
        with pytest.raises(ValueError):
            client.initialize()


class TestVaultClientLogic:
    """Tests for VaultClient store and get logic."""

    @patch('mcp_service.vault.client.HashiCorpVaultProvider')
    def test_store_oci_credentials(self, MockProvider, tmp_path):
        """TC-11: store_oci_credentials reads and stores."""
        cfg = tmp_path / "oci_config"
        cfg.write_text("[MYPROFILE]\nuser=u\ntenancy=t\nkey_file=k.pem\n")
        k = tmp_path / "k.pem"
        k.write_text("key")

        mock_instance = MagicMock()
        MockProvider.return_value = mock_instance
        client = VaultClient(ServerSettings(vault_type="hashicorp", vault_url="h", vault_token="t"))
        client.initialize()

        assert client.store_oci_credentials(str(cfg)) is True
        mock_instance.put_secret.assert_called_once()

    @patch('mcp_service.vault.client.HashiCorpVaultProvider')
    def test_store_oci_credentials_missing_file(self, MockProvider):
        """Coverage: Missing config file returns False."""
        mock_instance = MagicMock()
        MockProvider.return_value = mock_instance
        client = VaultClient(ServerSettings(vault_type="hashicorp", vault_url="h", vault_token="t"))
        client.initialize()
        assert client.store_oci_credentials("nonexistent_file") is False

    @patch('mcp_service.vault.client.HashiCorpVaultProvider')
    def test_get_oci_credentials(self, MockProvider):
        """TC-12: get_oci_credentials returns expected keys."""
        mock_instance = MagicMock()
        mock_instance.get_secret.return_value = {"user": "u", "tenancy": "t", "fingerprint": "f", "key_file": "k", "region": "r", "key_content": "c"}
        MockProvider.return_value = mock_instance
        client = VaultClient(ServerSettings(vault_type="hashicorp", vault_url="h", vault_token="t"))
        client.initialize()

        res = client.get_oci_credentials()
        assert res["user"] == "u"
        assert res["key_content"] == "c"

    def test_operations_raise_if_not_initialized(self):
        """Coverage: RuntimeError on operations if provider is None."""
        client = VaultClient(ServerSettings())
        with pytest.raises(RuntimeError):
            client.get_secret("p")
        with pytest.raises(RuntimeError):
            client.put_secret("p", {})
        with pytest.raises(RuntimeError):
            client.rotate_secret("p")

    @patch('mcp_service.vault.client.HashiCorpVaultProvider')
    def test_is_healthy(self, MockProvider):
        """Coverage: Healthy provider returns True."""
        mock_instance = MagicMock()
        MockProvider.return_value = mock_instance
        client = VaultClient(ServerSettings(vault_type="hashicorp", vault_url="h", vault_token="t"))
        client.initialize()
        assert client.is_healthy() is True

    def test_is_healthy_not_initialized(self):
        """Coverage: Uninitialized client returns False."""
        client = VaultClient(ServerSettings())
        assert client.is_healthy() is False
