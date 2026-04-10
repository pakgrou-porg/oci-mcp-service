"""Unit tests for OCI Client Factory — MCP-1-003.

AC traceability:
  AC-01: auth method initialization tests
  AC-02: client caching and 14-service coverage tests
  AC-03: verify_authentication tests
  AC-04: >80% coverage enforced by pytest-cov in pyproject.toml
  AC-05: ServerSettings OCI fields tests
  AC-06: no hardcoded credentials (mocked at boundary)
  AC-07: Python 3.11+ syntax throughout
"""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from mcp_service.oci.client_factory import OCIClientFactory, _CLIENT_MAP
from mcp_service.oci.config.oci_config import OCIConfig
from mcp_service.config.settings import ServerSettings


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_OCI_CONFIG: dict[str, str] = {
    "user": "ocid1.user.oc1..testuser",
    "tenancy": "ocid1.tenancy.oc1..testtenancy",
    "fingerprint": "aa:bb:cc:dd:ee:ff",
    "key_file": "/tmp/test_key.pem",
    "region": "us-ashburn-1",
}


def _make_api_key_factory(
    mock_from_file: MagicMock,
    mock_signer_cls: MagicMock,
    config: dict | None = None,
) -> OCIClientFactory:
    """Helper: build an api_key factory with mocked OCI SDK calls."""
    mock_from_file.return_value = config or SAMPLE_OCI_CONFIG
    mock_signer_cls.return_value = MagicMock(name="api_key_signer")
    return OCIClientFactory(
        auth_method="api_key",
        config_path="/fake/oci/config",
        profile="DEFAULT",
        region="us-ashburn-1",
    )


# ===========================================================================
# AC-01: Auth method initialisation
# ===========================================================================

class TestAPIKeyAuth:
    """AC-01: API key authentication initialisation."""

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_api_key_sets_auth_method(self, mock_from_file, mock_signer_cls):
        """AC-01: factory.auth_method == 'api_key' after construction."""
        factory = _make_api_key_factory(mock_from_file, mock_signer_cls)
        assert factory.auth_method == "api_key"  # AC-01

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_api_key_config_populated(self, mock_from_file, mock_signer_cls):
        """AC-01: _oci_config is populated from from_file result."""
        factory = _make_api_key_factory(mock_from_file, mock_signer_cls)
        assert factory._oci_config == SAMPLE_OCI_CONFIG  # AC-01, AC-06

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_api_key_signer_is_set(self, mock_from_file, mock_signer_cls):
        """AC-01: _signer is populated after api_key init."""
        factory = _make_api_key_factory(mock_from_file, mock_signer_cls)
        assert factory._signer is not None  # AC-01

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_api_key_calls_from_file_with_correct_args(
        self, mock_from_file, mock_signer_cls
    ):
        """AC-01, AC-06: from_file called with the injected config_path."""
        mock_from_file.return_value = SAMPLE_OCI_CONFIG
        mock_signer_cls.return_value = MagicMock()
        OCIClientFactory(
            auth_method="api_key",
            config_path="/my/oci/config",
            profile="MYPROFILE",
        )
        mock_from_file.assert_called_once_with(
            file_location="/my/oci/config",
            profile_name="MYPROFILE",
        )  # AC-06: path injected, never hardcoded


class TestInstancePrincipalAuth:
    """AC-01: Instance Principal authentication initialisation."""

    @patch(
        "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
    )
    def test_instance_principal_sets_auth_method(self, mock_signer_cls):
        """AC-01: factory.auth_method == 'instance_principal'."""
        mock_signer_cls.return_value = MagicMock(name="ip_signer")
        factory = OCIClientFactory(auth_method="instance_principal")
        assert factory.auth_method == "instance_principal"  # AC-01

    @patch(
        "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
    )
    def test_instance_principal_empty_config(self, mock_signer_cls):
        """AC-01: _oci_config is empty dict for instance principal."""
        mock_signer_cls.return_value = MagicMock()
        factory = OCIClientFactory(auth_method="instance_principal")
        assert factory._oci_config == {}  # AC-01: no config file needed

    @patch(
        "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
    )
    def test_instance_principal_signer_set(self, mock_signer_cls):
        """AC-01: _signer is the InstancePrincipalsSecurityTokenSigner instance."""
        mock_signer = MagicMock(name="ip_signer")
        mock_signer_cls.return_value = mock_signer
        factory = OCIClientFactory(auth_method="instance_principal")
        assert factory._signer is mock_signer  # AC-01


