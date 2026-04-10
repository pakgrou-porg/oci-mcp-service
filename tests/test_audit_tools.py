"""Tests for Audit tools — MCP-5-001."""
import pytest
import hashlib
import json
from datetime import datetime
from unittest.mock import MagicMock
from mcp_service.tools.audit import AuditService


class MockAuditEvent:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.auditevent.oc1..test")
        self.event_type = kw.get("event_type", "com.oraclecloud.identitycontrolplane")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")
        self.principal_id = kw.get("principal_id", "ocid1.user.oc1..test")
        self.resource_name = kw.get("resource_name", "instance-1")
        self.resource_id = kw.get("resource_id", "ocid1.instance.oc1..test")
        self.action = kw.get("action", "CREATE")
        self.outcome = kw.get("outcome", "SUCCESS")
        self.time = kw.get("time", "2026-01-01T00:00:00Z")
        self.request_id = kw.get("request_id", "test-request-id")


class MockResponse:
    def __init__(self, data):
        self.data = data


@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f


@pytest.fixture
def service(factory):
    return AuditService(factory)


class TestListAuditEvents:
    def test_returns_events(self, service):
        """AC-05: Audit log query returns events."""
        service.audit_client.list_audit_events.return_value = MockResponse([
            MockAuditEvent(action="CREATE", resource_name="instance-1"),
            MockAuditEvent(action="DELETE", resource_name="instance-2")
        ])
        result = service.list_audit_events("comp-id", "2026-01-01", "2026-01-02")
        assert len(result) == 2
        assert result[0]["action"] == "CREATE"
        assert result[0]["resource_name"] == "instance-1"

    def test_with_limit(self, service):
        """AC-05: Respects limit parameter."""
        service.audit_client.list_audit_events.return_value = MockResponse([
            MockAuditEvent(action="CREATE"),
            MockAuditEvent(action="UPDATE"),
            MockAuditEvent(action="DELETE")
        ])
        result = service.list_audit_events("comp-id", "2026-01-01", "2026-01-02", limit=2)
        assert len(result) == 2

    def test_empty(self, service):
        """AC-05: Returns empty list for no events."""
        service.audit_client.list_audit_events.return_value = MockResponse([])
        result = service.list_audit_events("comp-id", "2026-01-01", "2026-01-02")
        assert result == []

    def test_error(self, service):
        """AC-05: Returns empty list on error."""
        service.audit_client.list_audit_events.side_effect = Exception("API fail")
        result = service.list_audit_events("comp-id", "2026-01-01", "2026-01-02")
        assert result == []


class TestGetAuditEvent:
    def test_returns_event(self, service):
        """AC-05: Get specific audit event details."""
        service.audit_client.get_audit_events.return_value = MockResponse(
            MockAuditEvent(action="CREATE", outcome="SUCCESS")
        )
        result = service.get_audit_event("event-id")
        assert result["action"] == "CREATE"
        assert result["outcome"] == "SUCCESS"
        assert "id" in result

    def test_error(self, service):
        """AC-05: Returns empty dict on error."""
        service.audit_client.get_audit_events.side_effect = Exception("not found")
        result = service.get_audit_event("bad-id")
        assert result == {}


