"""
Database Service - Smart Dispatcher
Automatically chooses between SQLite and Supabase based on environment variables

Set DATABASE_TYPE=supabase in .env to use Supabase, otherwise SQLite is used.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Determine which database to use
DATABASE_TYPE = os.getenv('DATABASE_TYPE', 'sqlite').lower()

# Import the appropriate service
if DATABASE_TYPE == 'supabase':
    # Check if required Supabase env vars are set
    database_url = os.getenv('DATABASE_URL', '')
    # Check if it's a real URL (not the placeholder)
    if database_url and 'your-project.supabase.co' not in database_url:
        print("🔵 Using Supabase (PostgreSQL) database")
        from .db_service_supabase import SupabaseDatabaseService as DatabaseService
        db_service = DatabaseService()
    else:
        print("⚠️  DATABASE_TYPE is 'supabase' but DATABASE_URL is not properly configured!")
        print("   Falling back to SQLite...")
        from .db_service_sqlite import DatabaseService
        db_service = DatabaseService()
else:
    print("📦 Using SQLite database")
    from .db_service_sqlite import DatabaseService
    db_service = DatabaseService()

# For backward compatibility - re-export everything
__all__ = ['db_service', 'DatabaseService']
