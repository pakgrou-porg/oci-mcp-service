"""OCI Storage tools — MCP-4-003.

Provides Object Storage and Block Volume operations:
- List/create/delete buckets
- List objects in bucket
- List/create/delete block volumes
- Create block volume backups
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class StorageService:
    """Service for OCI Storage operations."""

    def __init__(self, factory):
        self._factory = factory
        self._os_client = None
        self._bv_client = None

    @property
    def object_storage(self):
        if self._os_client is None:
            self._os_client = self._factory.get_client("object_storage")
        return self._os_client

    @property
    def block_storage(self):
        if self._bv_client is None:
            self._bv_client = self._factory.get_client("blockstorage")
        return self._bv_client

    # ── Object Storage ──

    def get_namespace(self) -> str:
        """Get the Object Storage namespace."""
        try:
            return self.object_storage.get_namespace().data
        except Exception as e:
            logger.error("Failed to get namespace: %s", e)
            return ""

    def list_buckets(self, compartment_id: str, namespace: str = None) -> list:
        """List Object Storage buckets."""
        try:
            ns = namespace or self.get_namespace()
            if not ns:
                return []
            response = self.object_storage.list_buckets(
                namespace_name=ns, compartment_id=compartment_id
            )
            return [
                {
                    "name": b.name,
                    "namespace": b.namespace,
                    "compartment_id": b.compartment_id,
                    "created_by": getattr(b, "created_by", None),
                    "time_created": str(b.time_created) if b.time_created else None,
                    "etag": getattr(b, "etag", None),
                }
                for b in response.data
            ]
        except Exception as e:
            logger.error("Failed to list buckets: %s", e)
            return []

    def create_bucket(
        self, compartment_id: str, name: str, namespace: str = None,
        public_access_type: str = "NoPublicAccess", storage_tier: str = "Standard",
    ) -> dict:
        """Create an Object Storage bucket."""
        try:
            ns = namespace or self.get_namespace()
            if not ns:
                return {}
            details = {
                "compartmentId": compartment_id,
                "name": name,
                "publicAccessType": public_access_type,
                "storageTier": storage_tier,
            }
            response = self.object_storage.create_bucket(
                namespace_name=ns, create_bucket_details=details
            )
            b = response.data
            return {
                "name": b.name,
                "namespace": b.namespace,
                "compartment_id": b.compartment_id,
                "public_access_type": getattr(b, "public_access_type", None),
                "storage_tier": getattr(b, "storage_tier", None),
            }
        except Exception as e:
            logger.error("Failed to create bucket: %s", e)
            return {}

    def delete_bucket(self, name: str, namespace: str = None) -> bool:
        """Delete an Object Storage bucket."""
        try:
            ns = namespace or self.get_namespace()
            if not ns:
                return False
            self.object_storage.delete_bucket(namespace_name=ns, bucket_name=name)
            return True
        except Exception as e:
            logger.error("Failed to delete bucket %s: %s", name, e)
            return False

    def list_objects(self, bucket_name: str, namespace: str = None, prefix: str = None, limit: int = 100) -> list:
        """List objects in a bucket."""
        try:
            ns = namespace or self.get_namespace()
            if not ns:
                return []
            kwargs = {"namespace_name": ns, "bucket_name": bucket_name, "limit": limit}
            if prefix:
                kwargs["prefix"] = prefix
            response = self.object_storage.list_objects(**kwargs)
            return [
                {
                    "name": obj.name,
                    "size": getattr(obj, "size", None),
                    "md5": getattr(obj, "md5", None),
                    "time_created": str(obj.time_created) if hasattr(obj, "time_created") and obj.time_created else None,
                    "time_modified": str(obj.time_modified) if hasattr(obj, "time_modified") and obj.time_modified else None,
                    "storage_tier": getattr(obj, "storage_tier", None),
                }
                for obj in (response.data.objects if response.data else [])
            ]
        except Exception as e:
            logger.error("Failed to list objects in %s: %s", bucket_name, e)
            return []

    # ── Block Volumes ──

    def list_volumes(self, compartment_id: str) -> list:
        """List Block Volumes."""
        try:
            response = self.block_storage.list_volumes(compartment_id=compartment_id)
            return [
                {
                    "id": v.id,
                    "display_name": v.display_name,
                    "size_in_gbs": v.size_in_gbs,
                    "lifecycle_state": v.lifecycle_state,
                    "availability_domain": getattr(v, "availability_domain", None),
                    "vpus_per_gb": getattr(v, "vpus_per_gb", None),
                    "time_created": str(v.time_created) if v.time_created else None,
                }
                for v in response.data
            ]
        except Exception as e:
            logger.error("Failed to list volumes: %s", e)
            return []

    def create_volume(
        self, compartment_id: str, availability_domain: str,
        display_name: str = None, size_in_gbs: int = 50,
    ) -> dict:
        """Create a Block Volume."""
        try:
            details = {
                "compartmentId": compartment_id,
                "availabilityDomain": availability_domain,
                "sizeInGBs": size_in_gbs,
            }
            if display_name:
                details["displayName"] = display_name
            response = self.block_storage.create_volume(create_volume_details=details)
            v = response.data
            return {
                "id": v.id,
                "display_name": v.display_name,
                "size_in_gbs": v.size_in_gbs,
                "lifecycle_state": v.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to create volume: %s", e)
            return {}

    def create_volume_backup(
        self, volume_id: str, display_name: str = None, backup_type: str = "FULL",
    ) -> dict:
        """Create a Block Volume backup."""
        try:
            details = {"volumeId": volume_id, "type": backup_type}
            if display_name:
                details["displayName"] = display_name
            response = self.block_storage.create_volume_backup(
                create_volume_backup_details=details
            )
            bk = response.data
            return {
                "id": bk.id,
                "display_name": bk.display_name,
                "lifecycle_state": bk.lifecycle_state,
                "type": getattr(bk, "type", backup_type),
                "size_in_gbs": getattr(bk, "size_in_gbs", None),
            }
        except Exception as e:
            logger.error("Failed to create volume backup: %s", e)
            return {}
