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
DATABASE_ORM = os.getenv('DATABASE_ORM', 'raw').lower()  # 'raw' or 'sqlalchemy'

# Import the appropriate service
if DATABASE_TYPE == 'supabase':
    # Check if required Supabase env vars are set
    database_url = os.getenv('DATABASE_URL', '')
    # Check if it's a real URL (not the placeholder)
    if database_url and 'your-project.supabase.co' not in database_url:
        if DATABASE_ORM == 'sqlalchemy':
            print("🔵 Using Supabase (PostgreSQL) database with SQLAlchemy + psycopg3")
            from .db_service_sqlalchemy import SupabaseDatabaseService as DatabaseService
        else:
            print("🔵 Using Supabase (PostgreSQL) database with psycopg3")
            from .db_service_supabase_psycopg3 import SupabaseDatabaseService as DatabaseService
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
