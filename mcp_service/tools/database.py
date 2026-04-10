"""OCI Database tools — MCP-4-002.

Provides database administration operations:
- List DB Systems
- Get DB System details
- List Autonomous Databases
- Get Autonomous DB details
- Create Autonomous DB
- Start/Stop Autonomous DB
- Scale Autonomous DB
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class DatabaseService:
    """Service for OCI Database operations."""

    def __init__(self, factory):
        self._factory = factory
        self._db_client = None

    @property
    def client(self):
        if self._db_client is None:
            self._db_client = self._factory.get_client("database")
        return self._db_client

    # ── DB Systems ──

    def list_db_systems(self, compartment_id: str) -> list:
        """List DB Systems in a compartment."""
        try:
            response = self.client.list_db_systems(compartment_id=compartment_id)
            return [
                {
                    "id": db.id,
                    "display_name": db.display_name,
                    "shape": getattr(db, "shape", None),
                    "lifecycle_state": db.lifecycle_state,
                    "availability_domain": getattr(db, "availability_domain", None),
                    "cpu_core_count": getattr(db, "cpu_core_count", None),
                    "data_storage_size_in_gbs": getattr(db, "data_storage_size_in_gbs", None),
                    "node_count": getattr(db, "node_count", None),
                    "time_created": str(db.time_created) if db.time_created else None,
                }
                for db in response.data
            ]
        except Exception as e:
            logger.error("Failed to list DB systems: %s", e)
            return []

    def get_db_system(self, db_system_id: str) -> dict:
        """Get DB System details."""
        try:
            response = self.client.get_db_system(db_system_id=db_system_id)
            db = response.data
            return {
                "id": db.id,
                "display_name": db.display_name,
                "shape": getattr(db, "shape", None),
                "lifecycle_state": db.lifecycle_state,
                "availability_domain": getattr(db, "availability_domain", None),
                "cpu_core_count": getattr(db, "cpu_core_count", None),
                "data_storage_size_in_gbs": getattr(db, "data_storage_size_in_gbs", None),
                "node_count": getattr(db, "node_count", None),
                "subnet_id": getattr(db, "subnet_id", None),
                "hostname": getattr(db, "hostname", None),
                "domain": getattr(db, "domain", None),
                "version": getattr(db, "version", None),
                "time_created": str(db.time_created) if db.time_created else None,
            }
        except Exception as e:
            logger.error("Failed to get DB system %s: %s", db_system_id, e)
            return {}

    # ── Autonomous Databases ──

    def list_autonomous_databases(self, compartment_id: str, lifecycle_state: str = None) -> list:
        """List Autonomous Databases in a compartment."""
        try:
            kwargs = {"compartment_id": compartment_id}
            if lifecycle_state:
                kwargs["lifecycle_state"] = lifecycle_state
            response = self.client.list_autonomous_databases(**kwargs)
            return [
                {
                    "id": adb.id,
                    "display_name": adb.display_name,
                    "db_name": getattr(adb, "db_name", None),
                    "db_workload": getattr(adb, "db_workload", None),
                    "lifecycle_state": adb.lifecycle_state,
                    "cpu_core_count": getattr(adb, "cpu_core_count", None),
                    "data_storage_size_in_tbs": getattr(adb, "data_storage_size_in_tbs", None),
                    "is_free_tier": getattr(adb, "is_free_tier", False),
                    "time_created": str(adb.time_created) if adb.time_created else None,
                }
                for adb in response.data
            ]
        except Exception as e:
            logger.error("Failed to list autonomous databases: %s", e)
            return []

    def get_autonomous_database(self, autonomous_database_id: str) -> dict:
        """Get Autonomous Database details."""
        try:
            response = self.client.get_autonomous_database(
                autonomous_database_id=autonomous_database_id
            )
            adb = response.data
            return {
                "id": adb.id,
                "display_name": adb.display_name,
                "db_name": getattr(adb, "db_name", None),
                "db_workload": getattr(adb, "db_workload", None),
                "lifecycle_state": adb.lifecycle_state,
                "cpu_core_count": getattr(adb, "cpu_core_count", None),
                "data_storage_size_in_tbs": getattr(adb, "data_storage_size_in_tbs", None),
                "is_free_tier": getattr(adb, "is_free_tier", False),
                "connection_strings": getattr(adb, "connection_strings", None),
                "service_console_url": getattr(adb, "service_console_url", None),
                "time_created": str(adb.time_created) if adb.time_created else None,
            }
        except Exception as e:
            logger.error("Failed to get autonomous DB %s: %s", autonomous_database_id, e)
            return {}

    def create_autonomous_database(
        self,
        compartment_id: str,
        db_name: str,
        display_name: str,
        admin_password: str,
        cpu_core_count: int = 1,
        data_storage_size_in_tbs: int = 1,
        db_workload: str = "OLTP",
        is_free_tier: bool = False,
    ) -> dict:
        """Create an Autonomous Database."""
        try:
            details = {
                "compartmentId": compartment_id,
                "dbName": db_name,
                "displayName": display_name,
                "adminPassword": admin_password,
                "cpuCoreCount": cpu_core_count,
                "dataStorageSizeInTBs": data_storage_size_in_tbs,
                "dbWorkload": db_workload,
                "isFreeTier": is_free_tier,
            }
            response = self.client.create_autonomous_database(
                create_autonomous_database_details=details
            )
            adb = response.data
            return {
                "id": adb.id,
                "display_name": adb.display_name,
                "lifecycle_state": adb.lifecycle_state,
            }
        except Exception as e:
            logger.error("Failed to create autonomous DB: %s", e)
            return {}

    def start_autonomous_database(self, autonomous_database_id: str) -> bool:
        """Start a stopped Autonomous Database."""
        try:
            self.client.start_autonomous_database(
                autonomous_database_id=autonomous_database_id
            )
            return True
        except Exception as e:
            logger.error("Failed to start autonomous DB %s: %s", autonomous_database_id, e)
            return False

    def stop_autonomous_database(self, autonomous_database_id: str) -> bool:
        """Stop an Autonomous Database."""
        try:
            self.client.stop_autonomous_database(
                autonomous_database_id=autonomous_database_id
            )
            return True
        except Exception as e:
            logger.error("Failed to stop autonomous DB %s: %s", autonomous_database_id, e)
            return False
