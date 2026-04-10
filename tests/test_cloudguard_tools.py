"""Cloud Guard tool tests. MCP-3-001."""

import unittest
from unittest.mock import MagicMock, patch, PropertyMock

from mcp_service.tools.cloud_guard import CloudGuardService
from mcp_service.oci.client_factory import OCIClientFactory


class TestCloudGuardService(unittest.TestCase):
    """Unit tests for CloudGuardService."""

    def setUp(self):
        """Create mocked factory and service."""
        self.factory = MagicMock(spec=OCIClientFactory)
        self.service = CloudGuardService(self.factory)
        self.mock_cg_client = MagicMock()
        self.factory.get_client.return_value = self.mock_cg_client

    # --- list_problems tests ---

    def test_list_problems_returns_findings(self):
        """AC-01: list_problems returns security findings."""
        mock_problem = MagicMock()
        mock_problem.to_dict.return_value = {"id": "prob-1", "name": "Open Port 22"}
        self.mock_cg_client.list_problems.return_value = MagicMock(
            data=[mock_problem]
        )
        results = self.service.list_problems("comp-1")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "prob-1")
        self.factory.get_client.assert_called_once_with("cloud_guard")
        self.mock_cg_client.list_problems.assert_called_once_with(
            compartment_id="comp-1", limit=100
        )

    def test_list_problems_custom_limit(self):
        """AC-01: list_problems respects max_results parameter."""
        self.mock_cg_client.list_problems.return_value = MagicMock(data=[])
        self.service.list_problems("comp-1", max_results=50)
        self.mock_cg_client.list_problems.assert_called_once_with(
            compartment_id="comp-1", limit=50
        )

    def test_list_problems_empty_response(self):
        """AC-01: list_problems returns empty list when no findings."""
        self.mock_cg_client.list_problems.return_value = MagicMock(data=[])
        results = self.service.list_problems("comp-1")
        self.assertEqual(results, [])

    def test_list_problems_returns_empty_on_exception(self):
        """AC-04: list_problems returns empty list on failure."""
        self.mock_cg_client.list_problems.side_effect = Exception("API error")
        results = self.service.list_problems("comp-1")
        self.assertEqual(results, [])

    # --- update_problem tests ---

    def test_update_problem_resolved(self):
        """AC-02: update_problem sets status to RESOLVED."""
        self.mock_cg_client.update_problem.return_value = MagicMock()
        result = self.service.update_problem("prob-1", "RESOLVED", comment="Fixed")
        self.assertTrue(result)
        self.mock_cg_client.update_problem.assert_called_once()
        call_kwargs = self.mock_cg_client.update_problem.call_args
        self.assertEqual(call_kwargs[1]["problem_id"], "prob-1")
        update_details = call_kwargs[1]["update_problem_details"]
        self.assertEqual(update_details.status, "RESOLVED")
        self.assertEqual(update_details.comment, "Fixed")

    def test_update_problem_ignored(self):
        """AC-02: update_problem sets status to IGNORED."""
        self.mock_cg_client.update_problem.return_value = MagicMock()
        result = self.service.update_problem("prob-2", "IGNORED")
        self.assertTrue(result)
        call_kwargs = self.mock_cg_client.update_problem.call_args
        update_details = call_kwargs[1]["update_problem_details"]
        self.assertEqual(update_details.status, "DISMISSED")  # OCI API value for IGNORED
        self.assertIsNone(update_details.comment)

    def test_update_problem_invalid_status_returns_false(self):
        """AC-02: update_problem returns False for invalid status."""
        result = self.service.update_problem("prob-1", "INVALID_STATUS")
        self.assertFalse(result)
        self.mock_cg_client.update_problem.assert_not_called()

    def test_update_problem_returns_false_on_exception(self):
        """AC-04: update_problem returns False on failure."""
        self.mock_cg_client.update_problem.side_effect = Exception("API error")
        result = self.service.update_problem("prob-1", "RESOLVED")
        self.assertFalse(result)

    def test_update_problem_without_comment(self):
        """AC-02: update_problem works without comment."""
        self.mock_cg_client.update_problem.return_value = MagicMock()
        result = self.service.update_problem("prob-3", "RESOLVED")
        self.assertTrue(result)
        call_kwargs = self.mock_cg_client.update_problem.call_args
        update_details = call_kwargs[1]["update_problem_details"]
        self.assertIsNone(update_details.comment)

    # --- list_targets tests ---

    def test_list_targets_returns_targets(self):
        """AC-03: list_targets returns monitored targets."""
        mock_target = MagicMock()
        mock_target.to_dict.return_value = {"id": "target-1", "name": "Prod Compartment"}
        self.mock_cg_client.list_targets.return_value = MagicMock(
            data=[mock_target]
        )
        results = self.service.list_targets("comp-1")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "target-1")
        self.mock_cg_client.list_targets.assert_called_once_with(
            compartment_id="comp-1"
        )

    def test_list_targets_empty_response(self):
        """AC-03: list_targets returns empty list when no targets."""
        self.mock_cg_client.list_targets.return_value = MagicMock(data=[])
        results = self.service.list_targets("comp-1")
        self.assertEqual(results, [])

    def test_list_targets_returns_empty_on_exception(self):
        """AC-04: list_targets returns empty list on failure."""
        self.mock_cg_client.list_targets.side_effect = Exception("API error")
        results = self.service.list_targets("comp-1")
        self.assertEqual(results, [])

    # --- Integration / Edge cases ---

    def test_service_uses_cloud_guard_client(self):
        """Verify service requests cloud_guard client from factory."""
        self.service.list_problems("comp-1")
        self.factory.get_client.assert_called_once_with("cloud_guard")

    def test_list_problems_compartment_id_passed(self):
        """AC-01: compartment_id is correctly forwarded."""
        self.mock_cg_client.list_problems.return_value = MagicMock(data=[])
        self.service.list_problems("ocid1.compartment.oc1..abc123")
        call_kwargs = self.mock_cg_client.list_problems.call_args
        self.assertEqual(call_kwargs[1]["compartment_id"], "ocid1.compartment.oc1..abc123")

    def test_update_problem_comment_none_by_default(self):
        """AC-02: comment defaults to None when not provided."""
        self.mock_cg_client.update_problem.return_value = MagicMock()
        self.service.update_problem("prob-1", "RESOLVED")
        call_kwargs = self.mock_cg_client.update_problem.call_args
        update_details = call_kwargs[1]["update_problem_details"]
        self.assertIsNone(update_details.comment)


if __name__ == "__main__":
    unittest.main()
