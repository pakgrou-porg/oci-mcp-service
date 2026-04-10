"""OCI Cloud Guard security findings management. MCP-3-001."""

import logging
from typing import Optional, List, Dict, Any

import oci
from ..oci.client_factory import OCIClientFactory

logger = logging.getLogger(__name__)

# AC-02: Valid resolver statuses for problem updates
VALID_RESOLVER_STATUSES = {"RESOLVED", "IGNORED", "DISMISSED"}
# Map user-friendly status names to OCI API values
STATUS_MAP = {
    "RESOLVED": "RESOLVED",
    "IGNORED": "DISMISSED",
    "DISMISSED": "DISMISSED",
}



class CloudGuardService:
    """OCI Cloud Guard security findings and targets management.
    
    Supports: list problems, update problem status, list targets.
    Satisfies: AC-01, AC-02, AC-03, AC-04
    """

    def __init__(self, client_factory: OCIClientFactory) -> None:
        self._factory = client_factory

    @property
    def _cloud_guard(self):
        # AC-01/AC-02/AC-03: CloudGuardClient from factory
        return self._factory.get_client("cloud_guard")

    # --- AC-01: List security problems with max_results ---
    # --- AC-04: Error handling returns empty list on failure ---
    def list_problems(
        self,
        compartment_id: str,
        max_results: int = 100,
    ) -> List[Dict[str, Any]]:
        """List Cloud Guard security problems for a compartment.
        
        Satisfies: AC-01, AC-04.
        """
        try:
            response = self._cloud_guard.list_problems(
                compartment_id=compartment_id,
                limit=max_results,
            )
            return [p.to_dict() for p in response.data]
        except Exception as e:
            logger.error("Failed to list Cloud Guard problems", exc_info=True)
            return []

    # --- AC-02: Update problem status (RESOLVED/IGNORED) ---
    # --- AC-04: Error handling returns False on failure ---
    def update_problem(
        self,
        problem_id: str,
        status: str,
        comment: Optional[str] = None,
    ) -> bool:
        """Update a Cloud Guard problem's resolution status.
        
        Satisfies: AC-02, AC-04.
        """
        # AC-02: Validate status before API call
        if status not in VALID_RESOLVER_STATUSES:
            logger.warning(f"Invalid resolver status: {status}. Must be one of {VALID_RESOLVER_STATUSES}")
            return False

        oci_status = STATUS_MAP.get(status, status)
        details = oci.cloud_guard.models.UpdateProblemStatusDetails(
            status=oci_status,
            comment=comment,
        )

        try:
            self._cloud_guard.update_problem(
                problem_id=problem_id,
                update_problem_details=details,
            )
            logger.info(f"Problem {problem_id} marked as {status}")
            return True
        except Exception as e:
            logger.error(f"Failed to update problem {problem_id}", exc_info=True)
            return False

    # --- AC-03: List Cloud Guard targets ---
    # --- AC-04: Error handling returns empty list on failure ---
    def list_targets(self, compartment_id: str) -> List[Dict[str, Any]]:
        """List Cloud Guard monitored targets for a compartment.
        
        Satisfies: AC-03, AC-04.
        """
        try:
            response = self._cloud_guard.list_targets(
                compartment_id=compartment_id,
            )
            return [t.to_dict() for t in response.data]
        except Exception as e:
            logger.error("Failed to list Cloud Guard targets", exc_info=True)
            return []
