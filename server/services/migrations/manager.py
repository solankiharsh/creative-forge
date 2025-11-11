from typing import List, Dict, Any
import sqlite3
from services.migrations.v1_initial_schema import V1InitialSchema
from services.migrations.v2_add_canvases import V2AddCanvases
from services.migrations.v3_add_comfy_workflow import V3AddComfyWorkflow
from services.migrations.v4_add_canvas_sharing import V4AddCanvasSharing
from services.migrations.v5_add_custom_gpts import V5AddCustomGPTs
from services.migrations.v6_add_ad_generation import V6AddAdGeneration
from services.migrations.v7_add_template_assets import V7AddTemplateAssets
from services.migrations.v8_add_canvas_metadata import V8AddCanvasMetadata
from services.migrations.v9_add_user_templates import V9AddUserTemplates

# Database version
CURRENT_VERSION = 9

ALL_MIGRATIONS: List[Dict[str, Any]] = [
    {
        'version': 1,
        'migration': V1InitialSchema,
    },
    {
        'version': 2,
        'migration': V2AddCanvases,
    },
    {
        'version': 3,
        'migration': V3AddComfyWorkflow,
    },
    {
        'version': 4,
        'migration': V4AddCanvasSharing,
    },
    {
        'version': 5,
        'migration': V5AddCustomGPTs,
    },
    {
        'version': 6,
        'migration': V6AddAdGeneration,
    },
    {
        'version': 7,
        'migration': V7AddTemplateAssets,
    },
    {
        'version': 8,
        'migration': V8AddCanvasMetadata,
    },
    {
        'version': 9,
        'migration': V9AddUserTemplates,
    },
]


class MigrationManager:
    def __init__(self):
        self.migrations = {m['version']: m['migration'] for m in ALL_MIGRATIONS}

    def migrate(self, conn: sqlite3.Connection, from_version: int, to_version: int) -> None:
        """Migrate database from one version to another"""
        if from_version >= to_version:
            return

        print(f"🔄 Migrating database from version {from_version} to {to_version}")

        for version in range(from_version + 1, to_version + 1):
            if version in self.migrations:
                migration_class = self.migrations[version]
                migration = migration_class()
                print(f"📦 Applying migration v{version}: {migration.description}")
                migration.up(conn)
                conn.execute("UPDATE db_version SET version = ?", (version,))
                conn.commit()
                print(f"✅ Migration v{version} completed")

    def rollback(self, conn: sqlite3.Connection, from_version: int, to_version: int) -> None:
        """Rollback database from one version to another"""
        if from_version <= to_version:
            return

        print(f"🔄 Rolling back database from version {from_version} to {to_version}")

        for version in range(from_version, to_version, -1):
            if version in self.migrations:
                migration_class = self.migrations[version]
                migration = migration_class()
                print(f"📦 Rolling back migration v{version}: {migration.description}")
                migration.down(conn)
                conn.execute("UPDATE db_version SET version = ?", (version - 1,))
                conn.commit()
                print(f"✅ Rollback v{version} completed")

    def get_migration_info(self) -> List[Dict[str, Any]]:
        """Get information about all available migrations"""
        return [
            {
                'version': m['version'],
                'description': m['migration']().description,
                'applied': m['version'] <= CURRENT_VERSION
            }
            for m in ALL_MIGRATIONS
        ]
