"""Tests for Monitoring tools — MCP-5-001."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.monitoring import MonitoringService


class MockMetricData:
    def __init__(self, **kw):
        self.namespace = kw.get("namespace", "oci_compute")
        self.resource_name = kw.get("resource_name", "instance-1")
        self.metric_name = kw.get("metric_name", "CpuUtilization")
        self.timestamp = kw.get("timestamp", "2026-01-01T00:00:00Z")
        self.value = kw.get("value", 45.5)
        self.unit = kw.get("unit", "PERCENT")


class MockAlarm:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.alarm.oc1..test")
        self.display_name = kw.get("display_name", "TestAlarm")
        self.namespace = kw.get("namespace", "oci_compute")
        self.metric_name = kw.get("metric_name", "CpuUtilization")
        self.severity = kw.get("severity", "WARNING")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")


class MockAlarmStatus:
    def __init__(self, **kw):
        self.alarm_id = kw.get("alarm_id", "ocid1.alarm.oc1..test")
        self.state = kw.get("state", "OK")
        self.state_update_timestamp = kw.get("state_update_timestamp", "2026-01-01T00:00:00Z")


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
    return MonitoringService(factory)


class TestGetMetrics:
    def test_returns_metrics(self, service):
        """AC-03: Metrics retrieval functional."""
        service.monitoring_client.list_metrics.return_value = MockResponse([
            MockMetricData(metric_name="CpuUtilization", value=45.5),
            MockMetricData(metric_name="CpuUtilization", value=52.3)
        ])
        result = service.get_metrics("oci_compute", "inst-1", "2026-01-01", "2026-01-02")
        assert len(result) == 2
        assert result[0]["metric_name"] == "CpuUtilization"
        assert result[0]["value"] == 45.5

    def test_with_interval(self, service):
        """AC-03: Supports interval parameter."""
        service.monitoring_client.list_metrics.return_value = MockResponse([
            MockMetricData(metric_name="MemoryUtilization", value=80.0)
        ])
        result = service.get_metrics("oci_compute", "inst-1", "2026-01-01", "2026-01-02", interval="1h")
        assert len(result) == 1
        assert result[0]["value"] == 80.0

    def test_empty(self, service):
        """AC-03: Returns empty list for no metrics."""
        service.monitoring_client.list_metrics.return_value = MockResponse([])
        result = service.get_metrics("oci_compute", "inst-1", "2026-01-01", "2026-01-02")
        assert result == []

    def test_error(self, service):
        """AC-03: Returns empty list on error."""
        service.monitoring_client.list_metrics.side_effect = Exception("API fail")
        result = service.get_metrics("oci_compute", "inst-1", "2026-01-01", "2026-01-02")
        assert result == []


class TestListAlarms:
    def test_returns_alarms(self, service):
        """AC-04: Alarm listing works."""
        service.monitoring_client.list_alarms.return_value = MockResponse([
            MockAlarm(display_name="HighCPU", severity="WARNING"),
            MockAlarm(display_name="CriticalCPU", severity="CRITICAL")
        ])
        result = service.list_alarms("comp-id")
        assert len(result) == 2
        assert result[0]["display_name"] == "HighCPU"
        assert result[1]["severity"] == "CRITICAL"

    def test_filter_by_status(self, service):
        """AC-04: Filter alarms by status."""
        service.monitoring_client.list_alarms.return_value = MockResponse([
            MockAlarm(display_name="FiringAlarm", lifecycle_state="FIRING")
        ])
        result = service.list_alarms("comp-id", alarm_status="FIRING")
        assert len(result) == 1
        assert result[0]["lifecycle_state"] == "FIRING"

    def test_empty(self, service):
        """AC-04: Returns empty list for no alarms."""
        service.monitoring_client.list_alarms.return_value = MockResponse([])
        result = service.list_alarms("comp-id")
        assert result == []

    def test_error(self, service):
        """AC-04: Returns empty list on error."""
        service.monitoring_client.list_alarms.side_effect = Exception("API fail")
        result = service.list_alarms("comp-id")
        assert result == []


class TestCreateAlarm:
    def test_requires_confirm(self, service):
        """AC-07: All write operations require --confirm."""
        alarm_details = {
            "display_name": "NewAlarm",
            "compartment_id": "comp-id",
            "namespace": "oci_compute",
            "metric_name": "CpuUtilization",
            "threshold": 80,
        }
        with pytest.raises(ValueError) as exc_info:
            service.create_alarm(alarm_details)
        assert "confirm" in str(exc_info.value).lower()

    def test_creates_alarm_with_confirm(self, service):
        """AC-04: Alarm creation works with confirm."""
        alarm_details = {
            "display_name": "NewAlarm",
            "compartment_id": "comp-id",
            "namespace": "oci_compute",
            "metric_name": "CpuUtilization",
            "threshold": 80,
        }
        service.monitoring_client.create_alarm.return_value = MockResponse(
            MockAlarm(display_name="NewAlarm", lifecycle_state="ACTIVE")
        )
        result = service.create_alarm(alarm_details, confirm=True)
        assert result["display_name"] == "NewAlarm"
        assert result["lifecycle_state"] == "ACTIVE"

    def test_error(self, service):
        """AC-04: Returns empty dict on error."""
        alarm_details = {"display_name": "BadAlarm"}
        service.monitoring_client.create_alarm.side_effect = Exception("API fail")
        result = service.create_alarm(alarm_details, confirm=True)
        assert result == {}


class TestUpdateAlarm:
    def test_updates_alarm(self, service):
        """AC-04: Alarm update works with confirm."""
        update_details = {"display_name": "UpdatedAlarm", "severity": "CRITICAL"}
        service.monitoring_client.update_alarm.return_value = MockResponse(
            MockAlarm(display_name="UpdatedAlarm", severity="CRITICAL")
        )
        result = service.update_alarm("alarm-id", update_details, confirm=True)
        assert result["display_name"] == "UpdatedAlarm"
        assert result["severity"] == "CRITICAL"

    def test_requires_confirm(self, service):
        """AC-07: Update requires confirm."""
        with pytest.raises(ValueError) as exc_info:
            service.update_alarm("alarm-id", {"display_name": "X"})
        assert "confirm" in str(exc_info.value).lower()

    def test_error(self, service):
        """AC-04: Returns empty dict on error."""
        service.monitoring_client.update_alarm.side_effect = Exception("fail")
        result = service.update_alarm("alarm-id", {}, confirm=True)
        assert result == {}


class TestDeleteAlarm:
    def test_deletes_alarm(self, service):
        """AC-04: Alarm deletion works with confirm."""
        service.monitoring_client.delete_alarm.return_value = MockResponse(None)
        result = service.delete_alarm("alarm-id", confirm=True)
        assert result is True

    def test_requires_confirm(self, service):
        """AC-07: Delete requires confirm."""
        with pytest.raises(ValueError) as exc_info:
            service.delete_alarm("alarm-id")
        assert "confirm" in str(exc_info.value).lower()

    def test_error(self, service):
        """AC-04: Returns False on error."""
        service.monitoring_client.delete_alarm.side_effect = Exception("fail")
        result = service.delete_alarm("alarm-id", confirm=True)
        assert result is False


class TestGetAlarmState:
    def test_returns_state(self, service):
        """AC-04: Alarm state retrieval works."""
        service.monitoring_client.get_alarm.return_value = MockResponse(
            MockAlarm(display_name="StateAlarm")
        )
        result = service.get_alarm_state("alarm-id")
        assert result["display_name"] == "StateAlarm"

    def test_error(self, service):
        """AC-04: Returns empty dict on error."""
        service.monitoring_client.get_alarm.side_effect = Exception("not found")
        result = service.get_alarm_state("bad-id")
        assert result == {}
