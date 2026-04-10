"""OCI Network management tools. ADR-001, ADR-002."""

import logging
from typing import Optional, List, Dict, Any

import oci
from ..oci.client_factory import OCIClientFactory

logger = logging.getLogger(__name__)

class NetworkService:
    """OCI Network (VCN, Subnet, Gateway) management."""

    def __init__(self, client_factory: OCIClientFactory) -> None:
        # ADR-008: Type hints enforced
        self._factory = client_factory

    @property
    # AC-01 through AC-07: Core network client access
    def _network(self):
        return self._factory.get_client("network")

    # --- AC-01: VCN Management ---
    def list_vcns(
        self,
        compartment_id: str,
        display_name: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """List VCNs in a compartment. Satisfies: AC-01, AC-07."""
        kwargs: Dict[str, Any] = {"compartment_id": compartment_id, "limit": limit}
        # AC-01: Support display_name filtering
        if display_name:
            kwargs["display_name"] = display_name

        try:
            response = self._network.list_vcns(**kwargs)
            return [v.to_dict() for v in response.data]
        except Exception as e:
            logger.error(f"Failed to list VCNs in {compartment_id}", exc_info=True)
            return []

    def create_vcn(
        self,
        compartment_id: str,
        cidr_blocks: List[str],
        display_name: str,
        dns_label: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a new VCN. Satisfies: AC-02, AC-07."""
        try:
            details = oci.core.models.CreateVcnDetails(
                compartment_id=compartment_id,
                cidr_blocks=cidr_blocks,
                display_name=display_name,
                dns_label=dns_label,
            )
            response = self._network.create_vcn(create_vcn_details=details)
            return response.data.to_dict()
        except Exception as e:
            logger.error("Failed to create VCN", exc_info=True)
            return None

    def delete_vcn(self, vcn_id: str, confirm: bool = False) -> bool:
        """Delete VCN. Requires confirm=True. Satisfies: AC-03, AC-07."""
        # AC-03: Safety gate — must explicitly confirm deletion
        if not confirm:
            raise ValueError("Must set confirm=True to delete VCN")
        try:
            self._network.delete_vcn(vcn_id=vcn_id)
            return True
        except Exception as e:
            logger.error(f"Failed to delete VCN {vcn_id}", exc_info=True)
            return False

    # --- AC-04: Subnet Management ---
    def list_subnets(
        self,
        compartment_id: str,
        vcn_id: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """List subnets. Optionally filter by VCN. Satisfies: AC-04, AC-07."""
        kwargs: Dict[str, Any] = {"compartment_id": compartment_id, "limit": limit}
        if vcn_id:
            kwargs["vcn_id"] = vcn_id
        try:
            response = self._network.list_subnets(**kwargs)
            return [s.to_dict() for s in response.data]
        except Exception as e:
            logger.error("Failed to list subnets", exc_info=True)
            return []

    def create_subnet(
        self,
        compartment_id: str,
        vcn_id: str,
        cidr_block: str,
        availability_domain: Optional[str] = None,
        display_name: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a new subnet. Satisfies: AC-05, AC-07."""
        try:
            details = oci.core.models.CreateSubnetDetails(
                compartment_id=compartment_id,
                vcn_id=vcn_id,
                cidr_block=cidr_block,
                availability_domain=availability_domain,
                display_name=display_name or f"subnet-{vcn_id[-8:]}",
            )
            response = self._network.create_subnet(create_subnet_details=details)
            return response.data.to_dict()
        except Exception as e:
            logger.error("Failed to create subnet", exc_info=True)
            return None

    # --- AC-06: Gateway Management ---
    def list_gateways(
        self,
        compartment_id: str,
        vcn_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """List all gateways (Internet, NAT, Service). Satisfies: AC-06, AC-07."""
        gateways: List[Dict[str, Any]] = []
        for gw_type, list_fn in [
            ("internet", "list_internet_gateways"),
            ("nat", "list_nat_gateways"),
            ("service", "list_service_gateways"),
        ]:
            kwargs: Dict[str, Any] = {"compartment_id": compartment_id}
            if vcn_id:
                kwargs["vcn_id"] = vcn_id
            try:
                response = getattr(self._network, list_fn)(**kwargs)
                for gw in response.data:
                    gw_dict = gw.to_dict()
                    gw_dict["gateway_type"] = gw_type
                    gateways.append(gw_dict)
            except Exception:
                # AC-07: Handle individual gateway type failures gracefully
                pass
        return gateways
