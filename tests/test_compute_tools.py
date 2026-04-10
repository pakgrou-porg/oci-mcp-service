"""Unit tests for OCI Compute Instance service. MCP-2-004."""

import pytest
from unittest.mock import MagicMock, patch

from mcp_service.tools.compute import ComputeService


class TestComputeService:
    """Compute CRUD operations tests. Satisfies: AC-01 through AC-07, ADR-008."""

    @pytest.fixture
    def mock_factory(self):
        factory = MagicMock()
        factory.get_client.return_value = MagicMock()
        return factory

    @pytest.fixture
    def service(self, mock_factory):
        return ComputeService(mock_factory)

    # --- AC-01: list_instances with lifecycle_state support ---
    def test_list_instances_basic(self, service, mock_factory):
        """AC-01: List instances returns filtered list."""
        mock_compute = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data = [
            MagicMock(id="ocid1.instance..1", display_name="dev-vm", lifecycle_state="RUNNING"),
            MagicMock(id="ocid1.instance..2", display_name="prod-vm", lifecycle_state="STOPPED"),
        ]
        for i in mock_response.data:
            i.to_dict.return_value = {"id": i.id, "display_name": i.display_name, "lifecycle_state": i.lifecycle_state}

        mock_compute.list_instances.return_value = mock_response

        result = service.list_instances("ocid1.compartment..root")
        assert len(result) == 2
        mock_compute.list_instances.assert_called_once()

    def test_list_instances_with_lifecycle_state(self, service, mock_factory):
        """AC-01: List instances with lifecycle_state filter."""
        mock_compute = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data = [
            MagicMock(id="ocid1.instance..3", display_name="error-vm", lifecycle_state="TERMINATED"),
        ]
        for i in mock_response.data:
            i.to_dict.return_value = {"id": i.id, "display_name": i.display_name, "lifecycle_state": i.lifecycle_state}
        mock_compute.list_instances.return_value = mock_response

        result = service.list_instances("ocid1.compartment..root", lifecycle_state="TERMINATED")
        assert len(result) == 1
        assert result[0]["lifecycle_state"] == "TERMINATED"

    def test_list_instances_returns_empty_on_error(self, service, mock_factory):
        """AC-09 equivalent: Error handling returns empty list on failure."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.list_instances.side_effect = Exception("OCI API Error")

        result = service.list_instances("ocid1.compartment..root")
        assert result == []

    # --- AC-02: get_instance ---
    def test_get_instance(self, service, mock_factory):
        """AC-02: Get instance details by OCID."""
        mock_compute = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data.to_dict.return_value = {
            "id": "ocid1.instance..1",
            "display_name": "test-vm",
            "lifecycle_state": "RUNNING",
        }
        mock_compute.get_instance.return_value = mock_response

        result = service.get_instance("ocid1.instance..1")
        assert result["display_name"] == "test-vm"

    def test_get_instance_returns_none_on_error(self, service, mock_factory):
        """AC-09 equivalent: Error handling returns None on failure."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.get_instance.side_effect = Exception("Not Found")

        result = service.get_instance("ocid1.instance..missing")
        assert result is None

    # --- AC-03: launch_instance ---
    def test_launch_instance(self, service, mock_factory):
        """AC-03: Launch new instance and returns details."""
        mock_compute = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data.to_dict.return_value = {
            "id": "ocid1.instance..new",
            "display_name": "oci-mcp-12345",
            "lifecycle_state": "STARTING",
        }
        mock_compute.launch_instance.return_value = mock_response

        result = service.launch_instance(
            "parent_id", "gruJ-CA-TOR-1-AD-1",
            "VM.Standard.E4.Flex", display_name="test-vm",
        )
        assert result["lifecycle_state"] == "STARTING"

    def test_launch_instance_returns_none_on_error(self, service, mock_factory):
        """AC-09 equivalent: Error handling returns None on failure."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.launch_instance.side_effect = Exception("LimitExceeded")

        result = service.launch_instance("parent_id", "AD")
        assert result is None

    # --- AC-04: terminate_instance ---
    def test_terminate_instance(self, service, mock_factory):
        """AC-04: Terminate instance."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.terminate_instance.return_value = MagicMock()

        result = service.terminate_instance("ocid1.instance..1")
        assert result is True

    def test_terminate_instance_on_error_returns_false(self, service, mock_factory):
        """AC-09 equivalent: Error handling returns False on failure."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.terminate_instance.side_effect = Exception("ResourceConflict")

        result = service.terminate_instance("ocid1.instance..1")
        assert result is False

    # --- AC-05: start_instance ---
    def test_instance_action_start(self, service, mock_factory):
        """AC-05: Start stopped instance."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.instance_action.return_value = MagicMock()

        result = service.instance_action("ocid1.instance..1", "START")
        assert result is True

    # --- AC-06: stop_instance ---
    def test_instance_action_stop(self, service, mock_factory):
        """AC-06: Stop instance."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.instance_action.return_value = MagicMock()

        result = service.instance_action("ocid1.instance..1", "SOFTSTOP")
        assert result is True

    def test_instance_action_invalid(self, service, mock_factory):
        """Error handling: Invalid action returns False."""
        result = service.instance_action("ocid1.instance..1", "BLASTOFF")
        assert result is False

    # --- AC-07: reboot_instance ---
    def test_instance_action_reset(self, service, mock_factory):
        """AC-07: Reset instance."""
        mock_compute = mock_factory.get_client.return_value
        mock_compute.instance_action.return_value = MagicMock()

        result = service.instance_action("ocid1.instance..1", "RESET")
        assert result is True

    # --- Tool wrapper safety gates (AC-04 confirm flag) ---
    def test_terminate_requires_confirm_in_tool(self):
        """AC-04: MCP tool wrapper enforces confirm_termination=True."""
        from mcp_service.tools import register_compute_tools
        from fastmcp import FastMCP
        mock_mcp = MagicMock(spec=FastMCP)
        tools_registered = []

        def capture_tool(f):
            tools_registered.append(f)
            return f
        mock_mcp.tool.return_value = capture_tool

        mock_factory = MagicMock()
        mock_factory.get_client.return_value = MagicMock()

        register_compute_tools(mock_mcp, mock_factory)

        # Find the terminate tool
        terminate_tool = next(f for f in tools_registered if f.__name__ == "oci_terminate_instance")

        with pytest.raises(ValueError, match="Must set confirm_termination=True"):
            terminate_tool("instance_id", confirm_termination=False)

        # Should succeed with confirm
        result = terminate_tool("instance_id", confirm_termination=True)
        assert result is True
