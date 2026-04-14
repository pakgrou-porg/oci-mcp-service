"""mcp_service.tools package — MCP-2-003."""

from fastmcp import FastMCP
from ..oci.client_factory import OCIClientFactory
from .compartments import CompartmentService
from .compute import ComputeService
from .network import NetworkService
from .identity_domains import IdentityDomainService
from .identity_providers import IdentityProviderService

def register_compartment_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all compartment tools with FastMCP server. Satisfies: AC-10, ADR-002."""
    service = CompartmentService(factory)
    
    @mcp.tool()
    def oci_list_compartments(
        parent_compartment_id: str,
        lifecycle_state: str = "ACTIVE",
        include_subcompartments: bool = False,
        limit: int = 100,
    ) -> list:
        """List OCI compartments under a parent. Satisfies: AC-01."""
        return service.list_compartments(
            parent_compartment_id,
            lifecycle_state=lifecycle_state,
            include_subcompartments=include_subcompartments,
            limit=limit,
        )
    
    @mcp.tool()
    def oci_get_compartment(compartment_id: str) -> dict:
        """Get OCI compartment details by OCID. Satisfies: AC-02."""
        return service.get_compartment(compartment_id)
    
    @mcp.tool()
    def oci_create_compartment(
        parent_compartment_id: str,
        name: str,
        description: str = "",
    ) -> dict:
        """Create a new OCI compartment. Satisfies: AC-03."""
        return service.create_compartment(parent_compartment_id, name, description)
    
    @mcp.tool()
    def oci_update_compartment(
        compartment_id: str,
        name: str = None,
        description: str = None,
    ) -> dict:
        """Update compartment name or description. Satisfies: AC-04."""
        return service.update_compartment(compartment_id, name, description)
    
    @mcp.tool()
    def oci_delete_compartment(
        compartment_id: str,
        confirm_deletion: bool = False,
    ) -> bool:
        """Delete compartment (soft delete). Requires confirm_deletion=True. Satisfies: AC-05."""
        if not confirm_deletion:
            raise ValueError("Must set confirm_deletion=True to delete compartment")
        return service.delete_compartment(compartment_id)
    
    @mcp.tool()
    def oci_recover_compartment(compartment_id: str) -> bool:
        """Recover a deleted compartment within 15-day recovery window. Satisfies: AC-06."""
        return service.recover_compartment(compartment_id)
    
    @mcp.tool()
    def oci_get_compartment_tree(root_compartment_id: str) -> dict:
        """Get full compartment hierarchy tree from root. Satisfies: AC-07."""
        return service.get_compartment_tree(root_compartment_id)


def register_compute_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all compute tools with FastMCP server. Satisfies: AC-08, ADR-002."""
    service = ComputeService(factory)
    
    @mcp.tool()
    def oci_list_instances(
        compartment_id: str,
        lifecycle_state: str = None,
        limit: int = 100,
    ) -> list:
        """List OCI compute instances in a compartment. Satisfies: AC-01."""
        return service.list_instances(compartment_id, lifecycle_state, limit)
    
    @mcp.tool()
    def oci_get_instance(instance_id: str) -> dict:
        """Get OCI instance details by OCID. Satisfies: AC-02."""
        return service.get_instance(instance_id)
    
    @mcp.tool()
    def oci_launch_instance(
        compartment_id: str,
        availability_domain: str,
        shape: str = "VM.Standard.E4.Flex",
        display_name: str = None,
        subnet_id: str = None,
        ssh_key: str = None,
    ) -> dict:
        """Launch new OCI compute instance. Satisfies: AC-03."""
        return service.launch_instance(
            compartment_id, availability_domain, shape,
            display_name=display_name, subnet_id=subnet_id, ssh_key=ssh_key,
        )
    
    @mcp.tool()
    def oci_terminate_instance(
        instance_id: str,
        confirm_termination: bool = False,
        preserve_boot_volume: bool = False,
    ) -> bool:
        """Terminate instance. Requires confirm_termination=True. Satisfies: AC-04."""
        if not confirm_termination:
            raise ValueError("Must set confirm_termination=True to terminate")
        return service.terminate_instance(instance_id, preserve_boot_volume)
    
    @mcp.tool()
    def oci_start_instance(instance_id: str) -> bool:
        """Start stopped instance. Satisfies: AC-05."""
        return service.instance_action(instance_id, "START")
    
    @mcp.tool()
    def oci_stop_instance(instance_id: str, soft: bool = True) -> bool:
        """Stop instance. soft=True for graceful shutdown. Satisfies: AC-06."""
        return service.instance_action(instance_id, "SOFTSTOP" if soft else "STOP")
    
    @mcp.tool()
    def oci_reboot_instance(instance_id: str, soft: bool = True) -> bool:
        """Reboot instance. soft=True for graceful reboot. Satisfies: AC-07."""


