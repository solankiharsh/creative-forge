from . import Migration
import sqlite3


class V4AddCanvasSharing(Migration):
    version = 4
    description = "Add canvas sharing functionality"

    def up(self, conn: sqlite3.Connection) -> None:
        # Add sharing fields to canvases table
        conn.execute(
            """
            ALTER TABLE canvases ADD COLUMN is_public BOOLEAN DEFAULT FALSE
        """
        )

        conn.execute(
            """
            ALTER TABLE canvases ADD COLUMN share_id TEXT
        """
        )

        conn.execute(
            """
            ALTER TABLE canvases ADD COLUMN cover_image TEXT DEFAULT ''
        """
        )

        conn.execute(
            """
            ALTER TABLE canvases ADD COLUMN share_settings TEXT DEFAULT '{}'
        """
        )

        # Create index for public canvases
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_canvases_public ON canvases(is_public, share_id)
        """
        )

        # Create index for share_id lookups
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_canvases_share_id ON canvases(share_id)
        """
        )

    def down(self, conn: sqlite3.Connection) -> None:
        # Remove sharing fields from canvases table
        conn.execute(
            """
            CREATE TABLE canvases_new (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                data TEXT,
                description TEXT DEFAULT '',
                thumbnail TEXT DEFAULT '',
                created_at TEXT DEFAULT (STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now')),
                updated_at TEXT DEFAULT (STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
        """
        )

        conn.execute(
            """
            INSERT INTO canvases_new (id, name, data, description, thumbnail, created_at, updated_at)
            SELECT id, name, data, description, thumbnail, created_at, updated_at FROM canvases
        """
        )

        conn.execute("DROP TABLE canvases")
        conn.execute("ALTER TABLE canvases_new RENAME TO canvases")

        # Recreate original indexes
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_canvases_updated_at ON canvases(updated_at DESC, id DESC)
        """
        )
