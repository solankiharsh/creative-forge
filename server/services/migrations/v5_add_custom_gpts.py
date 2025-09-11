"""
Migration v5: Add custom GPTs and documents tables
"""
import sqlite3
from . import Migration

class V5AddCustomGPTs(Migration):
    version = 5
    description = "Add custom GPTs and documents tables"
    
    def up(self, conn: sqlite3.Connection) -> None:
        """Create custom GPTs and documents tables"""
        
        # Create documents table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                original_name TEXT NOT NULL,
                stored_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                mime_type TEXT,
                size INTEGER,
                uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create custom GPTs table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS custom_gpts (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                instructions TEXT NOT NULL,
                document_ids TEXT DEFAULT '[]',
                tools TEXT DEFAULT '[]',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better performance
        conn.execute("CREATE INDEX IF NOT EXISTS idx_documents_uploaded_at ON documents(uploaded_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_custom_gpts_created_at ON custom_gpts(created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_custom_gpts_name ON custom_gpts(name)")
        
        print("✅ Created custom GPTs and documents tables")
    
    def down(self, conn: sqlite3.Connection) -> None:
        """Drop custom GPTs and documents tables"""
        conn.execute("DROP TABLE IF EXISTS documents")
        conn.execute("DROP TABLE IF EXISTS custom_gpts")
        print("✅ Dropped custom GPTs and documents tables")
