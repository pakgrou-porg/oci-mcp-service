"""Tests for Database tools — MCP-4-002."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.database import DatabaseService

class MockDBSystem:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.dbsystem.oc1..test")
        self.display_name = kw.get("display_name", "TestDB")
        self.shape = kw.get("shape", "VM.Standard2.1")
        self.lifecycle_state = kw.get("lifecycle_state", "AVAILABLE")
        self.availability_domain = kw.get("ad", "AD-1")
        self.cpu_core_count = kw.get("cpu", 2)
        self.data_storage_size_in_gbs = kw.get("storage", 256)
        self.node_count = kw.get("nodes", 1)
        self.subnet_id = kw.get("subnet", "ocid1.subnet.oc1..test")
        self.hostname = kw.get("hostname", "testdb")
        self.domain = kw.get("domain", "sub1.vcn1.oraclevcn.com")
        self.version = kw.get("version", "19.0.0.0")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")

class MockADB:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.autonomousdatabase.oc1..test")
        self.display_name = kw.get("display_name", "TestADB")
        self.db_name = kw.get("db_name", "TESTADB")
        self.db_workload = kw.get("db_workload", "OLTP")
        self.lifecycle_state = kw.get("lifecycle_state", "AVAILABLE")
        self.cpu_core_count = kw.get("cpu", 1)
        self.data_storage_size_in_tbs = kw.get("storage", 1)
        self.is_free_tier = kw.get("free", False)
        self.connection_strings = kw.get("conn", None)
        self.service_console_url = kw.get("url", None)
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")

class MockResponse:
    def __init__(self, data): self.data = data

@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f

@pytest.fixture
def service(factory):
    return DatabaseService(factory)

class TestListDBSystems:
    def test_returns_systems(self, service):
        service.client.list_db_systems.return_value = MockResponse([MockDBSystem()])
        result = service.list_db_systems("comp")
        assert len(result) == 1
        assert result[0]["display_name"] == "TestDB"

    def test_empty(self, service):
        service.client.list_db_systems.return_value = MockResponse([])
        assert service.list_db_systems("c") == []

    def test_error(self, service):
        service.client.list_db_systems.side_effect = Exception("fail")
        assert service.list_db_systems("c") == []

class TestGetDBSystem:
    def test_returns_details(self, service):
        service.client.get_db_system.return_value = MockResponse(MockDBSystem(display_name="ProdDB"))
        result = service.get_db_system("db-id")
        assert result["display_name"] == "ProdDB"
        assert result["version"] == "19.0.0.0"

    def test_error(self, service):
        service.client.get_db_system.side_effect = Exception("fail")
        assert service.get_db_system("d") == {}

class TestListAutonomousDatabases:
    def test_returns_adbs(self, service):
        service.client.list_autonomous_databases.return_value = MockResponse([MockADB(), MockADB(display_name="ADB2")])
        result = service.list_autonomous_databases("comp")
        assert len(result) == 2

    def test_with_state(self, service):
        service.client.list_autonomous_databases.return_value = MockResponse([])
        service.list_autonomous_databases("c", lifecycle_state="STOPPED")
        service.client.list_autonomous_databases.assert_called_with(compartment_id="c", lifecycle_state="STOPPED")

    def test_error(self, service):
        service.client.list_autonomous_databases.side_effect = Exception("fail")
        assert service.list_autonomous_databases("c") == []

class TestGetAutonomousDatabase:
    def test_returns_details(self, service):
        service.client.get_autonomous_database.return_value = MockResponse(MockADB(display_name="ProdADB"))
        result = service.get_autonomous_database("adb-id")
        assert result["display_name"] == "ProdADB"
        assert result["db_workload"] == "OLTP"

    def test_error(self, service):
        service.client.get_autonomous_database.side_effect = Exception("fail")
        assert service.get_autonomous_database("a") == {}

class TestCreateAutonomousDatabase:
    def test_creates(self, service):
        service.client.create_autonomous_database.return_value = MockResponse(MockADB(lifecycle_state="PROVISIONING"))
        result = service.create_autonomous_database("comp", "mydb", "MyDB", "P@ss123")
        assert result["lifecycle_state"] == "PROVISIONING"

    def test_error(self, service):
        service.client.create_autonomous_database.side_effect = Exception("fail")
        assert service.create_autonomous_database("c", "d", "n", "p") == {}

class TestStartStopADB:
    def test_start(self, service):
        service.client.start_autonomous_database.return_value = MockResponse(None)
        assert service.start_autonomous_database("adb-id") is True

    def test_start_error(self, service):
        service.client.start_autonomous_database.side_effect = Exception("fail")
        assert service.start_autonomous_database("a") is False

    def test_stop(self, service):
        service.client.stop_autonomous_database.return_value = MockResponse(None)
        assert service.stop_autonomous_database("adb-id") is True

    def test_stop_error(self, service):
        service.client.stop_autonomous_database.side_effect = Exception("fail")
        assert service.stop_autonomous_database("a") is False
