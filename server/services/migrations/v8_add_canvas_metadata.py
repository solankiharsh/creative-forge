from services.migrations import Migration
import sqlite3


class V8AddCanvasMetadata(Migration):
    version = 8
    description = "Add metadata column to canvases table for storing template and other metadata"

    def up(self, conn: sqlite3.Connection) -> None:
        # Add metadata column to canvases table
        conn.execute("""
            ALTER TABLE canvases ADD COLUMN metadata TEXT DEFAULT '{}'
        """)

        # Create index for faster metadata queries (if needed)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_canvases_metadata ON canvases(metadata)
        """)

    def down(self, conn: sqlite3.Connection) -> None:
        # Note: SQLite doesn't support DROP COLUMN directly
        # Would need to recreate the table without the metadata column
        pass

