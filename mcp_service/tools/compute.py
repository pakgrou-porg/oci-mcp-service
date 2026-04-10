"""OCI Compute Instance management tools. ADR-001, ADR-002."""

import time
import logging
from typing import Optional, List, Dict, Any

import oci
from ..oci.client_factory import OCIClientFactory

logger = logging.getLogger(__name__)

class ComputeService:
    """OCI Compute Instance lifecycle management.
    
    Supports: list, get, launch, terminate, start, stop, reboot, reset, softreset.
    """
    
    def __init__(self, client_factory: OCIClientFactory) -> None:
        self._factory = client_factory
    
    @property
    def _compute(self):
        return self._factory.get_client("compute")
    
    # --- AC-01: List instances with lifecycle_state support ---
    def list_instances(
        self,
        compartment_id: str,
        lifecycle_state: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """List compute instances in a compartment.
        
        LIFECYCLE_STATE: RUNNING, STARTING, STOPPING, STOPPED, CREATING, TERMINATING, TERMINATED, MOVING.
        """
        kwargs: Dict[str, Any] = {
            "compartment_id": compartment_id,
            "limit": min(limit, 1000),
        }
        if lifecycle_state:
            kwargs["lifecycle_state"] = lifecycle_state
        
        try:
            response = self._compute.list_instances(**kwargs)
            return [i.to_dict() for i in response.data]
        except Exception as e:
            logger.error(f"Failed to list instances in {compartment_id}", exc_info=True)
            return []
    
    # --- AC-02: Get instance by OCID ---
    def get_instance(self, instance_id: str) -> Optional[Dict[str, Any]]:
        """Get instance details by OCID."""
        try:
            response = self._compute.get_instance(instance_id=instance_id)
            return response.data.to_dict()
        except Exception as e:
            logger.error(f"Failed to get instance {instance_id}", exc_info=True)
            return None
    
    # --- AC-03: Launch instance ---
    def launch_instance(
        self,
        compartment_id: str,
        availability_domain: str,
        shape: str = "VM.Standard.E4.Flex",
        shape_config: Optional[Dict[str, int]] = None,
        source_details: Optional[Dict[str, Any]] = None,
        display_name: Optional[str] = None,
        subnet_id: Optional[str] = None,
        ssh_key: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Launch a new compute instance."""
        try:
            launch_details = oci.core.models.LaunchInstanceDetails(
                compartment_id=compartment_id,
                availability_domain=availability_domain,
                shape=shape,
                display_name=display_name or f"oci-mcp-{int(time.time())}",
            )
            
            if shape_config:
                launch_details.shape_config = oci.core.models.LaunchInstanceShapeConfigDetails(
                    ocpus=shape_config.get("ocpus", 1),
                    memory_in_gbs=shape_config.get("memory_in_gbs", 4),
                )
            
            if source_details:
                launch_details.source_details = oci.core.models.InstanceSourceViaImageDetails(
                    source_type="image",
                    image_id=source_details.get("image_id"),
                )
            
            if ssh_key:
                launch_details.metadata = {"ssh_authorized_keys": ssh_key}
            
            if metadata:
                launch_details.metadata = launch_details.metadata or {}
                launch_details.metadata.update(metadata)
            
            response = self._compute.launch_instance(launch_instance_details=launch_details)
            return response.data.to_dict()
        except Exception as e:
            logger.error("Failed to launch instance", exc_info=True)
            return None
    
    # --- AC-04: Terminate instance ---
    def terminate_instance(self, instance_id: str, preserve_boot_volume: bool = False) -> bool:
        """Terminate instance. Sets state to TERMINATING."""
        try:
            self._compute.terminate_instance(
                instance_id=instance_id,
                preserve_boot_volume=preserve_boot_volume,
            )
            logger.info(f"Instance {instance_id} termination initiated")
            return True
        except Exception as e:
            logger.error(f"Failed to terminate instance {instance_id}", exc_info=True)
            return False
    
    # --- AC-05/AC-06/AC-07: Instance actions ---
    def instance_action(
        self,
        instance_id: str,
        action: str,
    ) -> bool:
        """Perform action on instance (START, STOP, SOFTSTOP, RESET, SOFTRESET)."""
        valid_actions = {"START", "STOP", "SOFTSTOP", "RESET", "SOFTRESET"}
        if action not in valid_actions:
            logger.error(f"Invalid action: {action}")
            return False
        
        try:
            self._compute.instance_action(instance_id=instance_id, action=action)
            logger.info(f"Instance {instance_id} action: {action}")
            return True
        except Exception as e:
            logger.error(f"Failed to {action.lower()} instance {instance_id}", exc_info=True)
            return False
