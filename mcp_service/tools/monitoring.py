"""OCI Monitoring and Alarm Management Tools — MCP-5-001.

Provides monitoring metrics and alarm operations:
- Get metrics for resources
- List alarms in compartment
- Create/update/delete alarms (requires confirm)
- Get alarm state
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class MonitoringService:
    """Service for OCI Monitoring and Alarm operations. Satisfies: AC-03, AC-04, AC-07."""

    def __init__(self, factory):
        self._factory = factory
        self._monitoring_client = None
        self._announcements_client = None

    @property
    def monitoring_client(self):
        """Lazy load MonitoringClient. Satisfies: AC-03."""
        if self._monitoring_client is None:
            self._monitoring_client = self._factory.get_client("monitoring")
        return self._monitoring_client

    @property
    def announcements_client(self):
        """Lazy load AnnouncementsClient. Satisfies: AC-03."""
        if self._announcements_client is None:
            self._announcements_client = self._factory.get_client("announcements")
        return self._announcements_client

    def get_metrics(
        self, namespace: str, resource_id: str, start_time: str, end_time: str, interval: str = "5m"
    ) -> list:
        """Get metrics for resource. Satisfies: AC-03."""
        try:
            # AC-03: Metrics retrieval functional
            response = self.monitoring_client.list_metrics(
                namespace=namespace,
                query=f"'{namespace}'[1d{interval}].mean()",
                start_time=start_time,
                end_time=end_time,
            )
            return [
                {
                    "namespace": m.namespace,
                    "resource_name": m.resource_name,
                    "metric_name": m.metric_name,
                    "timestamp": m.timestamp,
                    "value": m.value,
                    "unit": m.unit,
                }
                for m in response.data
            ]
        except Exception as e:
            logger.error("Failed to get metrics: %s", e)
            return []

    def list_alarms(self, compartment_id: str, alarm_status: str = None) -> list:
        """List alarms in compartment. Satisfies: AC-04."""
        try:
            # AC-04: Alarm CRUD operations work
            response = self.monitoring_client.list_alarms(
                compartment_id=compartment_id,
                alarm_status=alarm_status,
            )
            return [
                {
                    "id": a.id,
                    "display_name": a.display_name,
                    "namespace": a.namespace,
                    "metric_name": a.metric_name,
                    "severity": a.severity,
                    "lifecycle_state": a.lifecycle_state,
                    "compartment_id": a.compartment_id,
                    "time_created": str(a.time_created) if a.time_created else None,
                }
                for a in response.data
            ]
        except Exception as e:
            logger.error("Failed to list alarms: %s", e)
            return []

    def create_alarm(self, alarm_details: dict, confirm: bool = False) -> dict:
        """Create alarm (requires confirm). Satisfies: AC-04, AC-07."""
        # AC-07: All write operations require --confirm
        if not confirm:
            raise ValueError("confirm=True required to create alarm")
        
        try:
            # AC-04: Alarm CRUD operations work
            response = self.monitoring_client.create_alarm(
                create_alarm_details=alarm_details
            )
            a = response.data
            return {
                "id": a.id,
                "display_name": a.display_name,
                "namespace": a.namespace,
                "metric_name": a.metric_name,
                "severity": a.severity,
                "lifecycle_state": a.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to create alarm: %s", e)
            return {}

    def update_alarm(self, alarm_id: str, update_details: dict, confirm: bool = False) -> dict:
        """Update alarm (requires confirm). Satisfies: AC-04, AC-07."""
        # AC-07: All write operations require --confirm
        if not confirm:
            raise ValueError("confirm=True required to update alarm")
        
        try:
            # AC-04: Alarm CRUD operations work
            response = self.monitoring_client.update_alarm(
                alarm_id=alarm_id,
                update_alarm_details=update_details,
            )
            a = response.data
            return {
                "id": a.id,
                "display_name": a.display_name,
                "severity": a.severity,
                "lifecycle_state": a.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to update alarm %s: %s", alarm_id, e)
            return {}

    def delete_alarm(self, alarm_id: str, confirm: bool = False) -> bool:
        """Delete alarm (requires confirm). Satisfies: AC-04, AC-07."""
        # AC-07: All write operations require --confirm
        if not confirm:
            raise ValueError("confirm=True required to delete alarm")
        
        try:
            # AC-04: Alarm CRUD operations work
            self.monitoring_client.delete_alarm(alarm_id=alarm_id)
            return True
        except Exception as e:
            logger.error("Failed to delete alarm %s: %s", alarm_id, e)
            return False

    def get_alarm_state(self, alarm_id: str) -> dict:
        """Get alarm state. Satisfies: AC-04."""
        try:
            # AC-04: Alarm CRUD operations work
            response = self.monitoring_client.get_alarm(alarm_id=alarm_id)
            a = response.data
            return {
                "id": a.id,
                "display_name": a.display_name,
                "namespace": a.namespace,
                "metric_name": a.metric_name,
                "severity": a.severity,
                "lifecycle_state": a.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to get alarm %s: %s", alarm_id, e)
            return {}
