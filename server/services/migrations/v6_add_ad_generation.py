"""
Migration v6: Add ad generation system tables
"""
import sqlite3
from . import Migration

class V6AddAdGeneration(Migration):
    version = 6
    description = "Add ad generation system tables"
    
    def up(self, conn: sqlite3.Connection) -> None:
        """Create ad generation system tables"""
        
        # Create campaigns table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS campaigns (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                target_audience TEXT,
                campaign_goal TEXT,
                document_analysis TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create generated_content table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS generated_content (
                id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                content_type TEXT NOT NULL, -- 'headlines', 'ads', 'big_ideas'
                content_data TEXT NOT NULL, -- JSON data
                compliance_results TEXT, -- JSON compliance data
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE
            )
        """)
        
        # Create context_memory table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS context_memory (
                id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                context_data TEXT NOT NULL, -- JSON context data
                usage_count INTEGER DEFAULT 0,
                last_used DATETIME,
                notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE
            )
        """)
        
        # Create ab_tests table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ab_tests (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                test_type TEXT NOT NULL, -- 'headlines', 'ads', 'big_ideas'
                variants TEXT NOT NULL, -- JSON variants data
                status TEXT DEFAULT 'draft', -- 'draft', 'running', 'paused', 'completed'
                winner_id TEXT,
                start_date DATETIME,
                end_date DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create compliance_audit table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS compliance_audit (
                id TEXT PRIMARY KEY,
                content_id TEXT NOT NULL,
                content_type TEXT NOT NULL,
                compliance_score INTEGER NOT NULL,
                violations TEXT, -- JSON violations data
                suggestions TEXT, -- JSON suggestions data
                checked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (content_id) REFERENCES generated_content (id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes for better performance
        conn.execute("CREATE INDEX IF NOT EXISTS idx_campaigns_created_at ON campaigns(created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_campaigns_name ON campaigns(name)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_generated_content_campaign_id ON generated_content(campaign_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_generated_content_type ON generated_content(content_type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_context_memory_campaign_id ON context_memory(campaign_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_context_memory_usage ON context_memory(usage_count)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ab_tests_status ON ab_tests(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ab_tests_type ON ab_tests(test_type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_compliance_audit_content_id ON compliance_audit(content_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_compliance_audit_score ON compliance_audit(compliance_score)")
        
        # Create ad_sessions table (similar to canvas sessions)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ad_sessions (
                id TEXT PRIMARY KEY,
                product_name TEXT NOT NULL,
                ads_data TEXT NOT NULL, -- JSON data containing all generated ads
                session_name TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create generated_ads table (individual ads with compliance)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS generated_ads (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                ad_data TEXT NOT NULL, -- JSON data for individual ad
                compliance_data TEXT, -- JSON compliance results
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES ad_sessions (id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes for ad session tables
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ad_sessions_product ON ad_sessions(product_name)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ad_sessions_updated ON ad_sessions(updated_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_generated_ads_session ON generated_ads(session_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_generated_ads_updated ON generated_ads(updated_at)")

        print("✅ Created ad generation system tables")
    
    def down(self, conn: sqlite3.Connection) -> None:
        """Drop ad generation system tables"""
        conn.execute("DROP TABLE IF EXISTS generated_ads")
        conn.execute("DROP TABLE IF EXISTS ad_sessions")
        conn.execute("DROP TABLE IF EXISTS compliance_audit")
        conn.execute("DROP TABLE IF EXISTS ab_tests")
        conn.execute("DROP TABLE IF EXISTS context_memory")
        conn.execute("DROP TABLE IF EXISTS generated_content")
        conn.execute("DROP TABLE IF EXISTS campaigns")
        print("✅ Dropped ad generation system tables")
