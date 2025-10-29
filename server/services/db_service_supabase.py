"""
Supabase/PostgreSQL Database Service
Uses asyncpg for async PostgreSQL operations
"""
import asyncpg
import json
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Get database URL from environment
DATABASE_URL = os.getenv('DATABASE_URL')


class SupabaseDatabaseService:
    """Database service using Supabase/PostgreSQL with asyncpg"""
    
    def __init__(self):
        self.database_url = DATABASE_URL
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is not set!")
        print(f"🔵 Supabase Database URL configured: {self.database_url[:50]}...")
        self._pool: Optional[asyncpg.Pool] = None
    
    async def _get_pool(self) -> asyncpg.Pool:
        """Get or create connection pool"""
        if self._pool is None:
            import ssl
            # Create SSL context for Supabase
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            self._pool = await asyncpg.create_pool(
                self.database_url,
                min_size=1,
                max_size=5,  # Reduced to avoid Supabase session mode limits
                command_timeout=60,
                ssl=ssl_context,
                max_queries=50000,  # Add query limit
                max_inactive_connection_lifetime=60.0,  # Close idle connections after 1 minute
                # max_connection_lifetime=300.0  # Close connections after 5 minutes
            )
        return self._pool
    
    async def close(self):
        """Close database connection pool"""
        if self._pool:
            await self._pool.close()
            self._pool = None
    
    async def cleanup_connections(self):
        """Cleanup idle connections to prevent pool exhaustion"""
        if self._pool:
            try:
                # Force cleanup of idle connections
                await self._pool.expire_connections()
                print("🧹 Database connections cleaned up")
            except Exception as e:
                print(f"⚠️ Error cleaning up connections: {e}")
    
    async def get_connection_info(self):
        """Get current connection pool info for debugging"""
        if self._pool:
            return {
                "size": self._pool.get_size(),
                "idle_size": self._pool.get_idle_size(),
                "closed": self._pool.is_closed()
            }
        return None
    
    # =========================================================================
    # Canvas Operations
    # =========================================================================
    
    async def create_canvas(self, id: str, name: str, metadata: Optional[Dict[str, Any]] = None):
        """Create a new canvas with optional metadata"""
        pool = await self._get_pool()
        metadata_json = json.dumps(metadata or {})
        
        # Initialize with empty Excalidraw data structure
        initial_data = json.dumps({
            "elements": [],
            "appState": {},
            "files": {}
        })
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO canvases (id, name, data, is_public, share_id, cover_image, share_settings, metadata)
                VALUES ($1, $2, $3::jsonb, FALSE, NULL, '', '{}', $4::jsonb)
                """,
                id, name, initial_data, metadata_json
            )
    
    async def get_canvas_metadata(self, canvas_id: str) -> Optional[Dict[str, Any]]:
        """Get canvas metadata"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT metadata FROM canvases WHERE id = $1",
                canvas_id
            )
            if row and row['metadata']:
                return json.loads(row['metadata']) if isinstance(row['metadata'], str) else row['metadata']
            return {}
    
    async def list_canvases(self) -> List[Dict[str, Any]]:
        """Get all canvases"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, name, description, thumbnail, data, metadata, created_at, updated_at
                FROM canvases
                ORDER BY updated_at DESC
                """
            )
            
            results = []
            for row in rows:
                canvas = dict(row)
                # Parse JSON fields
                if canvas.get('data'):
                    try:
                        canvas['data'] = json.loads(canvas['data']) if isinstance(canvas['data'], str) else canvas['data']
                    except:
                        canvas['data'] = None
                
                if canvas.get('metadata'):
                    try:
                        canvas['metadata'] = json.loads(canvas['metadata']) if isinstance(canvas['metadata'], str) else canvas['metadata']
                    except:
                        canvas['metadata'] = {}
                
                results.append(canvas)
            
            return results
    
    async def get_canvas(self, canvas_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific canvas by ID"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM canvases WHERE id = $1",
                canvas_id
            )
            if row:
                canvas = dict(row)
                # Parse JSON fields
                if canvas.get('data'):
                    canvas['data'] = json.loads(canvas['data']) if isinstance(canvas['data'], str) else canvas['data']
                if canvas.get('metadata'):
                    canvas['metadata'] = json.loads(canvas['metadata']) if isinstance(canvas['metadata'], str) else canvas['metadata']
                return canvas
            return None
    
    async def update_canvas(self, canvas_id: str, **kwargs):
        """Update canvas fields"""
        pool = await self._get_pool()
        
        # Build dynamic update query
        set_clauses = []
        values = []
        param_count = 1
        
        for key, value in kwargs.items():
            if value is not None:
                if key in ['data', 'metadata'] and isinstance(value, dict):
                    value = json.dumps(value)
                set_clauses.append(f"{key} = ${param_count}")
                values.append(value)
                param_count += 1
        
        if not set_clauses:
            return
        
        values.append(canvas_id)
        query = f"""
            UPDATE canvases 
            SET {', '.join(set_clauses)}
            WHERE id = ${param_count}
        """
        
        async with pool.acquire() as conn:
            await conn.execute(query, *values)
    
    async def delete_canvas(self, canvas_id: str):
        """Delete a canvas"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute("DELETE FROM canvases WHERE id = $1", canvas_id)
    
    async def save_canvas_data(self, id: str, data: str, thumbnail: Optional[str] = None):
        """Save canvas data (updates existing canvas)"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE canvases 
                SET data = $1::jsonb, 
                    thumbnail = COALESCE($2, thumbnail), 
                    updated_at = NOW()
                WHERE id = $3
                """,
                data, thumbnail, id
            )
    
    async def get_canvas_data(self, id: str) -> Optional[Dict[str, Any]]:
        """Get canvas data with sessions"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT data, name, is_public, share_id, cover_image FROM canvases WHERE id = $1",
                id
            )
            
            if not row:
                return None
            
            # Get sessions for this canvas
            sessions = await self.list_sessions(id)
            
            # Parse data if it's a string
            data = row['data']
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                except:
                    data = None
            
            # Ensure proper Excalidraw data structure
            if not data or not isinstance(data, dict):
                data = {
                    "elements": [],
                    "appState": {},
                    "files": {}
                }
            else:
                # Ensure all required fields exist
                if "elements" not in data:
                    data["elements"] = []
                if "appState" not in data:
                    data["appState"] = {}
                if "files" not in data:
                    data["files"] = {}
            
            return {
                'data': data,
                'name': row['name'],
                'sessions': sessions or [],
                'is_public': row['is_public'],
                'share_id': row['share_id'],
                'cover_image': row['cover_image']
            }
    
    async def rename_canvas(self, id: str, name: str):
        """Rename a canvas"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE canvases SET name = $1, updated_at = NOW() WHERE id = $2",
                name, id
            )
    
    async def share_canvas(self, id: str, is_public: bool, share_id: Optional[str] = None, 
                          share_settings: Optional[Dict[str, Any]] = None):
        """Share or unshare a canvas"""
        pool = await self._get_pool()
        share_settings_json = json.dumps(share_settings or {})
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE canvases 
                SET is_public = $1, share_id = $2, share_settings = $3::jsonb, updated_at = NOW()
                WHERE id = $4
                """,
                is_public, share_id, share_settings_json, id
            )
    
    async def get_shared_canvas(self, share_id: str) -> Optional[Dict[str, Any]]:
        """Get a shared canvas by share ID"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT id, name, description, thumbnail, data, share_settings, created_at, updated_at
                FROM canvases 
                WHERE share_id = $1 AND is_public = TRUE
                """,
                share_id
            )
            if row:
                canvas = dict(row)
                
                # Parse and ensure proper data structure
                data = canvas.get('data')
                if isinstance(data, str):
                    try:
                        data = json.loads(data)
                    except:
                        data = None
                
                # Ensure proper Excalidraw data structure
                if not data or not isinstance(data, dict):
                    data = {
                        "elements": [],
                        "appState": {},
                        "files": {}
                    }
                else:
                    if "elements" not in data:
                        data["elements"] = []
                    if "appState" not in data:
                        data["appState"] = {}
                    if "files" not in data:
                        data["files"] = {}
                
                canvas['data'] = data
                
                if canvas.get('share_settings'):
                    canvas['share_settings'] = json.loads(canvas['share_settings']) if isinstance(canvas['share_settings'], str) else canvas['share_settings']
                return canvas
            return None
    
    async def list_public_canvases(self):
        """List all public canvases"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, name, description, thumbnail, share_id, created_at, updated_at
                FROM canvases
                WHERE is_public = TRUE
                ORDER BY updated_at DESC
                """
            )
            return [dict(row) for row in rows]
    
    # =========================================================================
    # Chat Session Operations
    # =========================================================================
    
    async def create_chat_session(self, id: str, model: str, provider: str,
                                   canvas_id: str, title: Optional[str] = None):
        """Create a new chat session"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO chat_sessions (id, canvas_id, title, model, provider)
                VALUES ($1, $2, $3, $4, $5)
                """,
                id, canvas_id, title or "", model, provider
            )
    
    async def get_chat_sessions(self, canvas_id: str) -> List[Dict[str, Any]]:
        """Get all chat sessions for a canvas"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT * FROM chat_sessions 
                WHERE canvas_id = $1 
                ORDER BY updated_at DESC
                """,
                canvas_id
            )
            return [dict(row) for row in rows]
    
    async def get_chat_messages(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all messages for a chat session"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT * FROM chat_messages 
                WHERE session_id = $1 
                ORDER BY id ASC
                """,
                session_id
            )
            return [dict(row) for row in rows]
    
    async def add_chat_message(self, session_id: str, role: str, message: str):
        """Add a message to a chat session"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO chat_messages (session_id, role, message)
                VALUES ($1, $2, $3)
                """,
                session_id, role, message
            )
            
            # Update session's updated_at
            await conn.execute(
                "UPDATE chat_sessions SET updated_at = NOW() WHERE id = $1",
                session_id
            )
    
    async def create_message(self, session_id: str, role: str, message: str):
        """Create a message (alias for add_chat_message for compatibility)"""
        await self.add_chat_message(session_id, role, message)
    
    async def get_chat_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get chat history for a session (parses message JSON like SQLite version)"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT role, message, id
                FROM chat_messages
                WHERE session_id = $1
                ORDER BY id ASC
                """,
                session_id
            )
            
            messages = []
            for row in rows:
                if row['message']:
                    try:
                        # Parse the JSON string stored in message column
                        msg = json.loads(row['message']) if isinstance(row['message'], str) else row['message']
                        messages.append(msg)
                    except (json.JSONDecodeError, TypeError):
                        # Skip malformed messages
                        pass
            
            return messages
    
    async def list_sessions(self, canvas_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List chat sessions, optionally filtered by canvas_id"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            if canvas_id:
                rows = await conn.fetch(
                    """
                    SELECT * FROM chat_sessions 
                    WHERE canvas_id = $1 
                    ORDER BY updated_at DESC
                    """,
                    canvas_id
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT * FROM chat_sessions 
                    ORDER BY updated_at DESC
                    """
                )
            return [dict(row) for row in rows]
    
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
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO comfy_workflows (name, description, workflow_data, provider, template_name)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
                """,
                name, description, workflow_data, provider, template_name
            )
            return row['id'] if row else 0
    
    async def list_comfy_workflows(self) -> List[Dict[str, Any]]:
        """List all ComfyUI workflows"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, name, description, provider, template_name, created_at, updated_at
                FROM comfy_workflows
                ORDER BY created_at DESC
                """
            )
            return [dict(row) for row in rows]
    
    async def delete_comfy_workflow(self, id: int):
        """Delete a ComfyUI workflow"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute("DELETE FROM comfy_workflows WHERE id = $1", id)
    
    async def get_comfy_workflow(self, id: int) -> Dict[str, Any]:
        """Get a specific ComfyUI workflow"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM comfy_workflows WHERE id = $1",
                id
            )
            if row:
                workflow = dict(row)
                # Parse workflow_data if it's a string
                if workflow.get('workflow_data') and isinstance(workflow['workflow_data'], str):
                    try:
                        workflow['workflow_data'] = json.loads(workflow['workflow_data'])
                    except:
                        pass
                return workflow
            return {}
    
    # =========================================================================
    # Template Assets Operations
    # =========================================================================
    
    async def save_template_asset(
        self,
        asset_id: str,
        template_id: str,
        template_name: str,
        file_path: str,
        original_prompt: str,
        final_prompt: str,
        model: str,
        provider: str,
        canvas_id: Optional[str] = None,
        session_id: Optional[str] = None,
        file_type: str = 'image',
        thumbnail_path: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None
    ):
        """Save a template asset"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO template_assets (
                    id, template_id, template_name, canvas_id, session_id,
                    file_path, file_type, thumbnail_path, original_prompt, final_prompt,
                    model, provider, width, height
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                """,
                asset_id, template_id, template_name, canvas_id, session_id,
                file_path, file_type, thumbnail_path, original_prompt, final_prompt,
                model, provider, width, height
            )
    
    async def get_template_assets(self, template_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Get assets for a template"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT * FROM template_assets 
                WHERE template_id = $1 
                ORDER BY created_at DESC
                LIMIT $2 OFFSET $3
                """,
                template_id, limit, offset
            )
            return [dict(row) for row in rows]
    
    async def get_template_asset_count(self, template_id: str) -> int:
        """Get count of assets for a template"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT COUNT(*) as count FROM template_assets WHERE template_id = $1",
                template_id
            )
            return row['count'] if row else 0
    
    async def delete_template_asset(self, asset_id: str):
        """Delete a template asset"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM template_assets WHERE id = $1",
                asset_id
            )
    
    # =========================================================================
    # User Templates Operations
    # =========================================================================
    
    async def create_user_template(
        self,
        template_id: str,
        name: str,
        description: Optional[str],
        thumbnail: str,
        canvas_id: str,
        session_id: str,
        messages: str,
        canvas_data: str,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        is_public: bool = False
    ):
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
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO user_templates (
                    id, name, description, thumbnail, canvas_id, session_id, 
                    messages, canvas_data, category, tags, is_public
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """,
                template_id, name, description, thumbnail, canvas_id, session_id, 
                messages, canvas_data, category, tags_json, is_public
            )
    
    async def get_user_templates(self) -> List[Dict[str, Any]]:
        """Get all user templates"""
        pool = await self._get_pool()
        
        try:
            async with pool.acquire() as conn:
                # Check if user_templates table exists
                table_exists = await conn.fetchval(
                    """
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND table_name = 'user_templates'
                    )
                    """
                )
                
                if not table_exists:
                    print("ℹ️  user_templates table doesn't exist yet - returning empty list")
                    return []
                
                rows = await conn.fetch(
                    """
                    SELECT id, name, description, thumbnail, canvas_id, session_id, 
                           messages, canvas_data, category, tags, is_public, 
                           usage_count, created_at, updated_at
                    FROM user_templates 
                    ORDER BY created_at DESC
                    """
                )
        except Exception as e:
            print(f"⚠️  Error fetching user templates: {e}")
            return []
        
        # Format for template API
        templates = []
        for row in rows:
            # Parse canvas_data to get template configuration
            canvas_data = {}
            if row['canvas_data']:
                try:
                    canvas_data = json.loads(row['canvas_data'])
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"⚠️ Failed to parse canvas_data: {e}")
                    canvas_data = {}
            
            # Parse tags
            tags = []
            if row['tags']:
                try:
                    tags = json.loads(row['tags']) if isinstance(row['tags'], str) else row['tags']
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"⚠️ Failed to parse tags: {e}")
                    tags = []
            
            # Build template object matching the DEMO_TEMPLATES format
            template = {
                'id': row['id'],
                'name': row['name'],
                'description': row['description'] or canvas_data.get('description', ''),
                'thumbnail': row['thumbnail'],
                'category': row['category'] or canvas_data.get('category', 'User Created'),
                'model': canvas_data.get('model', 'custom'),
                'provider': canvas_data.get('provider', 'user'),
                'workflow': canvas_data.get('workflow', {
                    'prompt_template': '{prompt}',
                    'prompt_placeholder': 'Enter your prompt...',
                    'model': 'custom',
                    'provider': 'user'
                }),
                'is_public': row['is_public'],
                'tags': tags,
                'creator': 'You',  # Mark as user-created
            }
            
            templates.append(template)
        
        return templates
    
    async def delete_user_template(self, template_id: str):
        """Delete a user template"""
        pool = await self._get_pool()
        
        async with pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM user_templates WHERE id = $1",
                template_id
            )


# Global instance
db_service_supabase = SupabaseDatabaseService()

