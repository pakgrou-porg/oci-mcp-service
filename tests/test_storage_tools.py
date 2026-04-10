"""Tests for Storage tools — MCP-4-003."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.storage import StorageService

class MockBucket:
    def __init__(self, **kw):
        self.name = kw.get("name", "test-bucket")
        self.namespace = kw.get("namespace", "testns")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")
        self.created_by = kw.get("created_by", "ocid1.user.oc1..test")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")
        self.etag = kw.get("etag", "abc123")
        self.public_access_type = kw.get("public_access_type", "NoPublicAccess")
        self.storage_tier = kw.get("storage_tier", "Standard")

class MockObject:
    def __init__(self, **kw):
        self.name = kw.get("name", "file.txt")
        self.size = kw.get("size", 1024)
        self.md5 = kw.get("md5", "abc123")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")
        self.time_modified = kw.get("time_modified", None)
        self.storage_tier = kw.get("storage_tier", "Standard")

class MockObjectList:
    def __init__(self, objects):
        self.objects = objects

class MockVolume:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.volume.oc1..test")
        self.display_name = kw.get("display_name", "TestVol")
        self.size_in_gbs = kw.get("size", 50)
        self.lifecycle_state = kw.get("lifecycle_state", "AVAILABLE")
        self.availability_domain = kw.get("ad", "AD-1")
        self.vpus_per_gb = kw.get("vpus", 10)
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")

class MockBackup:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.volumebackup.oc1..test")
        self.display_name = kw.get("display_name", "TestBackup")
        self.lifecycle_state = kw.get("lifecycle_state", "CREATING")
        self.type = kw.get("type", "FULL")
        self.size_in_gbs = kw.get("size", 50)

class MockResponse:
    def __init__(self, data): self.data = data

@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f

@pytest.fixture
def service(factory):
    return StorageService(factory)

class TestGetNamespace:
    def test_returns_ns(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("testns")
        assert service.get_namespace() == "testns"

    def test_error(self, service):
        service.object_storage.get_namespace.side_effect = Exception("fail")
        assert service.get_namespace() == ""

class TestListBuckets:
    def test_returns_buckets(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("ns")
        service.object_storage.list_buckets.return_value = MockResponse([MockBucket()])
        result = service.list_buckets("comp")
        assert len(result) == 1
        assert result[0]["name"] == "test-bucket"

    def test_with_namespace(self, service):
        service.object_storage.list_buckets.return_value = MockResponse([])
        service.list_buckets("comp", namespace="myns")
        service.object_storage.list_buckets.assert_called_with(namespace_name="myns", compartment_id="comp")

    def test_error(self, service):
        service.object_storage.get_namespace.side_effect = Exception("fail")
        assert service.list_buckets("c") == []

class TestCreateBucket:
    def test_creates(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("ns")
        service.object_storage.create_bucket.return_value = MockResponse(MockBucket(name="new-bucket"))
        result = service.create_bucket("comp", "new-bucket")
        assert result["name"] == "new-bucket"

    def test_error(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("ns")
        service.object_storage.create_bucket.side_effect = Exception("fail")
        assert service.create_bucket("c", "b") == {}

class TestDeleteBucket:
    def test_deletes(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("ns")
        service.object_storage.delete_bucket.return_value = MockResponse(None)
        assert service.delete_bucket("bucket") is True

    def test_error(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("ns")
        service.object_storage.delete_bucket.side_effect = Exception("fail")
        assert service.delete_bucket("b") is False

class TestListObjects:
    def test_returns_objects(self, service):
        service.object_storage.get_namespace.return_value = MockResponse("ns")
        objs = MockObjectList([MockObject(), MockObject(name="img.png", size=2048)])
        service.object_storage.list_objects.return_value = MockResponse(objs)
        result = service.list_objects("bucket")
        assert len(result) == 2

    def test_error(self, service):
        service.object_storage.get_namespace.side_effect = Exception("fail")
        assert service.list_objects("b") == []

class TestListVolumes:
    def test_returns_volumes(self, service):
        service.block_storage.list_volumes.return_value = MockResponse([MockVolume()])
        result = service.list_volumes("comp")
        assert len(result) == 1
        assert result[0]["display_name"] == "TestVol"

    def test_error(self, service):
        service.block_storage.list_volumes.side_effect = Exception("fail")
        assert service.list_volumes("c") == []

class TestCreateVolume:
    def test_creates(self, service):
        service.block_storage.create_volume.return_value = MockResponse(MockVolume(display_name="NewVol"))
        result = service.create_volume("comp", "AD-1", "NewVol")
        assert result["display_name"] == "NewVol"

    def test_error(self, service):
        service.block_storage.create_volume.side_effect = Exception("fail")
        assert service.create_volume("c", "a") == {}

class TestCreateVolumeBackup:
    def test_creates(self, service):
        service.block_storage.create_volume_backup.return_value = MockResponse(MockBackup())
        result = service.create_volume_backup("vol-id", "Backup1")
        assert result["lifecycle_state"] == "CREATING"

    def test_error(self, service):
        service.block_storage.create_volume_backup.side_effect = Exception("fail")
        assert service.create_volume_backup("v") == {}