def register_network_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all network tools with FastMCP server. Satisfies: AC-08, ADR-001, ADR-002."""
    service = NetworkService(factory)
    
    @mcp.tool()
    def oci_list_vcns(
        compartment_id: str,
        display_name: str = None,
        limit: int = 100,
    ) -> list:
        """List OCI VCNs in a compartment. Satisfies: AC-01."""
        return service.list_vcns(compartment_id, display_name=display_name, limit=limit)
    
    @mcp.tool()
    def oci_create_vcn(
        compartment_id: str,
        cidr_blocks: list,
        display_name: str,
        dns_label: str = None,
    ) -> dict:
        """Create a new OCI VCN. Satisfies: AC-02."""
        return service.create_vcn(compartment_id, cidr_blocks, display_name, dns_label=dns_label)
    
    @mcp.tool()
    def oci_delete_vcn(
        vcn_id: str,
        confirm_deletion: bool = False,
    ) -> bool:
        """Delete VCN. Requires confirm_deletion=True. Satisfies: AC-03."""
        if not confirm_deletion:
            raise ValueError("Must set confirm_deletion=True to delete VCN")
        return service.delete_vcn(vcn_id, confirm=True)
    
    @mcp.tool()
    def oci_list_subnets(
        compartment_id: str,
        vcn_id: str = None,
        limit: int = 100,
    ) -> list:
        """List OCI subnets, optionally filtered by VCN. Satisfies: AC-04."""
        return service.list_subnets(compartment_id, vcn_id=vcn_id, limit=limit)
    
    @mcp.tool()
    def oci_create_subnet(
        compartment_id: str,
        vcn_id: str,
        cidr_block: str,
        availability_domain: str = None,
        display_name: str = None,
    ) -> dict:
        """Create a new OCI subnet. Satisfies: AC-05."""
        return service.create_subnet(
            compartment_id, vcn_id, cidr_block,
            availability_domain=availability_domain, display_name=display_name,
        )
    
    @mcp.tool()
    def oci_list_gateways(
        compartment_id: str,
        vcn_id: str = None,
    ) -> list:
        """List OCI gateways (Internet, NAT, Service). Satisfies: AC-06."""
        return service.list_gateways(compartment_id, vcn_id=vcn_id)

from .cloud_guard import CloudGuardService

def register_cloud_guard_tools(mcp, factory):
    """Register Cloud Guard security tools. MCP-3-001."""
    service = CloudGuardService(factory)
    
    @mcp.tool()
    def oci_get_findings(
        compartment_id: str,
        max_results: int = 100,
    ) -> list:
        """List Cloud Guard security findings for a compartment."""
        return service.list_problems(compartment_id, max_results)
    
    @mcp.tool()
    def oci_resolve_finding(
        problem_id: str,
        status: str,
        comment: str = None,
        confirm: bool = False,
    ) -> bool:
        """Update problem status (RESOLVED/IGNORED). Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to resolve finding")
        return service.update_problem(problem_id, status, comment)
    
    @mcp.tool()
    def oci_list_targets(compartment_id: str) -> list:
        """List Cloud Guard targets for a compartment."""
        return service.list_targets(compartment_id)


from .security_zones import SecurityZoneService