class TestResourcePrincipalAuth:
    """AC-01: Resource Principal authentication initialisation."""

    @patch("mcp_service.oci.auth.resource_principal.get_resource_principals_signer")
    def test_resource_principal_sets_auth_method(self, mock_get_signer):
        """AC-01: factory.auth_method == 'resource_principal'."""
        mock_get_signer.return_value = MagicMock(name="rp_signer")
        factory = OCIClientFactory(auth_method="resource_principal")
        assert factory.auth_method == "resource_principal"  # AC-01

    @patch("mcp_service.oci.auth.resource_principal.get_resource_principals_signer")
    def test_resource_principal_empty_config(self, mock_get_signer):
        """AC-01: _oci_config is empty dict for resource principal."""
        mock_get_signer.return_value = MagicMock()
        factory = OCIClientFactory(auth_method="resource_principal")
        assert factory._oci_config == {}  # AC-01

    @patch("mcp_service.oci.auth.resource_principal.get_resource_principals_signer")
    def test_resource_principal_signer_set(self, mock_get_signer):
        """AC-01: _signer is the resource principals signer."""
        mock_signer = MagicMock(name="rp_signer")
        mock_get_signer.return_value = mock_signer
        factory = OCIClientFactory(auth_method="resource_principal")
        assert factory._signer is mock_signer  # AC-01


class TestInvalidAuthMethod:
    """AC-01: Unknown auth method raises ValueError immediately."""

    def test_unknown_auth_method_raises(self):
        """AC-01: ValueError raised for unrecognised auth_method."""
        with pytest.raises(ValueError, match="Unknown auth_method"):  # AC-01
            OCIClientFactory(auth_method="magic_auth")  # type: ignore[arg-type]


# ===========================================================================
# AC-02: Client caching and 14-service coverage
# ===========================================================================

class TestGetClient:
    """AC-02: get_client returns correct cached clients for all 14 services."""

    @pytest.fixture
    def factory(self):
        """Instance principal factory — no OCI config file needed."""
        with patch(
            "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
        ) as mock_cls:
            mock_cls.return_value = MagicMock(name="ip_signer")
            f = OCIClientFactory(auth_method="instance_principal")
        return f

    @pytest.mark.parametrize("service_name", sorted(_CLIENT_MAP.keys()))
    def test_get_client_all_services(self, factory, service_name):
        """AC-02: get_client returns a non-None object for each of the 14 services."""
        with patch.dict(
            "mcp_service.oci.client_factory._CLIENT_MAP",
            {service_name: MagicMock(return_value=MagicMock(name=service_name))},
        ):
            client = factory.get_client(service_name)
            assert client is not None  # AC-02

    def test_get_client_caches_result(self, factory):
        """AC-02: second call for same service returns cached instance."""
        mock_client = MagicMock(name="compute_client")
        mock_cls = MagicMock(return_value=mock_client)
        with patch.dict(
            "mcp_service.oci.client_factory._CLIENT_MAP",
            {"compute": mock_cls},
        ):
            first = factory.get_client("compute")
            second = factory.get_client("compute")
            assert first is second  # AC-02: same object from cache
            assert mock_cls.call_count == 1  # AC-02: constructor called once only

    def test_get_client_unsupported_service_raises(self, factory):
        """AC-02: ValueError raised for unsupported service name."""
        with pytest.raises(ValueError, match="Unsupported OCI service"):  # AC-02
            factory.get_client("nonexistent_service")

    def test_supported_services_property(self, factory):
        """AC-02: supported_services returns sorted list of 14 service names."""
        services = factory.supported_services
        assert len(services) == 14  # AC-02: exactly 14 services
        assert services == sorted(services)  # AC-02: sorted
        assert "compute" in services
        assert "identity" in services
        assert "usage" in services
        assert "budget" in services

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_api_key_client_uses_config(self, mock_from_file, mock_signer_cls):
        """AC-01, AC-02: api_key clients constructed with full config + signer."""
        factory = _make_api_key_factory(mock_from_file, mock_signer_cls)
        mock_client = MagicMock()
        mock_cls = MagicMock(return_value=mock_client)
        with patch.dict(
            "mcp_service.oci.client_factory._CLIENT_MAP",
            {"identity": mock_cls},
        ):
            factory.get_client("identity")
            # AC-01: api_key passes full config dict
            mock_cls.assert_called_once_with(
                config=SAMPLE_OCI_CONFIG, signer=factory._signer
            )

    @patch(
        "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
    )
    def test_instance_principal_client_uses_empty_config(
        self, mock_signer_cls
    ):
        """AC-01, ADR-007: instance_principal clients use empty config + signer."""
        mock_signer = MagicMock()
        mock_signer_cls.return_value = mock_signer
        factory = OCIClientFactory(auth_method="instance_principal")
        mock_client = MagicMock()
        mock_cls = MagicMock(return_value=mock_client)
        with patch.dict(
            "mcp_service.oci.client_factory._CLIENT_MAP",
            {"compute": mock_cls},
        ):
            factory.get_client("compute")
            # ADR-007: empty config dict for instance principal
            mock_cls.assert_called_once_with(config={}, signer=mock_signer)


