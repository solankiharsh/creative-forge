from services.migrations import Migration
import sqlite3


class V9AddUserTemplates(Migration):
    version = 9
    description = "Add user_templates table for user-created templates"

    def up(self, conn: sqlite3.Connection) -> None:
        # Create user_templates table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_templates (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                thumbnail TEXT,
                canvas_id TEXT,
                session_id TEXT,
                messages TEXT,
                canvas_data TEXT,
                created_at TEXT DEFAULT (STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now')),
                updated_at TEXT DEFAULT (STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
        """)

    def down(self, conn: sqlite3.Connection) -> None:
        # Drop the user_templates table
        conn.execute("DROP TABLE IF EXISTS user_templates")

