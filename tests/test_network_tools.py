"""Unit tests for OCI Network (VCN, Subnet, Gateway) tools. MCP-2-005."""

import pytest
from unittest.mock import MagicMock, patch, PropertyMock

from mcp_service.tools.network import NetworkService


class TestNetworkService:
    """Network CRUD operations tests. Satisfies: AC-01 through AC-08, ADR-008."""

    @pytest.fixture
    def mock_factory(self):
        factory = MagicMock()
        factory.get_client.return_value = MagicMock()
        return factory

    @pytest.fixture
    def service(self, mock_factory):
        return NetworkService(mock_factory)

    # --- AC-01: oci_list_vcns returns filtered list ---
    def test_list_vcns_basic(self, service, mock_factory):
        """AC-01: List VCNs returns list for compartment."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_resp.data = [
            MagicMock(id="ocid1.vcn..1", display_name="dev-vcn", cidr_blocks=["10.0.0.0/16"]),
            MagicMock(id="ocid1.vcn..2", display_name="prod-vcn", cidr_blocks=["10.1.0.0/16"]),
        ]
        for v in mock_resp.data:
            v.to_dict.return_value = {"id": v.id, "display_name": v.display_name, "cidr_blocks": v.cidr_blocks}
        mock_net.list_vcns.return_value = mock_resp

        result = service.list_vcns("ocid1.compartment..root")
        assert len(result) == 2
        mock_net.list_vcns.assert_called_once_with(compartment_id="ocid1.compartment..root", limit=1000)

    def test_list_vcns_with_display_name(self, service, mock_factory):
        """AC-01: List VCNs filters by display_name."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_vcn = MagicMock(id="ocid1.vcn..1", display_name="dev-vcn", cidr_blocks=["10.0.0.0/16"])
        mock_vcn.to_dict.return_value = {"id": mock_vcn.id, "display_name": mock_vcn.display_name}
        mock_resp.data = [mock_vcn]
        mock_net.list_vcns.return_value = mock_resp

        result = service.list_vcns("ocid1.compartment..root", display_name="dev-vcn")
        assert len(result) == 1
        mock_net.list_vcns.assert_called_once_with(
            compartment_id="ocid1.compartment..root", limit=1000, display_name="dev-vcn"
        )

    def test_list_vcns_returns_empty_on_error(self, service, mock_factory):
        """AC-07: Error handling returns empty list."""
        mock_net = mock_factory.get_client.return_value
        mock_net.list_vcns.side_effect = Exception("Network Error")
        result = service.list_vcns("ocid1.compartment..root")
        assert result == []

    # --- AC-02: oci_create_vcn creates VCN with CIDR, returns details ---
    def test_create_vcn_success(self, service, mock_factory):
        """AC-02: Create VCN returns details."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_resp.data.to_dict.return_value = {
            "id": "ocid1.vcn..new",
            "display_name": "test-vcn",
            "cidr_blocks": ["10.2.0.0/16"],
            "lifecycle_state": "AVAILABLE",
        }
        mock_net.create_vcn.return_value = mock_resp

        with patch("mcp_service.tools.network.oci.core.models.CreateVcnDetails") as MockDetails:
            MockDetails.return_value = MagicMock()
            result = service.create_vcn("ocid1.compartment..root", ["10.2.0.0/16"], "test-vcn", dns_label="dev")

        assert result["display_name"] == "test-vcn"
        mock_net.create_vcn.assert_called_once()

    def test_create_vcn_returns_none_on_error(self, service, mock_factory):
        """AC-07: Error handling returns None on failure."""
        mock_net = mock_factory.get_client.return_value
        mock_net.create_vcn.side_effect = Exception("ServiceLimitExceeded")
        with patch("mcp_service.tools.network.oci.core.models.CreateVcnDetails"):
            result = service.create_vcn("cid1", ["10.0.0.0/16"], "test-vcn")
        assert result is None

    # --- AC-03: oci_delete_vcn requires confirm=True ---
    def test_delete_vcn_without_confirm_raises(self, service, mock_factory):
        """AC-03: Delete VCN raises ValueError if not confirmed."""
        with pytest.raises(ValueError, match="confirm=True"):
            service.delete_vcn("ocid1.vcn..1")

    def test_delete_vcn_success(self, service, mock_factory):
        """AC-03: Delete VCN succeeds with confirm=True."""
        mock_net = mock_factory.get_client.return_value
        mock_net.delete_vcn.return_value = MagicMock()
        result = service.delete_vcn("ocid1.vcn..1", confirm=True)
        assert result is True
        mock_net.delete_vcn.assert_called_once_with(vcn_id="ocid1.vcn..1")

    def test_delete_vcn_error_returns_false(self, service, mock_factory):
        """AC-07: Delete VCN error returns False."""
        mock_net = mock_factory.get_client.return_value
        mock_net.delete_vcn.side_effect = Exception("ResourceLocked")
        result = service.delete_vcn("ocid1.vcn..1", confirm=True)
        assert result is False

    # --- AC-04: oci_list_subnets filters by compartment/VCN ---
    def test_list_subnets_basic(self, service, mock_factory):
        """AC-04: List subnets filters by compartment."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_sn = MagicMock(id="ocid1.subnet..1", display_name="subnet-a", cidr_block="10.0.1.0/24")
        mock_sn.to_dict.return_value = {"id": mock_sn.id, "display_name": mock_sn.display_name}
        mock_resp.data = [mock_sn]
        mock_net.list_subnets.return_value = mock_resp

        result = service.list_subnets("ocid1.compartment..root")
        assert len(result) == 1
        mock_net.list_subnets.assert_called_once_with(compartment_id="ocid1.compartment..root", limit=1000)

    def test_list_subnets_with_vcn_filter(self, service, mock_factory):
        """AC-04: List subnets filters by VCN."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_resp.data = []
        mock_net.list_subnets.return_value = mock_resp

        service.list_subnets("cid1", vcn_id="ocid1.vcn..1")
        mock_net.list_subnets.assert_called_once_with(compartment_id="cid1", limit=1000, vcn_id="ocid1.vcn..1")

    def test_list_subnets_error_empty(self, service, mock_factory):
        """AC-07: Error handling returns empty list."""
        mock_net = mock_factory.get_client.return_value
        mock_net.list_subnets.side_effect = Exception("Timeout")
        assert service.list_subnets("cid1") == []

    # --- AC-05: oci_create_subnet creates subnet in VCN ---
    def test_create_subnet_success(self, service, mock_factory):
        """AC-05: Create subnet returns details."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_resp.data.to_dict.return_value = {"id": "ocid1.subnet..new", "cidr_block": "10.0.1.0/24"}
        mock_net.create_subnet.return_value = mock_resp

        with patch("mcp_service.tools.network.oci.core.models.CreateSubnetDetails"):
            result = service.create_subnet("cid1", "ocid1.vcn..1", "10.0.1.0/24", display_name="my-subnet")
        
        assert result["id"] == "ocid1.subnet..new"
        mock_net.create_subnet.assert_called_once()

    def test_create_subnet_default_name(self, service, mock_factory):
        """AC-05: Create subnet defaults name if not provided."""
        mock_net = mock_factory.get_client.return_value
        mock_resp = MagicMock()
        mock_resp.data.to_dict.return_value = {"id": "ocid1.subnet..new"}
        mock_net.create_subnet.return_value = mock_resp

        with patch("mcp_service.tools.network.oci.core.models.CreateSubnetDetails") as MockDetails:
            service.create_subnet("cid1", "ocid1.vcn..abcd1234", "10.0.2.0/24")
            MockDetails.assert_called_once()
            # Verify display_name was generated
            call_kwargs = MockDetails.call_args[1]
            assert call_kwargs["display_name"] == "subnet-1abcd1234" or "subnet-" in str(MockDetails.call_args)

    def test_create_subnet_error(self, service, mock_factory):
        """AC-07: Error handling returns None."""
        mock_net = mock_factory.get_client.return_value
        mock_net.create_subnet.side_effect = Exception("OverlappingCIDR")
        with patch("mcp_service.tools.network.oci.core.models.CreateSubnetDetails"):
            assert service.create_subnet("c1", "v1", "10.0.0.0/16") is None

    # --- AC-06: oci_list_gateways returns Internet, NAT, Service gateways ---
    def test_list_gateways_success(self, service, mock_factory):
        """AC-06: Lists all three gateway types."""
        mock_net = mock_factory.get_client.return_value
        
        igw_mock = MagicMock()
        igw_mock.to_dict.return_value = {"id": "igw-1"}
        nat_mock = MagicMock()
        nat_mock.to_dict.return_value = {"id": "nat-1"}
        sgw_mock = MagicMock()
        sgw_mock.to_dict.return_value = {"id": "sgw-1"}

        mock_net.list_internet_gateways.return_value = MagicMock(data=[igw_mock])
        mock_net.list_nat_gateways.return_value = MagicMock(data=[nat_mock])
        mock_net.list_service_gateways.return_value = MagicMock(data=[sgw_mock])

        result = service.list_gateways("cid1")
        assert len(result) == 3
        types = {g["gateway_type"] for g in result}
        assert types == {"internet", "nat", "service"}

    def test_list_gateways_with_vcn_filter(self, service, mock_factory):
        """AC-06: Gateways filtered by VCN."""
        mock_net = mock_factory.get_client.return_value
        mock_net.list_internet_gateways.return_value = MagicMock(data=[])
        mock_net.list_nat_gateways.return_value = MagicMock(data=[])
        mock_net.list_service_gateways.return_value = MagicMock(data=[])

        service.list_gateways("cid1", vcn_id="ocid1.vcn..1")
        call_args = mock_net.list_internet_gateways.call_args[1]
        assert call_args["vcn_id"] == "ocid1.vcn..1"

    def test_list_gateways_handles_individual_failures(self, service, mock_factory):
        """AC-07: Gateway listing handles individual failures gracefully."""
        mock_net = mock_factory.get_client.return_value
        mock_net.list_internet_gateways.side_effect = Exception("NoPerms")
        nat_mock = MagicMock()
        nat_mock.to_dict.return_value = {"id": "nat-1"}
        mock_net.list_nat_gateways.return_value = MagicMock(data=[nat_mock])
        mock_net.list_service_gateways.return_value = MagicMock(data=[])

        result = service.list_gateways("cid1")
        assert len(result) == 1
        assert result[0]["gateway_type"] == "nat"