# ===========================================================================
# AC-03: verify_authentication
# ===========================================================================

class TestVerifyAuthentication:
    """AC-03: verify_authentication returns correct result for each auth method."""

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_verify_api_key_success(self, mock_from_file, mock_signer_cls):
        """AC-03: api_key success path returns user + tenancy metadata."""
        factory = _make_api_key_factory(mock_from_file, mock_signer_cls)

        mock_user = MagicMock()
        mock_user.id = "ocid1.user.test"
        mock_user.name = "testuser"
        mock_identity = MagicMock()
        mock_identity.get_user.return_value.data = mock_user

        with patch.object(factory, "get_client", return_value=mock_identity):
            result = factory.verify_authentication()  # AC-03

        assert result["authenticated"] is True  # AC-03
        assert result["auth_method"] == "api_key"  # AC-03
        assert "tenancy_id" in result  # AC-03
        assert "region" in result  # AC-03

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_verify_api_key_failure_returns_error(self, mock_from_file, mock_signer_cls):
        """AC-03: authentication failure surfaces error dict, not exception."""
        factory = _make_api_key_factory(mock_from_file, mock_signer_cls)

        with patch.object(
            factory, "get_client", side_effect=Exception("Auth failed")
        ):
            result = factory.verify_authentication()  # AC-03

        assert result["authenticated"] is False  # AC-03
        assert "error" in result  # AC-03
        assert "Auth failed" in result["error"]

    @patch(
        "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
    )
    def test_verify_instance_principal_success(self, mock_signer_cls):
        """AC-03: instance_principal success path returns signer metadata."""
        mock_signer = MagicMock()
        mock_signer.tenancy_id = "ocid1.tenancy.oc1..test"
        mock_signer_cls.return_value = mock_signer
        factory = OCIClientFactory(
            auth_method="instance_principal", region="us-phoenix-1"
        )

        mock_identity = MagicMock()
        with patch.object(factory, "get_client", return_value=mock_identity):
            result = factory.verify_authentication()  # AC-03

        assert result["authenticated"] is True  # AC-03
        assert result["auth_method"] == "instance_principal"  # AC-03
        assert result["tenancy_id"] == "ocid1.tenancy.oc1..test"  # AC-03
        assert result["region"] == "us-phoenix-1"  # AC-03

    @patch(
        "mcp_service.oci.auth.instance_principal.InstancePrincipalsSecurityTokenSigner"
    )
    def test_verify_instance_principal_no_tenancy_id(self, mock_signer_cls):
        """AC-03: signer without tenancy_id attr returns 'unknown'."""
        mock_signer = MagicMock(spec=[])  # no tenancy_id attribute
        mock_signer_cls.return_value = mock_signer
        factory = OCIClientFactory(auth_method="instance_principal")

        mock_identity = MagicMock()
        with patch.object(factory, "get_client", return_value=mock_identity):
            result = factory.verify_authentication()

        assert result["tenancy_id"] == "unknown"  # AC-03: graceful fallback

    @patch("mcp_service.oci.auth.resource_principal.get_resource_principals_signer")
    def test_verify_resource_principal_success(self, mock_get_signer):
        """AC-03: resource_principal success path."""
        mock_signer = MagicMock()
        mock_signer.tenancy_id = "ocid1.tenancy.oc1..rp"
        mock_get_signer.return_value = mock_signer
        factory = OCIClientFactory(
            auth_method="resource_principal", region="eu-frankfurt-1"
        )

        with patch.object(factory, "get_client", return_value=MagicMock()):
            result = factory.verify_authentication()  # AC-03

        assert result["authenticated"] is True  # AC-03
        assert result["auth_method"] == "resource_principal"  # AC-03
        assert result["region"] == "eu-frankfurt-1"  # AC-03


# ===========================================================================
# AC-05: ServerSettings OCI fields
# ===========================================================================

