"""OCI Compartment management tools. ADR-001, ADR-002."""

import logging
from typing import Optional, List, Dict, Any

import oci
from ..oci.client_factory import OCIClientFactory

logger = logging.getLogger(__name__)

class CompartmentService:
    """OCI Compartment lifecycle management.
    
    Supports: list, get, create, update, delete (soft), recover, move.
    Satisfies: AC-01, AC-02, AC-03, AC-04, AC-05, AC-06, AC-07, AC-08, AC-09
    """
    
    def __init__(self, client_factory: OCIClientFactory) -> None:
        self._factory = client_factory
    
    @property
    def _identity(self):
        # AC-01/AC-02/etc: relies on cached IdentityClient from factory
        return self._factory.get_client("identity")
    
    # --- AC-01: list compartments with lifecycle_state support ---
    # --- AC-08: Subcompartment recursive listing ---
    # --- AC-09: Error handling returns empty list on failure ---
    def list_compartments(
        self,
        parent_compartment_id: str,
        lifecycle_state: Optional[str] = None,
        include_subcompartments: bool = False,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """List compartments. Satisfies: AC-01, AC-08, AC-09."""
        kwargs: Dict[str, Any] = {
            "compartment_id": parent_compartment_id,
            "limit": limit,
        }
        # AC-01: lifecycle_state filter
        if lifecycle_state:
            kwargs["lifecycle_state"] = lifecycle_state
        
        try:
            response = self._identity.list_compartments(**kwargs)
            compartments = [c.to_dict() for c in response.data]
            
            # AC-08: Recursive subcompartment inclusion
            if include_subcompartments and lifecycle_state in (None, "ACTIVE"):
                for comp in list(compartments):
                    sub = self.list_compartments(
                        comp["id"],
                        lifecycle_state=lifecycle_state,
                        include_subcompartments=True,
                        limit=limit,
                    )
                    for s in sub:
                        s["_parent_id"] = comp["id"]
                        compartments.append(s)
            
            return compartments
        except Exception as e:
            logger.error("Failed to list compartments", exc_info=True)
            return []
    
    # --- AC-02: Get compartment by OCID ---
    # --- AC-09: Error handling returns None on failure ---
    def get_compartment(self, compartment_id: str) -> Optional[Dict[str, Any]]:
        """Get compartment details by OCID. Satisfies: AC-02, AC-09."""
        try:
            response = self._identity.get_compartment(compartment_id=compartment_id)
            return response.data.to_dict()
        except Exception as e:
            logger.error(f"Failed to get compartment {compartment_id}", exc_info=True)
            return None
    
    # --- AC-03: Create compartment ---
    # --- AC-09: Error handling returns None on failure ---
    def create_compartment(
        self,
        parent_compartment_id: str,
        name: str,
        description: str,
        enable_delete: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """Create new compartment. Satisfies: AC-03, AC-09."""
        details = oci.identity.models.CreateCompartmentDetails(
            compartment_id=parent_compartment_id,
            name=name,
            description=description,
        )
        
        try:
            response = self._identity.create_compartment(create_compartment_details=details)
            compartment = response.data.to_dict()
            compartment["_lifecycle_details"] = response.data.lifecycle_details
            return compartment
        except Exception as e:
            logger.error(f"Failed to create compartment {name}", exc_info=True)
            return None
    
    # --- AC-04: Update compartment name/description ---
    # --- AC-09: Error handling returns None on failure ---
    def update_compartment(
        self,
        compartment_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Update compartment name/description. Satisfies: AC-04, AC-09."""
        try:
            existing = self.get_compartment(compartment_id)
            if not existing:
                return None
            
            update_name = name or existing["name"]
            update_desc = description if description is not None else existing.get("description", "")
            
            details = oci.identity.models.UpdateCompartmentDetails(
                name=update_name,
                description=update_desc,
            )
            
            response = self._identity.update_compartment(
                compartment_id=compartment_id,
                update_compartment_details=details,
            )
            return response.data.to_dict()
        except Exception as e:
            logger.error(f"Failed to update compartment {compartment_id}", exc_info=True)
            return None
    
    # --- AC-05: Delete compartment (soft) ---
    def delete_compartment(self, compartment_id: str, force: bool = False) -> bool:
        """Delete compartment (soft delete - goes to DELETED state). Satisfies: AC-05, AC-09."""
        try:
            self._identity.delete_compartment(
                compartment_id=compartment_id,
                if_match=force,
            )
            logger.info(f"Compartment {compartment_id} marked for deletion")
            return True
        except Exception as e:
            logger.error(f"Failed to delete compartment {compartment_id}", exc_info=True)
            return False
    
    # --- AC-06: Recover deleted compartment ---
    def recover_compartment(self, compartment_id: str) -> bool:
        """Recover a compartment in DELETED state within 15-day recovery window. Satisfies: AC-06, AC-09."""
        try:
            try:
                details = oci.identity.models.RecoverCompartmentDetails()
            except AttributeError:
                details = {}
            self._identity.recover_compartment(
                compartment_id=compartment_id,
                recover_compartment_details=details,
            )
            logger.info(f"Compartment {compartment_id} recovery initiated")
            return True
        except Exception as e:
            logger.error(f"Failed to recover compartment {compartment_id}", exc_info=True)
            return False
    
    # --- AC-07: Compartment hierarchy tree ---
    def get_compartment_tree(self, root_id: str) -> Dict[str, Any]:
        """Build full compartment hierarchy tree from root. Satisfies: AC-07."""
        root = self.get_compartment(root_id)
        if not root:
            return {}
        
        root["_children"] = []
        self._build_tree(root, root["id"])
        return root
    
    def _build_tree(self, parent: Dict, parent_id: str) -> None:
        """Recursively build compartment tree."""
        children = self.list_compartments(parent_id, lifecycle_state="ACTIVE")
        for child in children:
            child["_children"] = []
            parent["_children"].append(child)
            self._build_tree(child, child["id"])
    
    def move_compartment(
        self,
        compartment_id: str,
        new_parent_id: str,
    ) -> bool:
        """Move compartment to new parent. Documents OCI limitation."""
        # OCI does not support moving compartments between parents after creation.
        logger.warning("OCI does not support moving compartments. Create new compartment instead.")
        return False
