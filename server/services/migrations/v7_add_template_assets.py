from . import Migration
import sqlite3

class V7AddTemplateAssets(Migration):
    version = 7
    description = "Add template_assets table for tracking template-generated content"

    def up(self, conn: sqlite3.Connection) -> None:
        # Create template_assets table to track images/videos generated from templates
        conn.execute("""
            CREATE TABLE IF NOT EXISTS template_assets (
                id TEXT PRIMARY KEY,
                template_id TEXT NOT NULL,
                template_name TEXT,
                canvas_id TEXT,
                session_id TEXT,
                file_path TEXT NOT NULL,
                file_type TEXT DEFAULT 'image',
                thumbnail_path TEXT,
                original_prompt TEXT,
                final_prompt TEXT,
                model TEXT,
                provider TEXT,
                width INTEGER,
                height INTEGER,
                created_at TEXT DEFAULT (STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now')),
                updated_at TEXT DEFAULT (STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
        """)

        # Create indexes for efficient querying
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_template_assets_template_id 
            ON template_assets(template_id, created_at DESC)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_template_assets_canvas_id 
            ON template_assets(canvas_id, created_at DESC)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_template_assets_created_at 
            ON template_assets(created_at DESC)
        """)

    def down(self, conn: sqlite3.Connection) -> None:
        conn.execute("DROP INDEX IF EXISTS idx_template_assets_created_at")
        conn.execute("DROP INDEX IF EXISTS idx_template_assets_canvas_id")
        conn.execute("DROP INDEX IF EXISTS idx_template_assets_template_id")
        conn.execute("DROP TABLE IF EXISTS template_assets")

