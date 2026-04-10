"""Unit tests for OCI Compartment CRUD service. MCP-2-003."""

import pytest
from unittest.mock import MagicMock, patch, PropertyMock

from mcp_service.tools.compartments import CompartmentService


class TestCompartmentService:
    """Compartments CRUD operations tests. Satisfies: AC-01 through AC-10, ADR-008."""

    @pytest.fixture
    def mock_factory(self):
        factory = MagicMock()
        factory.get_client.return_value = MagicMock()
        return factory

    @pytest.fixture
    def service(self, mock_factory):
        return CompartmentService(mock_factory)

    # --- AC-01: list_compartments with lifecycle_state support ---
    def test_list_compartments_basic(self, service, mock_factory):
        """AC-01: List compartments returns filtered list."""
        mock_identity = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data = [
            MagicMock(id="ocid1.compartment..1", name="dev", lifecycle_state="ACTIVE"),
            MagicMock(id="ocid1.compartment..2", name="prod", lifecycle_state="ACTIVE"),
        ]
        for c in mock_response.data:
            c.to_dict.return_value = {"id": c.id, "name": c.name, "lifecycle_state": c.lifecycle_state}

        mock_identity.list_compartments.return_value = mock_response

        result = service.list_compartments("ocid1.compartment..root")
        assert len(result) == 2
        mock_identity.list_compartments.assert_called_once()

    def test_list_compartments_with_lifecycle_state(self, service, mock_factory):
        """AC-01: List compartments with lifecycle_state filter."""
        mock_identity = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data = [
            MagicMock(id="ocid1.compartment..3", name="deleted-comp", lifecycle_state="DELETED"),
        ]
        for c in mock_response.data:
            c.to_dict.return_value = {"id": c.id, "name": c.name, "lifecycle_state": c.lifecycle_state}
        mock_identity.list_compartments.return_value = mock_response

        result = service.list_compartments("ocid1.compartment..root", lifecycle_state="DELETED")
        assert len(result) == 1
        assert result[0]["lifecycle_state"] == "DELETED"

    def test_list_compartments_returns_empty_on_error(self, service, mock_factory):
        """AC-09: Error handling returns empty list on failure."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.list_compartments.side_effect = Exception("OCI API Error")

        result = service.list_compartments("ocid1.compartment..root")
        assert result == []

    def test_list_compartments_include_subcompartments(self, service, mock_factory):
        mock_identity = mock_factory.get_client.return_value

        def side_effect(*args, **kwargs):
            comp_id = kwargs.get("compartment_id", args[0] if args else None)
            mock_resp = MagicMock()
            if comp_id == "ocid1.compartment..root":
                child = MagicMock()
                child.id = "ocid1.compartment..child"
                child.name = "child"
                child.lifecycle_state = "ACTIVE"
                child.to_dict.return_value = {"id": child.id, "name": child.name, "lifecycle_state": child.lifecycle_state}
                mock_resp.data = [child]
            elif comp_id == "ocid1.compartment..child":
                gc = MagicMock()
                gc.id = "ocid1.compartment..grandchild"
                gc.name = "grandchild"
                gc.lifecycle_state = "ACTIVE"
                gc.to_dict.return_value = {"id": gc.id, "name": gc.name, "lifecycle_state": gc.lifecycle_state}
                mock_resp.data = [gc]
            else:
                mock_resp.data = []
            return mock_resp

        mock_identity.list_compartments.side_effect = side_effect

        result = service.list_compartments("ocid1.compartment..root", include_subcompartments=True)
        assert len(result) == 2
        assert result[0]["id"] == "ocid1.compartment..child"
        assert result[1]["_parent_id"] == "ocid1.compartment..child"
        assert result[1]["id"] == "ocid1.compartment..grandchild"

    # --- AC-02: get_compartment ---
    def test_get_compartment(self, service, mock_factory):
        """AC-02: Get compartment details by OCID."""
        mock_identity = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..1",
            "name": "dev",
            "lifecycle_state": "ACTIVE",
        }
        mock_identity.get_compartment.return_value = mock_response

        result = service.get_compartment("ocid1.compartment..1")
        assert result["name"] == "dev"

    def test_get_compartment_returns_none_on_error(self, service, mock_factory):
        """AC-09: Error handling returns None on failure."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.get_compartment.side_effect = Exception("Not Found")

        result = service.get_compartment("ocid1.compartment..missing")
        assert result is None

    # --- AC-03: create_compartment ---
    def test_create_compartment(self, service, mock_factory):
        """AC-03: Create new compartment and returns details."""
        mock_identity = mock_factory.get_client.return_value
        mock_response = MagicMock()
        mock_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..new",
            "name": "test-comp",
            "lifecycle_state": "CREATING",
        }
        mock_response.data.lifecycle_details = "Creating compartment"
        mock_identity.create_compartment.return_value = mock_response

        result = service.create_compartment("parent_id", "test-comp", "Test compartment")
        assert result["name"] == "test-comp"
        assert "_lifecycle_details" in result

    def test_create_compartment_returns_none_on_error(self, service, mock_factory):
        """AC-09: Error handling returns None on failure."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.create_compartment.side_effect = Exception("Already Exists")

        result = service.create_compartment("parent_id", "duplicate", "Dup")
        assert result is None

    # --- AC-04: update_compartment ---
    def test_update_compartment(self, service, mock_factory):
        """AC-04: Update compartment name and/or description."""
        mock_identity = mock_factory.get_client.return_value

        # Setup get_compartment
        mock_get_response = MagicMock()
        mock_get_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..1",
            "name": "old-name",
            "description": "old desc",
            "lifecycle_state": "ACTIVE",
        }
        mock_identity.get_compartment.return_value = mock_get_response

        # Setup update_compartment
        mock_update_response = MagicMock()
        mock_update_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..1",
            "name": "new-name",
            "description": "new desc",
            "lifecycle_state": "ACTIVE",
        }
        mock_identity.update_compartment.return_value = mock_update_response

        result = service.update_compartment("ocid1.compartment..1", name="new-name", description="new desc")
        assert result["name"] == "new-name"
        assert result["description"] == "new desc"

    def test_update_compartment_partial_update(self, service, mock_factory):
        """AC-04: Update only name, keep description."""
        mock_identity = mock_factory.get_client.return_value
        mock_get_response = MagicMock()
        mock_get_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..1",
            "name": "old-name",
            "description": "keep this",
            "lifecycle_state": "ACTIVE",
        }
        mock_identity.get_compartment.return_value = mock_get_response
        mock_update_response = MagicMock()
        mock_update_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..1",
            "name": "new-name",
            "description": "keep this",
            "lifecycle_state": "ACTIVE",
        }
        mock_identity.update_compartment.return_value = mock_update_response

        result = service.update_compartment("ocid1.compartment..1", name="new-name")
        assert result["name"] == "new-name"

    def test_update_compartment_missing_returns_none(self, service, mock_factory):
        """AC-09: Update missing compartment returns None."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.get_compartment.return_value = None

        result = service.update_compartment("ocid1.compartment..missing", name="new")
        assert result is None

    # --- AC-05: delete_compartment ---
    def test_delete_compartment(self, service, mock_factory):
        """AC-05: Delete compartment (soft delete)."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.delete_compartment.return_value = MagicMock()

        result = service.delete_compartment("ocid1.compartment..1")
        assert result is True

    def test_delete_compartment_on_error_returns_false(self, service, mock_factory):
        """AC-09: Error handling returns False on failure."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.delete_compartment.side_effect = Exception("HasResources")

        result = service.delete_compartment("ocid1.compartment..1")
        assert result is False

    # --- AC-06: recover_compartment ---
    def test_recover_compartment(self, service, mock_factory):
        """AC-06: Recover deleted compartment within 15 days."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.recover_compartment.return_value = MagicMock()

        result = service.recover_compartment("ocid1.compartment..deleted")
        assert result is True

    def test_recover_compartment_on_error_returns_false(self, service, mock_factory):
        """AC-09: Error handling returns False on failure."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.recover_compartment.side_effect = Exception("OutsideWindow")

        result = service.recover_compartment("ocid1.compartment..old-deleted")
        assert result is False

    # --- AC-07: get_compartment_tree ---
    def test_get_compartment_tree(self, service, mock_factory):
        """AC-07: Returns full nested hierarchy."""
        mock_identity = mock_factory.get_client.return_value

        mock_get_response = MagicMock()
        mock_get_response.data.to_dict.return_value = {
            "id": "ocid1.compartment..root",
            "name": "root",
            "lifecycle_state": "ACTIVE",
        }
        mock_identity.get_compartment.return_value = mock_get_response

        def side_effect(*args, **kwargs):
            comp_id = kwargs.get("compartment_id", args[0] if args else None)
            mock_response = MagicMock()
            if comp_id == "ocid1.compartment..root":
                mock_response.data = [
                    MagicMock(id="ocid1.compartment..child1", name="child1", lifecycle_state="ACTIVE")
                ]
            else:
                mock_response.data = []
            for c in mock_response.data:
                c.to_dict.return_value = {"id": c.id, "name": c.name, "lifecycle_state": c.lifecycle_state}
            return mock_response

        mock_identity.list_compartments.side_effect = side_effect

        result = service.get_compartment_tree("ocid1.compartment..root")
        assert result["name"] == "root"
        assert "_children" in result
        assert len(result["_children"]) == 1

    def test_get_compartment_tree_empty_on_missing_root(self, service, mock_factory):
        """AC-09: Returns empty dict for missing root."""
        mock_identity = mock_factory.get_client.return_value
        mock_identity.get_compartment.return_value = None

        result = service.get_compartment_tree("ocid1.compartment..missing")
        assert result == {}

    # --- Tool wrapper safety gates (AC-05 confirm flag) ---
    def test_delete_requires_confirm_in_tool(self):
        """AC-05: MCP tool wrapper enforces confirm_deletion=True."""
        from mcp_service.tools import register_compartment_tools
        from fastmcp import FastMCP
        mock_mcp = MagicMock(spec=FastMCP)
        tools_registered = []

        def capture_tool(f):
            tools_registered.append(f)
            return f
        mock_mcp.tool.return_value = capture_tool

        mock_factory = MagicMock()
        mock_factory.get_client.return_value = MagicMock()

        register_compartment_tools(mock_mcp, mock_factory)

        # Find the delete tool
        delete_tool = next(f for f in tools_registered if f.__name__ == "oci_delete_compartment")

        with pytest.raises(ValueError, match="Must set confirm_deletion=True"):
            delete_tool("comp_id", confirm_deletion=False)

        # Should succeed with confirm
        result = delete_tool("comp_id", confirm_deletion=True)
        assert result is True
