"""
Database Service Dispatcher
Automatically chooses between SQLite and Supabase based on environment variables
"""
import os
from typing import Union
from dotenv import load_dotenv

load_dotenv()

# Determine which database to use
DATABASE_TYPE = os.getenv('DATABASE_TYPE', 'sqlite').lower()


def get_db_service():
    """Get the appropriate database service based on configuration"""
    
    if DATABASE_TYPE == 'supabase':
        # Check if required Supabase env vars are set
        if not os.getenv('DATABASE_URL'):
            print("⚠️  DATABASE_TYPE is 'supabase' but DATABASE_URL is not set!")
            print("   Falling back to SQLite...")
            from .db_service_sqlite import DatabaseService
            return DatabaseService()
        
        print("🔵 Using Supabase (PostgreSQL) database")
        from .db_service_supabase import SupabaseDatabaseService
        return SupabaseDatabaseService()
    else:
        print("📦 Using SQLite database")
        from .db_service_sqlite import DatabaseService
        return DatabaseService()


# Create global instance
_db_service = None


def get_database_service():
    """Get singleton database service instance"""
    global _db_service
    if _db_service is None:
        _db_service = get_db_service()
    return _db_service


# For backward compatibility, expose as db_service
db_service = get_database_service()