class TestServerSettingsOCIFields:
    """AC-05: ServerSettings exposes OCI config fields via pydantic-settings."""

    def test_oci_defaults(self):
        """AC-05: OCI fields have correct defaults."""
        settings = ServerSettings()
        assert settings.oci_config_path == ""  # AC-06: empty by default
        assert settings.oci_profile == "DEFAULT"  # AC-05
        assert settings.oci_region == "us-ashburn-1"  # AC-05
        assert settings.oci_auth_method == "api_key"  # AC-05

    def test_oci_auth_method_env_override(self, monkeypatch):
        """AC-05: oci_auth_method overridden via MCP_OCI_AUTH_METHOD env var."""
        monkeypatch.setenv("MCP_OCI_AUTH_METHOD", "instance_principal")
        settings = ServerSettings()
        assert settings.oci_auth_method == "instance_principal"  # AC-05

    def test_oci_config_path_env_override(self, monkeypatch):
        """AC-05, AC-06: oci_config_path overridden via env var."""
        monkeypatch.setenv("MCP_OCI_CONFIG_PATH", "/custom/oci/config")
        settings = ServerSettings()
        assert settings.oci_config_path == "/custom/oci/config"  # AC-05, AC-06

    def test_oci_region_env_override(self, monkeypatch):
        """AC-05: oci_region overridden via env var."""
        monkeypatch.setenv("MCP_OCI_REGION", "ap-tokyo-1")
        settings = ServerSettings()
        assert settings.oci_region == "ap-tokyo-1"  # AC-05

    def test_oci_profile_env_override(self, monkeypatch):
        """AC-05: oci_profile overridden via env var."""
        monkeypatch.setenv("MCP_OCI_PROFILE", "PROD")
        settings = ServerSettings()
        assert settings.oci_profile == "PROD"  # AC-05


# ===========================================================================
# AC-05: OCIClientFactory.from_settings
# ===========================================================================

class TestFromSettings:
    """AC-05: from_settings() constructs factory from ServerSettings."""

    @patch("mcp_service.oci.auth.api_key.oci.signer.Signer")
    @patch("mcp_service.oci.auth.api_key.oci.config.from_file")
    def test_from_settings_api_key(self, mock_from_file, mock_signer_cls):
        """AC-05: from_settings builds api_key factory from settings."""
        mock_from_file.return_value = SAMPLE_OCI_CONFIG
        mock_signer_cls.return_value = MagicMock()

        settings = MagicMock()
        settings.oci_auth_method = "api_key"
        settings.oci_config_path = "/fake/oci/config"
        settings.oci_profile = "DEFAULT"
        settings.oci_region = "us-ashburn-1"

        factory = OCIClientFactory.from_settings(settings)  # AC-05
        assert factory.auth_method == "api_key"  # AC-05
        assert factory._config_path == "/fake/oci/config"
        assert factory._region == "us-ashburn-1"


# ===========================================================================
# AC-01: OCIConfig validation
# ===========================================================================

class TestOCIConfig:
    """AC-05, AC-06: OCIConfig validation logic."""

    def test_validate_api_key_without_path_raises(self):
        """AC-06: ValueError if api_key selected but config_path is empty."""
        cfg = OCIConfig(auth_method="api_key", config_path="")
        with pytest.raises(ValueError, match="MCP_OCI_CONFIG_PATH"):  # AC-06
            cfg.validate()

    def test_validate_api_key_missing_file_raises(self, tmp_path):
        """AC-06: FileNotFoundError if config file does not exist."""
        cfg = OCIConfig(
            auth_method="api_key",
            config_path=str(tmp_path / "nonexistent.ini"),
        )
        with pytest.raises(FileNotFoundError):  # AC-06
            cfg.validate()

    def test_validate_api_key_existing_file_ok(self, tmp_path):
        """AC-06: validate() passes when config file exists."""
        config_file = tmp_path / "oci_config"
        config_file.write_text("[DEFAULT]\n")
        cfg = OCIConfig(auth_method="api_key", config_path=str(config_file))
        cfg.validate()  # AC-06: should not raise

    def test_validate_instance_principal_no_file_needed(self):
        """AC-01: instance_principal skips file validation entirely."""
        cfg = OCIConfig(auth_method="instance_principal", config_path="")
        cfg.validate()  # AC-01: should not raise

    def test_validate_resource_principal_no_file_needed(self):
        """AC-01: resource_principal skips file validation entirely."""
        cfg = OCIConfig(auth_method="resource_principal", config_path="")
        cfg.validate()  # AC-01: should not raise

    def test_from_settings(self):
        """AC-05: from_settings populates all fields."""
        settings = MagicMock()
        settings.oci_auth_method = "resource_principal"
        settings.oci_config_path = "/path/to/config"
        settings.oci_profile = "CUSTOM"
        settings.oci_region = "ap-sydney-1"

        cfg = OCIConfig.from_settings(settings)  # AC-05
        assert cfg.auth_method == "resource_principal"
        assert cfg.config_path == "/path/to/config"
        assert cfg.profile == "CUSTOM"
        assert cfg.region == "ap-sydney-1"
