"""
Supabase/PostgreSQL Database Service using psycopg3
Better compatibility with Supabase session mode
"""
import psycopg
import psycopg_pool
import json
import os
import asyncio
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from utils.logger_config import logger

load_dotenv()

# Get database URL from environment
DATABASE_URL = os.getenv('DATABASE_URL')


class SupabaseDatabaseService:
    """Database service using Supabase/PostgreSQL with psycopg3"""
    
    def __init__(self):
        self.database_url = DATABASE_URL
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is not set!")
        # Don't log the full URL as it contains sensitive credentials
        logger.info("🔵 Supabase Database URL configured (credentials hidden)")
        self._pool: Optional[psycopg_pool.AsyncConnectionPool] = None
    
    async def _get_pool(self) -> psycopg_pool.AsyncConnectionPool:
        """Get or create connection pool with fallback to direct connections"""
        if self._pool is None:
            try:
                # Try to create a pool with better concurrency support
                self._pool = psycopg_pool.AsyncConnectionPool(
                    self.database_url,
                    min_size=1,  # Keep at least 1 connection ready
                    max_size=10,  # Allow up to 10 concurrent connections
                    max_idle=30,  # 30 seconds idle timeout
                    max_lifetime=300,  # 5 minutes max lifetime
                    timeout=10,  # 10 second connection timeout
                    max_waiting=20,  # Allow more waiting clients
                    reconnect_timeout=10,  # 10 seconds reconnect timeout
                    kwargs={
                        "autocommit": True,
                        "prepare_threshold": None,
                        "connect_timeout": 5,  # 5 second connect timeout
                    }
                )
                print(f"✅ Database pool created successfully")
            except Exception as e:
                print(f"❌ Failed to create database pool: {e}")
                # Create a mock pool that will use direct connections
                self._pool = None
                raise e
        return self._pool
    
    async def _get_direct_connection(self):
        """Get a direct connection as fallback"""
        try:
            conn = await psycopg.AsyncConnection.connect(
                self.database_url,
                autocommit=True,
                connect_timeout=5
            )
            return conn
        except Exception as e:
            print(f"❌ Failed to create direct connection: {e}")
            raise e
    
    async def _execute_with_retry(self, operation, max_retries=3, delay=0.5):
        """Execute database operation with retry logic and direct connection fallback"""
        for attempt in range(max_retries):
            try:
                return await operation()
            except (psycopg_pool.PoolTimeout, psycopg_pool.TooManyRequests, psycopg.OperationalError, psycopg.InterfaceError) as e:
                if attempt == max_retries - 1:
                    logger.warning(f"⚠️ Pool failed after {max_retries} attempts, trying direct connection: {e}")
                    # Try with direct connection as last resort
                    try:
                        return await self._execute_with_direct_connection(operation)
                    except Exception as direct_e:
                        logger.error(f"❌ Direct connection also failed: {direct_e}")
                        raise e
                logger.warning(f"⚠️ Database operation failed (attempt {attempt + 1}/{max_retries}): {e}")
                await asyncio.sleep(delay * (attempt + 1))  # Exponential backoff
            except Exception as e:
                logger.error(f"❌ Unexpected database error: {e}")
                raise e
    
    async def _execute_with_direct_connection(self, operation):
        """Execute operation with direct connection"""
        conn = await self._get_direct_connection()
        try:
            # Replace pool.connection() with direct connection
            return await operation(conn)
        finally:
            await conn.close()
    
    async def close(self):
        """Close database connection pool"""
        if self._pool:
            await self._pool.close()
            self._pool = None
    
    async def cleanup_connections(self):
        """Cleanup idle connections to prevent pool exhaustion"""
        if self._pool:
            try:
                # psycopg3 handles connection cleanup automatically
                print("🧹 Database connections cleaned up")
            except Exception as e:
                print(f"⚠️ Error cleaning up connections: {e}")
    
    async def get_connection_info(self):
        """Get current connection pool info for debugging"""
        if self._pool:
            return {
                "size": self._pool.get_stats().pool_size,
                "idle_size": self._pool.get_stats().pool_available,
                "closed": self._pool.closed
            }
        return None
    
    # =========================================================================
    # Canvas Operations
    # =========================================================================
    
    async def create_canvas(self, id: str, name: str, metadata: Optional[Dict[str, Any]] = None):
        """Create a new canvas"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO canvases (id, name, data, created_at, updated_at)
                    VALUES (%s, %s, %s, NOW(), NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        data = EXCLUDED.data,
                        updated_at = NOW()
                    """,
                    (id, name, json.dumps(metadata or {}))
                )
                await conn.commit()
    
    async def get_canvas_data(self, id: str) -> Optional[Dict[str, Any]]:
        """Get canvas data by ID with direct connection"""
        try:
            conn = await self._get_direct_connection()
            try:
                async with conn.cursor() as cur:
                    # Get canvas data
                    await cur.execute(
                        "SELECT id, name, data, created_at, updated_at FROM canvases WHERE id = %s",
                        (id,)
                    )
                    row = await cur.fetchone()
                    if row:
                        # Get sessions for this canvas
                        print(f"🔍 get_canvas_data: Getting sessions for canvas_id: {id}")
                        sessions = await self.list_sessions(canvas_id=id)
                        print(f"🔍 get_canvas_data: Received {len(sessions)} sessions")
                        
                        return {
                            "id": row[0],
                            "name": row[1],
                            "data": json.loads(row[2]) if row[2] else {},
                            "sessions": sessions,
                            "created_at": row[3],
                            "updated_at": row[4]
                        }
                    return None
            finally:
                await conn.close()
        except Exception as e:
            print(f"❌ Error getting canvas data: {e}")
            return None
    
    async def update_canvas_data(self, id: str, data: Dict[str, Any]):
        """Update canvas data with direct connection"""
        try:
            conn = await self._get_direct_connection()
            try:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "UPDATE canvases SET data = %s, updated_at = NOW() WHERE id = %s",
                        (json.dumps(data), id)
                    )
                    await conn.commit()
            finally:
                await conn.close()
        except Exception as e:
            print(f"❌ Error updating canvas data: {e}")
            raise e
    
    async def save_canvas_data(self, id: str, data: str, thumbnail: Optional[str] = None):
        """Save canvas data (alias for update_canvas_data for compatibility)"""
        try:
            data_dict = json.loads(data) if isinstance(data, str) else data
            await self.update_canvas_data(id, data_dict)
        except json.JSONDecodeError:
            # If data is not JSON, store it as a string
            try:
                conn = await self._get_direct_connection()
                try:
                    async with conn.cursor() as cur:
                        await cur.execute(
                            "UPDATE canvases SET data = %s, updated_at = NOW() WHERE id = %s",
                            (data, id)
                        )
                        await conn.commit()
                finally:
                    await conn.close()
            except Exception as e:
                print(f"❌ Error saving canvas data: {e}")
                raise e
    
    async def list_canvases(self) -> List[Dict[str, Any]]:
        """List all canvases with error handling for invalid data
        
        Returns:
            List of canvas dictionaries with metadata about skipped canvases if any
        """
        async def _list_operation():
            try:
                pool = await self._get_pool()
                async with pool.connection() as conn:
                    async with conn.cursor() as cur:
                        await cur.execute(
                            "SELECT id, name, data, created_at, updated_at FROM canvases ORDER BY updated_at DESC"
                        )
                        rows = await cur.fetchall()
                        return rows
            except (psycopg_pool.PoolTimeout, psycopg_pool.TooManyRequests, psycopg.OperationalError, psycopg.InterfaceError) as e:
                # Fallback to direct connection
                logger.warning(f"⚠️ Pool connection failed, trying direct connection: {e}")
                conn = await self._get_direct_connection()
                try:
                    async with conn.cursor() as cur:
                        await cur.execute(
                            "SELECT id, name, data, created_at, updated_at FROM canvases ORDER BY updated_at DESC"
                        )
                        rows = await cur.fetchall()
                        return rows
                finally:
                    await conn.close()
        
        try:
            rows = await self._execute_with_retry(_list_operation)
        except Exception as e:
            logger.error(f"❌ Failed to fetch canvases from database: {e}")
            logger.exception("Database error:")
            # Return empty list instead of crashing
            return []
        
        # Safety check: ensure rows is a valid iterable
        if rows is None:
            logger.warning("⚠️ Database returned None for canvases, returning empty list")
            return []
        
        if not isinstance(rows, (list, tuple)):
            logger.warning(f"⚠️ Unexpected rows type: {type(rows)}, returning empty list")
            return []
        
        canvases = []
        skipped_count = 0
        skipped_ids = []
        
        for row in rows:
            try:
                # Safety check: ensure row has required fields
                if not row or len(row) < 5:
                    logger.warning(f"⚠️ Invalid row structure: {row}, skipping")
                    skipped_count += 1
                    continue
                
                # ✅ FIX: Handle invalid JSON gracefully
                canvas_data = {}
                if row[2]:
                    try:
                        canvas_data = json.loads(row[2]) if isinstance(row[2], str) else row[2]
                    except (json.JSONDecodeError, TypeError) as e:
                        logger.warning(f"⚠️ Invalid JSON in canvas {row[0]}: {e}")
                        canvas_data = {}
                
                # Generate thumbnail from the first video or image in the canvas
                # Skip base64 data URLs (placeholders) - they should not be used as thumbnails
                # Prefer Supabase URLs over relative URLs
                def is_valid_thumbnail_url(url: str) -> bool:
                    """Check if URL is valid for thumbnail (not a base64 data URL)"""
                    if not url or not isinstance(url, str):
                        return False
                    # Skip base64 data URLs (placeholders)
                    if url.startswith('data:image/'):
                        return False
                    return True
                
                def get_url_priority(url: str) -> int:
                    """Get priority for URL (higher = better). Supabase URLs > relative URLs > CDN URLs"""
                    if not url or not isinstance(url, str):
                        return 0
                    if url.startswith('https://') and 'supabase.co' in url:
                        return 3  # Highest priority
                    if url.startswith('/api/file/'):
                        return 2  # Medium priority
                    if url.startswith('https://'):
                        return 1  # CDN URLs
                    return 0
                
                thumbnail = None
                thumbnail_priority = 0
                
                if canvas_data.get('files'):
                    files = canvas_data['files']
                    # First try to find a video file (prefer Supabase URLs)
                    for filename, file_data in files.items():
                        if not isinstance(file_data, dict):
                            continue
                        if (file_data.get('mimeType', '').startswith('video/') or 
                            file_data.get('mimeType', '') == 'application/octet-stream' and 
                            (filename.endswith('.mp4') or filename.endswith('.webm') or filename.endswith('.ogg'))):
                            candidate_url = file_data.get('dataURL')
                            if is_valid_thumbnail_url(candidate_url):
                                priority = get_url_priority(candidate_url)
                                if priority > thumbnail_priority:
                                    thumbnail = candidate_url
                                    thumbnail_priority = priority
                    
                    # If no video found, look for image files (prefer Supabase URLs)
                    for filename, file_data in files.items():
                        if not isinstance(file_data, dict):
                            continue
                        if file_data.get('mimeType', '').startswith('image/'):
                            candidate_url = file_data.get('dataURL')
                            if is_valid_thumbnail_url(candidate_url):
                                priority = get_url_priority(candidate_url)
                                if priority > thumbnail_priority:
                                    thumbnail = candidate_url
                                    thumbnail_priority = priority
                
                canvases.append({
                    "id": row[0],
                    "name": row[1],
                    "data": canvas_data,
                    "created_at": row[3],
                    "updated_at": row[4],
                    "thumbnail": thumbnail
                })
            except Exception as e:
                # ✅ FIX: Skip problematic canvases instead of failing entire request
                skipped_count += 1
                skipped_ids.append(row[0] if row else 'unknown')
                logger.error(f"❌ Error processing canvas {row[0] if row else 'unknown'}: {e}")
                logger.exception("Canvas processing error:")
                # Continue with other canvases
                continue
        
        # Log summary if any canvases were skipped
        if skipped_count > 0:
            logger.warning(f"⚠️ Skipped {skipped_count} problematic canvas(es): {', '.join(skipped_ids[:5])}{'...' if len(skipped_ids) > 5 else ''}")
        
        return canvases
    
    async def delete_canvas(self, id: str):
        """Delete a canvas"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM canvases WHERE id = %s", (id,))
                await conn.commit()
    
    async def rename_canvas(self, id: str, name: str):
        """Rename a canvas"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE canvases SET name = %s, updated_at = NOW() WHERE id = %s",
                    (name, id)
                )
                await conn.commit()
    
    # =========================================================================
    # Chat Session Operations
    # =========================================================================
    
    async def create_chat_session(self, session_id: str, model: str = None, provider: str = None, canvas_id: str = None, title: str = None, metadata: Optional[Dict[str, Any]] = None):
        """Create a new chat session with compatibility for different calling patterns"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                # Handle different calling patterns
                if metadata is None:
                    metadata = {}
                
                # Add model, provider, and title to metadata if provided
                if model:
                    metadata['model'] = model
                if provider:
                    metadata['provider'] = provider
                if title:
                    metadata['title'] = title
                
                await cur.execute(
                    """
                    INSERT INTO chat_sessions (id, canvas_id, title, model, provider, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, NOW(), NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        canvas_id = EXCLUDED.canvas_id,
                        title = EXCLUDED.title,
                        model = EXCLUDED.model,
                        provider = EXCLUDED.provider,
                        updated_at = NOW()
                    """,
                    (session_id, canvas_id, title, model, provider)
                )
                await conn.commit()
    
    async def get_chat_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get chat history for a session with direct connection"""
        try:
            conn = await self._get_direct_connection()
            try:
                async with conn.cursor() as cur:
                    # Try to get the actual column names first
                    await cur.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'chat_messages' 
                        ORDER BY ordinal_position
                    """)
                    columns = [row[0] for row in await cur.fetchall()]
                    print(f"📋 Available columns in chat_messages: {columns}")
                    
                    # Use the actual column names
                    if 'content' in columns:
                        await cur.execute(
                            """
                            SELECT id, role, content, created_at, updated_at
                            FROM chat_messages
                            WHERE session_id = %s
                            ORDER BY created_at ASC
                            """,
                            (session_id,)
                        )
                    else:
                        # Fallback to available columns
                        await cur.execute(
                            """
                            SELECT id, role, message, created_at, updated_at
                            FROM chat_messages
                            WHERE session_id = %s
                            ORDER BY created_at ASC
                            """,
                            (session_id,)
                        )
                    
                    rows = await cur.fetchall()
                    return [
                        {
                            "id": row[0],
                            "role": row[1],
                            "content": json.loads(row[2]) if row[2] and row[2].startswith('{') else {"text": row[2] or ""},
                            "created_at": row[3],
                            "updated_at": row[4]
                        }
                        for row in rows
                    ]
            finally:
                await conn.close()
        except Exception as e:
            print(f"❌ Error getting chat history: {e}")
            return []
    
    async def add_chat_message(self, session_id: str, role: str, content: Dict[str, Any]):
        """Add a message to chat history with retry and fallback"""
        async def operation():
            pool = await self._get_pool()
            async with pool.connection() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        """
                        INSERT INTO chat_messages (session_id, role, message, created_at, updated_at)
                        VALUES (%s, %s, %s, NOW(), NOW())
                        """,
                        (session_id, role, json.dumps(content))
                    )
                    await conn.commit()
        
        # Use retry with fallback to direct connection
        try:
            await self._execute_with_retry(operation)
        except (psycopg_pool.TooManyRequests, psycopg_pool.PoolTimeout) as e:
            # Fallback to direct connection if pool is exhausted
            logger.warning(f"⚠️ Pool exhausted, using direct connection: {e}")
            conn = await self._get_direct_connection()
            try:
                async with conn.cursor() as cur:
                    await cur.execute(
                        """
                        INSERT INTO chat_messages (session_id, role, message, created_at, updated_at)
                        VALUES (%s, %s, %s, NOW(), NOW())
                        """,
                        (session_id, role, json.dumps(content))
                    )
                    await conn.commit()
            finally:
                await conn.close()
    
    async def create_message(self, session_id: str, role: str, message: str):
        """Create a message (alias for add_chat_message for compatibility)"""
        # Convert string message to dict format
        content = {"text": message}
        await self.add_chat_message(session_id, role, content)
    
    async def get_chat_sessions(self, canvas_id: str) -> List[Dict[str, Any]]:
        """Get all chat sessions for a canvas"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    SELECT id, canvas_id, title, model, provider, created_at, updated_at
                    FROM chat_sessions
                    WHERE canvas_id = %s
                    ORDER BY updated_at DESC
                    """,
                    (canvas_id,)
                )
                rows = await cur.fetchall()
                return [
                    {
                        "id": row[0],
                        "canvas_id": row[1],
                        "title": row[2],
                        "model": row[3],
                        "provider": row[4],
                        "metadata": {
                            "title": row[2],
                            "model": row[3],
                            "provider": row[4]
                        },
                        "created_at": row[5],
                        "updated_at": row[6]
                    }
                    for row in rows
                ]
    
    async def list_sessions(self, canvas_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List chat sessions, optionally filtered by canvas_id"""
        try:
            print(f"🔍 list_sessions called with canvas_id: {canvas_id}")
            conn = await self._get_direct_connection()
            try:
                async with conn.cursor() as cur:
                    # First, check if the table exists
                    await cur.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_name = 'chat_sessions'
                        )
                    """)
                    table_exists = await cur.fetchone()
                    print(f"🔍 chat_sessions table exists: {table_exists[0] if table_exists else False}")
                    
                    if not table_exists or not table_exists[0]:
                        print("⚠️ chat_sessions table does not exist")
                        return []
                    
                    if canvas_id:
                        print(f"🔍 Querying sessions for canvas_id: {canvas_id}")
                        await cur.execute(
                            """
                            SELECT id, canvas_id, title, model, provider, created_at, updated_at
                            FROM chat_sessions
                            WHERE canvas_id = %s
                            ORDER BY updated_at DESC
                            """,
                            (canvas_id,)
                        )
                    else:
                        print("🔍 Querying all sessions")
                        await cur.execute(
                            """
                            SELECT id, canvas_id, title, model, provider, created_at, updated_at
                            FROM chat_sessions
                            ORDER BY updated_at DESC
                            """
                        )
                    rows = await cur.fetchall()
                    print(f"🔍 Found {len(rows)} sessions")
                    
                    sessions = [
                        {
                            "id": row[0],
                            "canvas_id": row[1],
                            "title": row[2],
                            "model": row[3],
                            "provider": row[4],
                            "created_at": row[5],
                            "updated_at": row[6]
                        }
                        for row in rows
                    ]
                    print(f"🔍 Returning sessions: {sessions}")
                    return sessions
            finally:
                await conn.close()
        except Exception as e:
            print(f"⚠️ Error fetching sessions: {e}")
            # Return empty list if sessions table doesn't exist or connection fails
            return []
    
    # =========================================================================
    # Template Operations
    # =========================================================================
    
    async def get_templates(self) -> List[Dict[str, Any]]:
        """Get all templates"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    SELECT id, name, description, prompt_template, negative_prompt,
                           supports_input_images, max_input_images, category, created_at, updated_at
                    FROM templates
                    ORDER BY created_at DESC
                    """
                )
                rows = await cur.fetchall()
                return [
                    {
                        "id": row[0],
                        "name": row[1],
                        "description": row[2],
                        "prompt_template": row[3],
                        "negative_prompt": row[4],
                        "supports_input_images": row[5],
                        "max_input_images": row[6],
                        "category": row[7],
                        "created_at": row[8],
                        "updated_at": row[9]
                    }
                    for row in rows
                ]
    
    async def create_template(self, template_data: Dict[str, Any]):
        """Create a new template"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO templates (id, name, description, prompt_template, negative_prompt,
                                         supports_input_images, max_input_images, category, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                    """,
                    (
                        template_data["id"],
                        template_data["name"],
                        template_data["description"],
                        template_data["prompt_template"],
                        template_data.get("negative_prompt"),
                        template_data.get("supports_input_images", False),
                        template_data.get("max_input_images", 0),
                        template_data.get("category", "general")
                    )
                )
                await conn.commit()
    
    async def get_user_templates(self, user_id: str = None) -> List[Dict[str, Any]]:
        """Get user's custom templates"""
        try:
            conn = await self._get_direct_connection()
            try:
                async with conn.cursor() as cur:
                    # Check if user_templates table exists
                    await cur.execute(
                        """
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_schema = 'public' 
                            AND table_name = 'user_templates'
                        )
                        """
                    )
                    table_exists = await cur.fetchone()
                    
                    if not table_exists or not table_exists[0]:
                        print("ℹ️  user_templates table doesn't exist yet - returning empty list")
                        return []
                    
                    await cur.execute(
                        """
                        SELECT id, name, description, thumbnail, canvas_id, session_id, 
                               messages, canvas_data, category, tags, is_public, 
                               usage_count, created_at, updated_at
                        FROM user_templates 
                        ORDER BY created_at DESC
                        """
                    )
                    rows = await cur.fetchall()
                    
                    # Format for template API
                    templates = []
                    for row in rows:
                        # Parse canvas_data to get template configuration
                        canvas_data = {}
                        if row[7]:  # canvas_data column
                            try:
                                canvas_data = json.loads(row[7])
                            except:
                                canvas_data = {}
                        
                        # Parse tags
                        tags = []
                        if row[9]:  # tags column
                            try:
                                tags = json.loads(row[9])
                            except:
                                tags = []
                        
                        template = {
                            "id": row[0],
                            "name": row[1],
                            "description": row[2] or "",
                            "thumbnail": row[3] or "",
                            "canvas_id": row[4],
                            "session_id": row[5],
                            "messages": row[6] or "[]",
                            "canvas_data": canvas_data,
                            "category": row[8] or "User Created",
                            "tags": tags,
                            "is_public": row[10] or False,
                            "usage_count": row[11] or 0,
                            "created_at": row[12],
                            "updated_at": row[13],
                            "model": canvas_data.get("model", "custom"),
                            "provider": canvas_data.get("provider", "user"),
                            "workflow": canvas_data.get("workflow", {})
                        }
                        templates.append(template)
                    
                    return templates
            finally:
                await conn.close()
        except Exception as e:
            print(f"⚠️ Error fetching user templates: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    async def get_template_assets(self, template_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Get template assets/gallery images"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                # Try to get assets from a template_assets table if it exists
                try:
                    await cur.execute(
                        """
                        SELECT id, template_id, template_name, file_path, file_type, 
                               original_prompt, final_prompt, model, provider, width, height, 
                               storage_url, storage_bucket, storage_path, created_at
                        FROM template_assets
                        WHERE template_id = %s
                        ORDER BY created_at DESC
                        LIMIT %s OFFSET %s
                        """,
                        (template_id, limit, offset)
                    )
                    rows = await cur.fetchall()
                    return [
                        {
                            "id": row[0],
                            "template_id": row[1],
                            "template_name": row[2],
                            "file_path": row[3],
                            "file_type": row[4],
                            "original_prompt": row[5],
                            "final_prompt": row[6],
                            "model": row[7],
                            "provider": row[8],
                            "width": row[9],
                            "height": row[10],
                            "storage_url": row[11],
                            "storage_bucket": row[12],
                            "storage_path": row[13],
                            "created_at": row[14]
                        }
                        for row in rows
                    ]
                except Exception:
                    # If template_assets table doesn't exist, return empty list
                    return []
    
    async def get_template_assets_by_filename(self, filename: str) -> List[Dict[str, Any]]:
        """Get template assets by filename"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                try:
                    await cur.execute(
                        """
                        SELECT id, template_id, template_name, file_path, file_type, 
                               original_prompt, final_prompt, model, provider, width, height, 
                               storage_url, storage_bucket, storage_path, created_at
                        FROM template_assets
                        WHERE file_path = %s
                        ORDER BY created_at DESC
                        LIMIT 1
                        """,
                        (filename,)
                    )
                    rows = await cur.fetchall()
                    return [
                        {
                            "id": row[0],
                            "template_id": row[1],
                            "template_name": row[2],
                            "file_path": row[3],
                            "file_type": row[4],
                            "original_prompt": row[5],
                            "final_prompt": row[6],
                            "model": row[7],
                            "provider": row[8],
                            "width": row[9],
                            "height": row[10],
                            "storage_url": row[11],
                            "storage_bucket": row[12],
                            "storage_path": row[13],
                            "created_at": row[14]
                        }
                        for row in rows
                    ]
                except Exception:
                    # If template_assets table doesn't exist, return empty list
                    return []
    
    async def get_template_asset_count(self, template_id: str) -> int:
        """Get total count of template assets"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                try:
                    await cur.execute(
                        "SELECT COUNT(*) FROM template_assets WHERE template_id = %s",
                        (template_id,)
                    )
                    result = await cur.fetchone()
                    return result[0] if result else 0
                except Exception:
                    # If template_assets table doesn't exist, return 0
                    return 0
    
    async def save_template_asset(self, asset_id: str, template_id: str, template_name: str, 
                                 file_path: str, original_prompt: str, final_prompt: str, 
                                 model: str, provider: str, canvas_id: str = None, 
                                 session_id: str = None, file_type: str = 'image', 
                                 thumbnail_path: str = None, width: int = None, height: int = None,
                                 storage_url: str = None, storage_bucket: str = 'images', 
                                 storage_path: str = None):
        """Save a template asset to the database with Supabase Storage support"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO template_assets (
                        id, template_id, template_name, file_path, file_type,
                        original_prompt, final_prompt, model, provider,
                        canvas_id, session_id, thumbnail_path, width, height,
                        storage_url, storage_bucket, storage_path,
                        created_at, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        template_name = EXCLUDED.template_name,
                        file_path = EXCLUDED.file_path,
                        file_type = EXCLUDED.file_type,
                        original_prompt = EXCLUDED.original_prompt,
                        final_prompt = EXCLUDED.final_prompt,
                        model = EXCLUDED.model,
                        provider = EXCLUDED.provider,
                        canvas_id = EXCLUDED.canvas_id,
                        session_id = EXCLUDED.session_id,
                        thumbnail_path = EXCLUDED.thumbnail_path,
                        width = EXCLUDED.width,
                        height = EXCLUDED.height,
                        storage_url = EXCLUDED.storage_url,
                        storage_bucket = EXCLUDED.storage_bucket,
                        storage_path = EXCLUDED.storage_path,
                        updated_at = NOW()
                    """,
                    (asset_id, template_id, template_name, file_path, file_type,
                     original_prompt, final_prompt, model, provider,
                     canvas_id, session_id, thumbnail_path, width, height,
                     storage_url, storage_bucket, storage_path)
                )
                await conn.commit()
    
    # =========================================================================
    # ComfyUI Workflow Operations
    # =========================================================================
    
    async def create_comfy_workflow(
        self,
        name: str,
        description: str,
        workflow_data: str,
        provider: str = "comfyui",
        template_name: Optional[str] = None
    ) -> int:
        """Create a ComfyUI workflow and return its ID"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO comfy_workflows (name, description, api_json, provider, template_name)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (name, description, workflow_data, provider, template_name)
                )
                result = await cur.fetchone()
                await conn.commit()
                return result[0] if result else 0
    
    async def list_comfy_workflows(self) -> List[Dict[str, Any]]:
        """List all ComfyUI workflows"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    SELECT id, name, description, api_json, provider, template_name, created_at, updated_at
                    FROM comfy_workflows
                    ORDER BY created_at DESC
                    """
                )
                rows = await cur.fetchall()
                return [
                    {
                        "id": row[0],
                        "name": row[1],
                        "description": row[2],
                        "api_json": row[3],
                        "provider": row[4],
                        "template_name": row[5],
                        "created_at": row[6],
                        "updated_at": row[7]
                    }
                    for row in rows
                ]
    
    async def delete_comfy_workflow(self, id: int):
        """Delete a ComfyUI workflow"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM comfy_workflows WHERE id = %s", (id,))
                await conn.commit()
    
    async def get_comfy_workflow(self, id: int) -> Dict[str, Any]:
        """Get a specific ComfyUI workflow"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    SELECT id, name, description, api_json, provider, template_name, created_at, updated_at
                    FROM comfy_workflows
                    WHERE id = %s
                    """,
                    (id,)
                )
                row = await cur.fetchone()
                if row:
                    return {
                        "id": row[0],
                        "name": row[1],
                        "description": row[2],
                        "api_json": row[3],
                        "provider": row[4],
                        "template_name": row[5],
                        "created_at": row[6],
                        "updated_at": row[7]
                    }
                return {}
    
    # =========================================================================
    # File Operations
    # =========================================================================
    
    async def save_file(self, file_path: str, file_data: bytes, metadata: Optional[Dict[str, Any]] = None):
        """Save file data"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO files (path, data, metadata, created_at, updated_at)
                    VALUES (%s, %s, %s, NOW(), NOW())
                    ON CONFLICT (path) DO UPDATE SET
                        data = EXCLUDED.data,
                        metadata = EXCLUDED.metadata,
                        updated_at = NOW()
                    """,
                    (file_path, file_data, json.dumps(metadata or {}))
                )
                await conn.commit()
    
    async def get_file(self, file_path: str) -> Optional[bytes]:
        """Get file data"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT data FROM files WHERE path = %s",
                    (file_path,)
                )
                row = await cur.fetchone()
                return row[0] if row else None
    
    async def delete_file(self, file_path: str):
        """Delete file"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM files WHERE path = %s", (file_path,))
                await conn.commit()
    
    # =========================================================================
    # User Template Operations
    # =========================================================================
    
    async def create_user_template(self, template_id: str, name: str, description: str = None, 
                                 thumbnail: str = None, canvas_id: str = None, session_id: str = None,
                                 messages: str = None, canvas_data: str = None,
                                 category: str = None, tags: List[str] = None, is_public: bool = False):
        """Create a user template"""
        pool = await self._get_pool()
        
        # Convert messages to JSON string if it's a list
        if isinstance(messages, list):
            messages = json.dumps(messages)
        
        # Convert canvas_data to JSON string if it's a dict
        if isinstance(canvas_data, dict):
            canvas_data = json.dumps(canvas_data)
        
        # Convert tags to JSON string if it's a list
        tags_json = json.dumps(tags or [])
        
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO user_templates (id, name, description, thumbnail, canvas_id, session_id, 
                                               messages, canvas_data, category, tags, is_public, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        thumbnail = EXCLUDED.thumbnail,
                        canvas_id = EXCLUDED.canvas_id,
                        session_id = EXCLUDED.session_id,
                        messages = EXCLUDED.messages,
                        canvas_data = EXCLUDED.canvas_data,
                        category = EXCLUDED.category,
                        tags = EXCLUDED.tags,
                        is_public = EXCLUDED.is_public,
                        updated_at = NOW()
                    """,
                    (template_id, name, description, thumbnail, canvas_id, session_id, 
                     messages, canvas_data, category, tags_json, is_public)
                )
                await conn.commit()
    
    async def delete_user_template(self, template_id: str):
        """Delete a user template"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM user_templates WHERE id = %s", (template_id,))
                await conn.commit()
    
    async def delete_template_asset(self, asset_id: str):
        """Delete a template asset"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM template_assets WHERE id = %s", (asset_id,))
                await conn.commit()
    
    # =========================================================================
    async def get_canvas_metadata(self, canvas_id: str) -> Optional[Dict[str, Any]]:
        """Get canvas metadata from canvases table"""
        pool = await self._get_pool()
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                try:
                    await cur.execute(
                        """
                        SELECT metadata FROM canvases WHERE id = %s
                        """,
                        (canvas_id,)
                    )
                    row = await cur.fetchone()
                    if row and row[0]:
                        return json.loads(row[0])
                    return None
                except Exception as e:
                    print(f"❌ Error getting canvas metadata: {e}")
                    return None

    # Health Check
    # =========================================================================
    
    async def health_check(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            pool = await self._get_pool()
            async with pool.connection() as conn:
                async with conn.cursor() as cur:
                    await cur.execute("SELECT 1")
                    await cur.fetchone()
            
            return {
                "status": "healthy",
                "pool_size": self._pool.get_stats().pool_size if self._pool else 0,
                "pool_available": self._pool.get_stats().pool_available if self._pool else 0
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
