"""OCI Audit Log Query Tools — MCP-5-001.

Provides audit log operations:
- List audit events in time range
- Get specific audit event details
- Verify SHA-256 hash chain integrity
- Export audit logs with integrity hash
- Search audit events by criteria
"""

import hashlib
import json
import logging
from datetime import datetime
from typing import Optional, List

logger = logging.getLogger(__name__)


class AuditService:
    """Service for OCI Audit operations. Satisfies: AC-05, AC-06."""

    def __init__(self, factory):
        self._factory = factory
        self._audit_client = None
        self.log_chain: List[str] = []  # In-memory hash chain for tamper detection

    @property
    def audit_client(self):
        """Lazy load AuditClient. Satisfies: AC-05."""
        if self._audit_client is None:
            self._audit_client = self._factory.get_client("audit")
        return self._audit_client

    def list_audit_events(
        self, compartment_id: str, start_time: str, end_time: str, limit: int = 100
    ) -> list:
        """Query audit events in time range. Satisfies: AC-05."""
        try:
            # AC-05: Audit log query returns events
            response = self.audit_client.list_audit_events(
                compartment_id=compartment_id,
                start_time=start_time,
                end_time=end_time,
                limit=limit,
            )
            events = [
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "compartment_id": e.compartment_id,
                    "principal_id": e.principal_id,
                    "resource_name": e.resource_name,
                    "resource_id": e.resource_id,
                    "action": e.action,
                    "outcome": e.outcome,
                    "time": e.time,
                    "request_id": e.request_id,
                }
                for e in response.data
            ]
            # Respect limit by slicing
            return events[:limit]
        except Exception as e:
            logger.error("Failed to list audit events: %s", e)
            return []

    def get_audit_event(self, event_id: str) -> dict:
        """Get specific audit event details. Satisfies: AC-05."""
        try:
            # AC-05: Audit log query returns events
            response = self.audit_client.get_audit_events(event_id=event_id)
            e = response.data
            return {
                "id": e.id,
                "event_type": e.event_type,
                "compartment_id": e.compartment_id,
                "principal_id": e.principal_id,
                "resource_name": e.resource_name,
                "resource_id": e.resource_id,
                "action": e.action,
                "outcome": e.outcome,
                "time": e.time,
                "request_id": e.request_id,
            }
        except Exception as e:
            logger.error("Failed to get audit event %s: %s", event_id, e)
            return {}

    def verify_audit_integrity(self, events: list) -> bool:
        """Verify SHA-256 hash chain integrity. Satisfies: AC-06."""
        # AC-06: Audit integrity verification (hash chain)
        if not events:
            return True  # Empty list is valid
        
        genesis_hash = "0" * 64  # 64-character hex string of zeros
        prev_hash = genesis_hash
        
        for event in events:
            # Check prev_hash matches
            if event.get("prev_hash") != prev_hash:
                return False
            
            # Compute hash of current event excluding hash metadata fields
            event_data = {k: v for k, v in event.items() if k not in ("hash", "prev_hash")}
            content = json.dumps(event_data, sort_keys=True)
            computed_hash = hashlib.sha256(content.encode()).hexdigest()
            
            # Verify stored hash matches computed
            if event.get("hash") != computed_hash:
                return False
            
            # Update prev_hash for next iteration
            prev_hash = computed_hash
        
        return True

    def export_audit_log(self, events: list) -> dict:
        """Export audit log with integrity hash. Satisfies: AC-05."""
        # AC-05: Audit log query returns events
        export_time = datetime.utcnow().isoformat() + "Z"
        
        # Compute integrity hash of all events
        content = json.dumps(events, sort_keys=True)
        integrity_hash = hashlib.sha256(content.encode()).hexdigest()
        
        return {
            "events": events,
            "export_time": export_time,
            "integrity_hash": integrity_hash,
            "event_count": len(events),
        }

    def search_audit_events(
        self,
        compartment_id: str,
        start_time: str,
        end_time: str,
        action: str = None,
        resource_name: str = None,
        limit: int = 100,
    ) -> list:
        """Search audit events by criteria. Satisfies: AC-05."""
        try:
            # AC-05: Audit log query returns events
            response = self.audit_client.list_audit_events(
                compartment_id=compartment_id,
                start_time=start_time,
                end_time=end_time,
                limit=limit,
            )
            
            events = []
            for e in response.data:
                event = {
                    "id": e.id,
                    "event_type": e.event_type,
                    "compartment_id": e.compartment_id,
                    "principal_id": e.principal_id,
                    "resource_name": e.resource_name,
                    "resource_id": e.resource_id,
                    "action": e.action,
                    "outcome": e.outcome,
                    "time": e.time,
                    "request_id": e.request_id,
                }
                
                # Filter by action if specified
                if action and event["action"] != action:
                    continue
                
                # Filter by resource_name if specified
                if resource_name and event["resource_name"] != resource_name:
                    continue
                
                events.append(event)
            
            return events
        except Exception as e:
            logger.error("Failed to search audit events: %s", e)
            return []