class TestVerifyAuditIntegrity:
    def test_valid_chain(self, service):
        """AC-06: Audit integrity verification (hash chain)."""
        # Create events with proper hash chain
        events = [
            {"id": "evt-1", "time": "2026-01-01T00:00:00Z", "action": "CREATE"},
            {"id": "evt-2", "time": "2026-01-01T00:01:00Z", "action": "UPDATE"},
            {"id": "evt-3", "time": "2026-01-01T00:02:00Z", "action": "DELETE"}
        ]
        
        # Build hash chain - exclude both hash and prev_hash from computation
        prev_hash = "0" * 64  # Genesis hash
        for evt in events:
            evt["prev_hash"] = prev_hash
            # Compute hash excluding metadata fields
            event_data = {k: v for k, v in evt.items() if k not in ("hash", "prev_hash")}
            content = json.dumps(event_data, sort_keys=True)
            evt["hash"] = hashlib.sha256(content.encode()).hexdigest()
            prev_hash = evt["hash"]
        
        # Add hash chain to service
        service.log_chain = [e["hash"] for e in events]
        
        assert service.verify_audit_integrity(events) is True

    def test_tampered_chain(self, service):
        """AC-06: Detects tampered events."""
        events = [
            {"id": "evt-1", "time": "2026-01-01T00:00:00Z", "action": "CREATE", "prev_hash": "0" * 64},
            {"id": "evt-2", "time": "2026-01-01T00:01:00Z", "action": "UPDATE", "prev_hash": "tampered"}
        ]
        
        # First event hash - exclude metadata
        event_data = {k: v for k, v in events[0].items() if k not in ("hash", "prev_hash")}
        content = json.dumps(event_data, sort_keys=True)
        events[0]["hash"] = hashlib.sha256(content.encode()).hexdigest()
        
        # Second event should fail because prev_hash doesn't match
        event_data = {k: v for k, v in events[1].items() if k not in ("hash", "prev_hash")}
        content = json.dumps(event_data, sort_keys=True)
        events[1]["hash"] = hashlib.sha256(content.encode()).hexdigest()
        
        assert service.verify_audit_integrity(events) is False

    def test_empty_events(self, service):
        """AC-06: Empty list returns True (nothing to verify)."""
        assert service.verify_audit_integrity([]) is True

    def test_single_event(self, service):
        """AC-06: Single event with genesis hash is valid."""
        events = [
            {"id": "evt-1", "time": "2026-01-01T00:00:00Z", "action": "CREATE", "prev_hash": "0" * 64}
        ]
        # Compute hash excluding metadata fields
        event_data = {k: v for k, v in events[0].items() if k not in ("hash", "prev_hash")}
        content = json.dumps(event_data, sort_keys=True)
        events[0]["hash"] = hashlib.sha256(content.encode()).hexdigest()
        
        assert service.verify_audit_integrity(events) is True


class TestExportAuditLog:
    def test_exports_events(self, service):
        """AC-05: Export functionality."""
        events = [
            {"id": "evt-1", "action": "CREATE", "time": "2026-01-01T00:00:00Z"},
            {"id": "evt-2", "action": "DELETE", "time": "2026-01-01T00:01:00Z"}
        ]
        result = service.export_audit_log(events)
        assert "events" in result
        assert "export_time" in result
        assert len(result["events"]) == 2

    def test_export_with_hash(self, service):
        """AC-05: Export includes integrity hash."""
        events = [{"id": "evt-1", "action": "CREATE"}]
        result = service.export_audit_log(events)
        assert "integrity_hash" in result
        assert len(result["integrity_hash"]) == 64  # SHA-256 hex


class TestSearchAuditEvents:
    def test_search_by_action(self, service):
        """AC-05: Search audit events by action."""
        service.audit_client.list_audit_events.return_value = MockResponse([
            MockAuditEvent(action="CREATE"),
            MockAuditEvent(action="DELETE"),
            MockAuditEvent(action="CREATE")
        ])
        result = service.search_audit_events("comp-id", "2026-01-01", "2026-01-02", action="CREATE")
        assert len(result) == 2
        assert all(e["action"] == "CREATE" for e in result)

    def test_search_by_resource(self, service):
        """AC-05: Search audit events by resource."""
        service.audit_client.list_audit_events.return_value = MockResponse([
            MockAuditEvent(action="CREATE", resource_name="bucket-1"),
            MockAuditEvent(action="UPDATE", resource_name="bucket-2")
        ])
        result = service.search_audit_events("comp-id", "2026-01-01", "2026-01-02", resource_name="bucket-1")
        assert len(result) == 1
        assert result[0]["resource_name"] == "bucket-1"

    def test_search_empty(self, service):
        """AC-05: Search returns empty when no match."""
        service.audit_client.list_audit_events.return_value = MockResponse([
            MockAuditEvent(action="CREATE")
        ])
        result = service.search_audit_events("comp-id", "2026-01-01", "2026-01-02", action="DELETE")
        assert result == []