def register_security_zone_tools(mcp, factory):
    """Register Security Zone tools. MCP-3-002."""
    service = SecurityZoneService(factory)

    @mcp.tool()
    def oci_list_security_zones(
        compartment_id: str,
        lifecycle_state: str = "ACTIVE",
    ) -> list:
        """List OCI Security Zones in a compartment."""
        return service.list_security_zones(compartment_id, lifecycle_state)

    @mcp.tool()
    def oci_get_security_zone(security_zone_id: str) -> dict:
        """Get Security Zone details by OCID."""
        return service.get_security_zone(security_zone_id)

    @mcp.tool()
    def oci_create_security_zone(
        compartment_id: str,
        display_name: str,
        recipe_id: str,
        description: str = "",
        confirm: bool = False,
    ) -> dict:
        """Create a Security Zone. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create security zone")
        return service.create_security_zone(compartment_id, display_name, recipe_id, description)

    @mcp.tool()
    def oci_delete_security_zone(
        security_zone_id: str,
        confirm: bool = False,
    ) -> bool:
        """Delete a Security Zone. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to delete security zone")
        return service.delete_security_zone(security_zone_id)

    @mcp.tool()
    def oci_list_security_recipes(compartment_id: str) -> list:
        """List available Security Zone recipes (policy sets)."""
        return service.list_security_recipes(compartment_id)

    @mcp.tool()
    def oci_check_security_zone_compliance(security_zone_id: str) -> dict:
        """Check compliance status of a Security Zone."""
        return service.check_security_zone_compliance(security_zone_id)

from .iam import IAMService

def register_iam_tools(mcp, factory):
    """Register IAM tools. MCP-3-003."""
    service = IAMService(factory)

    @mcp.tool()
    def oci_list_policies(compartment_id: str) -> list:
        """List IAM policies in a compartment."""
        return service.list_policies(compartment_id)

    @mcp.tool()
    def oci_get_policy(policy_id: str) -> dict:
        """Get IAM policy details by OCID."""
        return service.get_policy(policy_id)

    @mcp.tool()
    def oci_create_policy(
        compartment_id: str,
        name: str,
        statements: list,
        description: str = "",
        confirm: bool = False,
    ) -> dict:
        """Create an IAM policy. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create policy")
        return service.create_policy(compartment_id, name, statements, description)

    @mcp.tool()
    def oci_update_policy(
        policy_id: str,
        statements: list = None,
        description: str = None,
        confirm: bool = False,
    ) -> dict:
        """Update IAM policy. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to update policy")
        return service.update_policy(policy_id, statements, description)

    @mcp.tool()
    def oci_delete_policy(policy_id: str, confirm: bool = False) -> bool:
        """Delete an IAM policy. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to delete policy")
        return service.delete_policy(policy_id)

    @mcp.tool()
    def oci_list_groups(compartment_id: str) -> list:
        """List IAM groups in a compartment."""
        return service.list_groups(compartment_id)

    @mcp.tool()
    def oci_create_group(
        compartment_id: str,
        name: str,
        description: str = "",
        confirm: bool = False,
    ) -> dict:
        """Create an IAM group. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create group")
        return service.create_group(compartment_id, name, description)

    @mcp.tool()
    def oci_list_users(compartment_id: str) -> list:
        """List IAM users in a compartment."""
        return service.list_users(compartment_id)

    @mcp.tool()
    def oci_add_user_to_group(
        user_id: str,
        group_id: str,
        confirm: bool = False,
    ) -> dict:
        """Add a user to an IAM group. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to add user to group")
        return service.add_user_to_group(user_id, group_id)

    @mcp.tool()
    def oci_remove_user_from_group(
        membership_id: str,
        confirm: bool = False,
    ) -> bool:
        """Remove a user from a group. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to remove user")
        return service.remove_user_from_group(membership_id)

    @mcp.tool()
    def oci_evaluate_policy(
        compartment_id: str,
        action: str,
        resource_type: str,
    ) -> dict:
        """Evaluate whether policies permit a given action on a resource type."""
        return service.evaluate_policy(compartment_id, action, resource_type)

def register_iam_enhanced_tools(mcp, factory):
    """Register IAM Enhanced policy management tools. MCP-6-005."""
    service = IAMService(factory)

    @mcp.tool()
    def oci_list_policies_by_domain(
        domain_id: str,
        compartment_id: str = None,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List policies scoped to identity domain. MCP-6-005, AC-01."""
        return service.list_policies_by_domain(
            domain_id, compartment_id=compartment_id,
            lifecycle_state=lifecycle_state, limit=limit
        )

    @mcp.tool()
    def oci_validate_policy_syntax(
        policy_text: str,
        domain_id: str = None,
    ) -> dict:
        """Validate policy statement syntax before creation. MCP-6-005, AC-02."""
        return service.validate_policy_syntax(policy_text, domain_id=domain_id)

    @mcp.tool()
    def oci_policy_simulate(
        policy_text: str,
        user_id: str,
        resource: str,
        action: str = None,
        domain_id: str = None,
    ) -> dict:
        """Simulate policy effect without applying. MCP-6-005, AC-03."""
        return service.policy_simulate(
            policy_text, user_id, resource, action=action, domain_id=domain_id
        )


from .ztpr import ZTPRService

def register_ztpr_tools(mcp, factory):
    """Register Zero-Trust Packet Routing tools. MCP-3-004."""
    service = ZTPRService(factory)

    @mcp.tool()
    def oci_get_ztpr_status(vcn_id: str) -> dict:
        """Get Zero-Trust Packet Routing status for a VCN."""
        return service.get_ztpr_status(vcn_id)

    @mcp.tool()
    def oci_list_route_rules(compartment_id: str, vcn_id: str) -> list:
        """List route table rules for ZTPR analysis."""
        return service.list_route_rules(compartment_id, vcn_id)

    @mcp.tool()
    def oci_create_route_rule(
        route_table_id: str,
        destination: str,
        destination_type: str,
        network_entity_id: str,
        description: str = "",
        confirm: bool = False,
    ) -> dict:
        """Add a route rule to a route table. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create route rule")
        return service.create_route_rule(
            route_table_id, destination, destination_type, network_entity_id, description
        )

    @mcp.tool()
    def oci_delete_route_rule(
        route_table_id: str,
        destination: str,
        confirm: bool = False,
    ) -> dict:
        """Remove a route rule by destination. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to delete route rule")
        return service.delete_route_rule(route_table_id, destination)

    @mcp.tool()
    def oci_analyze_ztpr_compliance(compartment_id: str, vcn_id: str) -> dict:
        """Analyze Zero-Trust Packet Routing compliance for a VCN."""
        return service.analyze_ztpr_compliance(compartment_id, vcn_id)

from .oke import OKEService

def register_oke_tools(mcp, factory):
    """Register OKE (Kubernetes) tools. MCP-4-001/MCP-4-004."""
    service = OKEService(factory)

    @mcp.tool()
    def oci_list_clusters(compartment_id: str, lifecycle_state: str = None) -> list:
        """List OKE clusters in a compartment."""
        return service.list_clusters(compartment_id, lifecycle_state)

    @mcp.tool()
    def oci_get_cluster(cluster_id: str) -> dict:
        """Get OKE cluster details."""
        return service.get_cluster(cluster_id)

    @mcp.tool()
    def oci_create_cluster(
        compartment_id: str, name: str, vcn_id: str, kubernetes_version: str,
        service_lb_subnet_ids: list = None, confirm: bool = False,
    ) -> dict:
        """Create an OKE cluster. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create cluster")
        return service.create_cluster(compartment_id, name, vcn_id, kubernetes_version, service_lb_subnet_ids)

    @mcp.tool()
    def oci_delete_cluster(cluster_id: str, confirm: bool = False) -> bool:
        """Delete an OKE cluster. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to delete cluster")
        return service.delete_cluster(cluster_id)

    @mcp.tool()
    def oci_list_node_pools(compartment_id: str, cluster_id: str = None) -> list:
        """List OKE node pools."""
        return service.list_node_pools(compartment_id, cluster_id)

    @mcp.tool()
    def oci_get_node_pool_health(node_pool_id: str) -> dict:
        """Get node pool health with individual node status."""
        return service.get_node_pool_health(node_pool_id)

    @mcp.tool()
    def oci_drain_node(
        node_pool_id: str, node_id: str, confirm: bool = False,
    ) -> dict:
        """Drain (cordon + evict) an OKE node. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to drain node")
        return service.drain_node(node_pool_id, node_id)

    @mcp.tool()
    def oci_upgrade_cluster(
        cluster_id: str, kubernetes_version: str, confirm: bool = False,
    ) -> dict:
        """Upgrade OKE cluster Kubernetes version. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to upgrade cluster")
        return service.upgrade_cluster(cluster_id, kubernetes_version)


from .database import DatabaseService

def register_database_tools(mcp, factory):
    """Register Database tools. MCP-4-002."""
    service = DatabaseService(factory)

    @mcp.tool()
    def oci_list_db_systems(compartment_id: str) -> list:
        """List OCI DB Systems in a compartment."""
        return service.list_db_systems(compartment_id)

    @mcp.tool()
    def oci_get_db_system(db_system_id: str) -> dict:
        """Get DB System details."""
        return service.get_db_system(db_system_id)

    @mcp.tool()
    def oci_list_autonomous_databases(compartment_id: str, lifecycle_state: str = None) -> list:
        """List Autonomous Databases in a compartment."""
        return service.list_autonomous_databases(compartment_id, lifecycle_state)

    @mcp.tool()
    def oci_get_autonomous_database(autonomous_database_id: str) -> dict:
        """Get Autonomous Database details."""
        return service.get_autonomous_database(autonomous_database_id)

    @mcp.tool()
    def oci_create_autonomous_database(
        compartment_id: str, db_name: str, display_name: str, admin_password: str,
        cpu_core_count: int = 1, data_storage_size_in_tbs: int = 1,
        db_workload: str = "OLTP", is_free_tier: bool = False, confirm: bool = False,
    ) -> dict:
        """Create an Autonomous Database. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create autonomous database")
        return service.create_autonomous_database(
            compartment_id, db_name, display_name, admin_password,
            cpu_core_count, data_storage_size_in_tbs, db_workload, is_free_tier,
        )

    @mcp.tool()
    def oci_start_autonomous_database(autonomous_database_id: str, confirm: bool = False) -> bool:
        """Start a stopped Autonomous Database. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to start autonomous database")
        return service.start_autonomous_database(autonomous_database_id)

    @mcp.tool()
    def oci_stop_autonomous_database(autonomous_database_id: str, confirm: bool = False) -> bool:
        """Stop an Autonomous Database. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to stop autonomous database")
        return service.stop_autonomous_database(autonomous_database_id)


from .storage import StorageService

def register_storage_tools(mcp, factory):
    """Register Storage tools. MCP-4-003."""
    service = StorageService(factory)

    @mcp.tool()
    def oci_list_buckets(compartment_id: str, namespace: str = None) -> list:
        """List Object Storage buckets."""
        return service.list_buckets(compartment_id, namespace)

    @mcp.tool()
    def oci_create_bucket(
        compartment_id: str, name: str, namespace: str = None,
        public_access_type: str = "NoPublicAccess", confirm: bool = False,
    ) -> dict:
        """Create an Object Storage bucket. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create bucket")
        return service.create_bucket(compartment_id, name, namespace, public_access_type)

    @mcp.tool()
    def oci_delete_bucket(name: str, namespace: str = None, confirm: bool = False) -> bool:
        """Delete an Object Storage bucket. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to delete bucket")
        return service.delete_bucket(name, namespace)

    @mcp.tool()
    def oci_list_objects(bucket_name: str, namespace: str = None, prefix: str = None, limit: int = 100) -> list:
        """List objects in a bucket."""
        return service.list_objects(bucket_name, namespace, prefix, limit)

    @mcp.tool()
    def oci_list_volumes(compartment_id: str) -> list:
        """List Block Volumes in a compartment."""
        return service.list_volumes(compartment_id)

    @mcp.tool()
    def oci_create_volume(
        compartment_id: str, availability_domain: str,
        display_name: str = None, size_in_gbs: int = 50, confirm: bool = False,
    ) -> dict:
        """Create a Block Volume. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create volume")
        return service.create_volume(compartment_id, availability_domain, display_name, size_in_gbs)

    @mcp.tool()
    def oci_create_volume_backup(
        volume_id: str, display_name: str = None, backup_type: str = "FULL", confirm: bool = False,
    ) -> dict:
        """Create a Block Volume backup. Requires confirm=True."""
        if not confirm:
            raise ValueError("confirm=True required to create backup")
        return service.create_volume_backup(volume_id, display_name, backup_type)

from .cost import CostService
from .monitoring import MonitoringService
from .audit import AuditService

def register_cost_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register Cost Analysis tools. MCP-5-001. Satisfies: AC-01, AC-02."""
    service = CostService(factory)
    
    @mcp.tool()
    def oci_get_cost_report(
        compartment_id: str,
        start_date: str,
        end_date: str,
        granularity: str = "DAY",
    ) -> list:
        """Get cost analysis for compartment date range. Satisfies: AC-01."""
        return service.get_cost_report(compartment_id, start_date, end_date, granularity)
    
    @mcp.tool()
    def oci_list_budgets(compartment_id: str) -> list:
        """List budgets in compartment. Satisfies: AC-02."""
        return service.list_budgets(compartment_id)
    
    @mcp.tool()
    def oci_get_budget_alerts(budget_id: str) -> list:
        """Get budget alert rules. Satisfies: AC-02."""
        return service.get_budget_alerts(budget_id)


def register_monitoring_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register Monitoring and Alarm tools. MCP-5-001. Satisfies: AC-03, AC-04, AC-07."""
    service = MonitoringService(factory)
    
    @mcp.tool()
    def oci_get_metrics(
        namespace: str,
        resource_id: str,
        start_time: str,
        end_time: str,
        interval: str = "5m",
    ) -> list:
        """Get metrics for resource. Satisfies: AC-03."""
        return service.get_metrics(namespace, resource_id, start_time, end_time, interval)
    
    @mcp.tool()
    def oci_list_alarms(compartment_id: str, alarm_status: str = None) -> list:
        """List alarms in compartment. Satisfies: AC-04."""
        return service.list_alarms(compartment_id, alarm_status=alarm_status)
    
    @mcp.tool()
    def oci_create_alarm(
        alarm_details: dict,
        confirm: bool = False,
    ) -> dict:
        """Create alarm. Requires confirm=True. Satisfies: AC-04, AC-07."""
        return service.create_alarm(alarm_details, confirm=confirm)
    
    @mcp.tool()
    def oci_update_alarm(
        alarm_id: str,
        update_details: dict,
        confirm: bool = False,
    ) -> dict:
        """Update alarm. Requires confirm=True. Satisfies: AC-04, AC-07."""
        return service.update_alarm(alarm_id, update_details, confirm=confirm)
    
    @mcp.tool()
    def oci_delete_alarm(alarm_id: str, confirm: bool = False) -> bool:
        """Delete alarm. Requires confirm=True. Satisfies: AC-04, AC-07."""
        return service.delete_alarm(alarm_id, confirm=confirm)
    
    @mcp.tool()
    def oci_get_alarm_state(alarm_id: str) -> dict:
        """Get alarm state. Satisfies: AC-04."""
        return service.get_alarm_state(alarm_id)


def register_audit_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register Audit Log tools. MCP-5-001. Satisfies: AC-05, AC-06."""
    service = AuditService(factory)
    
    @mcp.tool()
    def oci_list_audit_events(
        compartment_id: str,
        start_time: str,
        end_time: str,
        limit: int = 100,
    ) -> list:
        """Query audit events in time range. Satisfies: AC-05."""
        return service.list_audit_events(compartment_id, start_time, end_time, limit)
    
    @mcp.tool()
    def oci_get_audit_event(event_id: str) -> dict:
        """Get specific audit event details. Satisfies: AC-05."""
        return service.get_audit_event(event_id)
    
    @mcp.tool()
    def oci_verify_audit_integrity(events: list) -> bool:
        """Verify SHA-256 hash chain integrity. Satisfies: AC-06."""
        return service.verify_audit_integrity(events)
    
    @mcp.tool()
    def oci_export_audit_log(events: list) -> dict:
        """Export audit log with integrity hash. Satisfies: AC-05."""
        return service.export_audit_log(events)
    
    @mcp.tool()
    def oci_search_audit_events(
        compartment_id: str,
        start_time: str,
        end_time: str,
        action: str = None,
        resource_name: str = None,
        limit: int = 100,
    ) -> list:
        """Search audit events by criteria. Satisfies: AC-05."""
        return service.search_audit_events(
            compartment_id, start_time, end_time,
            action=action, resource_name=resource_name, limit=limit
        )


def register_identity_domain_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all identity domain tools with FastMCP server. MCP-6-001."""
    from typing import Optional
    service = IdentityDomainService(factory)
    
    @mcp.tool()
    def oci_list_identity_domains(
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List all identity domains in tenancy. MCP-6-001, AC-01."""
        return service.list_identity_domains(
            lifecycle_state=lifecycle_state,
            limit=limit,
        )
    
    @mcp.tool()
    def oci_get_identity_domain(domain_id: str) -> dict:
        """Get identity domain details by OCID. MCP-6-001, AC-02."""
        return service.get_identity_domain(domain_id)
    
    @mcp.tool()
    def oci_detect_primary_domain() -> Optional[str]:
        """Detect and return the primary identity domain OCID. MCP-6-001, AC-03."""
        return service.detect_primary_domain()
    
    @mcp.tool()
    def oci_list_secondary_domains() -> list:
        """List all secondary (non-primary) identity domains. MCP-6-001, AC-04."""
        return service.list_secondary_domains()
    
    @mcp.tool()
    def oci_get_domain_type(domain_id: str) -> str:
        """Get domain type (OCI_NATIVE or FEDERATED). MCP-6-001, AC-05."""
        return service.get_domain_type(domain_id)
    
    @mcp.tool()
    def oci_get_user_mfa_status(user_id: str) -> dict:
        """Check MFA enrollment status for a user. MCP-6-006, AC-01."""
        return service.get_user_mfa_status(user_id)
    
    @mcp.tool()
    def oci_enable_user_mfa(user_id: str) -> dict:
        """Enable MFA for a user. MCP-6-006, AC-02."""
        return service.enable_user_mfa(user_id)
    
    @mcp.tool()
    def oci_disable_user_mfa(user_id: str, confirm: bool = False) -> bool:
        """Disable MFA for a user. Requires confirm=True. MCP-6-006, AC-03."""
        return service.disable_user_mfa(user_id, confirmation=confirm)
    
    @mcp.tool()
    def oci_get_identity_domain_security_settings(domain_id: str) -> dict:
        """Get security policies for an identity domain. MCP-6-006, AC-04."""
        return service.get_identity_domain_security_settings(domain_id)
    
    @mcp.tool()
    def oci_update_identity_domain_security_settings(
        domain_id: str,
        settings: dict,
        confirm: bool = False,
    ) -> dict:
        """Update security settings for an identity domain. Requires confirm=True. MCP-6-006, AC-05."""
        return service.update_identity_domain_security_settings(
            domain_id, settings, confirmation=confirm
        )

def register_identity_user_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all identity user management tools with FastMCP server. MCP-6-002."""
    from typing import Optional
    service = IdentityDomainService(factory)
    
    @mcp.tool()
    def oci_list_users_by_domain(
        domain_id: str,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List users filtered by identity domain. MCP-6-002, AC-01."""
        return service.list_users_by_domain(
            domain_id, lifecycle_state=lifecycle_state, limit=limit
        )
    
    @mcp.tool()
    def oci_get_user(user_id: str, domain_id: str = None) -> dict:
        """Get user details by OCID with optional domain context. MCP-6-002, AC-02."""
        return service.get_user(user_id, domain_id=domain_id)
    
    @mcp.tool()
    def oci_create_user(
        email: str,
        display_name: str,
        domain_id: str,
    ) -> dict:
        """Create user in specific identity domain. MCP-6-002, AC-03."""
        return service.create_user(email, display_name, domain_id)
    
    @mcp.tool()
    def oci_update_user(user_id: str, attributes: dict) -> dict:
        """Update user attributes. MCP-6-002, AC-04."""
        return service.update_user(user_id, attributes)
    
    @mcp.tool()
    def oci_delete_user(user_id: str, confirm_deletion: bool = False) -> bool:
        """Delete user (requires confirm_deletion=True). MCP-6-002, AC-05."""
        return service.delete_user(user_id, confirmation=confirm_deletion)


def register_identity_group_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all identity group management tools with FastMCP server. MCP-6-003."""
    service = IdentityDomainService(factory)
    
    @mcp.tool()
    def oci_list_groups_by_domain(
        domain_id: str,
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List groups filtered by identity domain. MCP-6-003, AC-01."""
        return service.list_groups_by_domain(
            domain_id, lifecycle_state=lifecycle_state, limit=limit
        )
    
    @mcp.tool()
    def oci_get_group(group_id: str, domain_id: str = None) -> dict:
        """Get group details by OCID with optional domain context. MCP-6-003, AC-02."""
        return service.get_group(group_id, domain_id=domain_id)
    
    @mcp.tool()
    def oci_create_group(
        name: str,
        description: str,
        domain_id: str,
    ) -> dict:
        """Create group in specific identity domain. MCP-6-003, AC-03."""
        return service.create_group(name, description, domain_id)
    
    @mcp.tool()
    def oci_add_user_to_group(user_id: str, group_id: str) -> bool:
        """Add user to group. MCP-6-003, AC-04."""
        return service.add_user_to_group(user_id, group_id)
    
    @mcp.tool()
    def oci_remove_user_from_group(user_id: str, group_id: str) -> bool:
        """Remove user from group. MCP-6-003, AC-05."""
        return service.remove_user_from_group(user_id, group_id)
    
    @mcp.tool()
    def oci_list_group_members(group_id: str) -> list:
        """List all members of a group. MCP-6-003, AC-06."""
        return service.list_group_members(group_id)


def register_identity_provider_tools(mcp: FastMCP, factory: OCIClientFactory) -> None:
    """Register all identity provider management tools with FastMCP server. MCP-6-004."""
    service = IdentityProviderService(factory)
    
    @mcp.tool()
    def oci_list_identity_providers(
        lifecycle_state: str = "ACTIVE",
        limit: int = 100,
    ) -> list:
        """List all identity providers (SAML 2.0, OIDC). MCP-6-004, AC-01."""
        return service.list_identity_providers(
            lifecycle_state=lifecycle_state,
            limit=limit,
        )
    
    @mcp.tool()
    def oci_get_identity_provider(idp_id: str) -> dict:
        """Get identity provider details by OCID. MCP-6-004, AC-02."""
        return service.get_identity_provider(idp_id)
    
    @mcp.tool()
    def oci_list_idp_mappings(idp_id: str) -> list:
        """List identity provider group mappings. MCP-6-004, AC-03."""
        return service.list_idp_mappings(idp_id)
    
    @mcp.tool()
    def oci_create_idp_mapping(
        idp_id: str,
        idp_group_name: str,
        oci_group_id: str,
        description: str = "",
    ) -> dict:
        """Create identity provider group mapping. MCP-6-004, AC-04."""
        return service.create_idp_mapping(
            idp_id=idp_id,
            idp_group_name=idp_group_name,
            oci_group_id=oci_group_id,
            description=description,
        )
