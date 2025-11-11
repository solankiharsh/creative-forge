"""
Supabase/PostgreSQL Database Service using SQLAlchemy + psycopg3
Better compatibility with Supabase and more familiar ORM interface
"""
import os
import json
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, MetaData, Table, Column, String, DateTime, LargeBinary, Text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime

load_dotenv()

# Get database URL from environment
DATABASE_URL = os.getenv('DATABASE_URL')

# Create async engine with psycopg3
async def create_async_engine_with_psycopg3(database_url: str):
    """Create async engine with psycopg3 driver"""
    # Replace postgresql:// with postgresql+psycopg:// for psycopg3
    if database_url.startswith('postgresql://'):
        database_url = database_url.replace('postgresql://', 'postgresql+psycopg://', 1)
    
    return create_async_engine(
        database_url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600,  # 1 hour
        echo=False  # Set to True for SQL debugging
    )

Base = declarative_base()

# Define models
class Canvas(Base):
    __tablename__ = 'canvases'
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    data = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ChatSession(Base):
    __tablename__ = 'chat_sessions'
    
    id = Column(String, primary_key=True)
    canvas_id = Column(String, nullable=False)
    title = Column(String)
    model = Column(String)
    provider = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ChatMessage(Base):
    __tablename__ = 'chat_messages'
    
    id = Column(String, primary_key=True)
    session_id = Column(String, nullable=False)
    role = Column(String, nullable=False)
    content = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Template(Base):
    __tablename__ = 'templates'
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    prompt_template = Column(Text, nullable=False)
    negative_prompt = Column(Text)
    supports_input_images = Column(String, default='false')
    max_input_images = Column(String, default='0')
    category = Column(String, default='general')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class File(Base):
    __tablename__ = 'files'
    
    path = Column(String, primary_key=True)
    data = Column(LargeBinary)
    file_metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SupabaseDatabaseService:
    """Database service using Supabase/PostgreSQL with SQLAlchemy + psycopg3"""
    
    def __init__(self):
        self.database_url = DATABASE_URL
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is not set!")
        print(f"🔵 Supabase Database URL configured: {self.database_url[:50]}...")
        self._engine = None
        self._session_factory = None
    
    async def _get_engine(self):
        """Get or create async engine"""
        if self._engine is None:
            self._engine = await create_async_engine_with_psycopg3(self.database_url)
            self._session_factory = async_sessionmaker(
                self._engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
        return self._engine, self._session_factory
    
    async def close(self):
        """Close database engine"""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
    
    async def cleanup_connections(self):
        """Cleanup connections"""
        try:
            if self._engine:
                # SQLAlchemy handles connection cleanup automatically
                print("🧹 Database connections cleaned up")
        except Exception as e:
            print(f"⚠️ Error cleaning up connections: {e}")
    
    async def get_connection_info(self):
        """Get current connection pool info for debugging"""
        if self._engine:
            pool = self._engine.pool
            return {
                "size": pool.size(),
                "checked_in": pool.checkedin(),
                "checked_out": pool.checkedout(),
                "overflow": pool.overflow(),
                "invalid": pool.invalid()
            }
        return None
    
    # =========================================================================
    # Canvas Operations
    # =========================================================================
    
    async def create_canvas(self, id: str, name: str, metadata: Optional[Dict[str, Any]] = None):
        """Create a new canvas"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            canvas = Canvas(
                id=id,
                name=name,
                data=metadata or {}
            )
            session.add(canvas)
            await session.commit()
    
    async def get_canvas_data(self, id: str) -> Optional[Dict[str, Any]]:
        """Get canvas data by ID with sessions"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select
            result = await session.execute(select(Canvas).where(Canvas.id == id))
            canvas = result.scalar_one_or_none()
            if canvas:
                # Get sessions for this canvas
                sessions = await self.list_sessions(canvas_id=id)
                
                return {
                    "id": canvas.id,
                    "name": canvas.name,
                    "data": canvas.data or {},
                    "sessions": sessions,
                    "created_at": canvas.created_at,
                    "updated_at": canvas.updated_at
                }
            return None
    
    async def update_canvas_data(self, id: str, data: Dict[str, Any]):
        """Update canvas data"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select, update
            await session.execute(
                update(Canvas)
                .where(Canvas.id == id)
                .values(data=data, updated_at=datetime.utcnow())
            )
            await session.commit()
    
    async def save_canvas_data(self, id: str, data: str, thumbnail: Optional[str] = None):
        """Save canvas data (alias for update_canvas_data for compatibility)"""
        try:
            data_dict = json.loads(data) if isinstance(data, str) else data
            await self.update_canvas_data(id, data_dict)
        except json.JSONDecodeError:
            # If data is not JSON, store it as a string
            _, session_factory = await self._get_engine()
            async with session_factory() as session:
                from sqlalchemy import update
                await session.execute(
                    update(Canvas)
                    .where(Canvas.id == id)
                    .values(data=data, updated_at=datetime.utcnow())
                )
                await session.commit()
    
    async def list_canvases(self) -> List[Dict[str, Any]]:
        """List all canvases"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(Canvas).order_by(Canvas.updated_at.desc())
            )
            canvases = result.scalars().all()
            return [
                {
                    "id": canvas.id,
                    "name": canvas.name,
                    "data": canvas.data or {},
                    "created_at": canvas.created_at,
                    "updated_at": canvas.updated_at
                }
                for canvas in canvases
            ]
    
    async def delete_canvas(self, id: str):
        """Delete a canvas"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import delete
            await session.execute(delete(Canvas).where(Canvas.id == id))
            await session.commit()
    
    # =========================================================================
    # Chat Session Operations
    # =========================================================================
    
    async def create_chat_session(self, session_id: str, canvas_id: str, metadata: Optional[Dict[str, Any]] = None):
        """Create a new chat session"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            chat_session = ChatSession(
                id=session_id,
                canvas_id=canvas_id,
                session_metadata=metadata or {}
            )
            session.add(chat_session)
            await session.commit()
    
    async def get_chat_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get chat history for a session"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select, text
            try:
                # Try to get messages using the ORM
                result = await session.execute(
                    select(ChatMessage)
                    .where(ChatMessage.session_id == session_id)
                    .order_by(ChatMessage.created_at.asc())
                )
                messages = result.scalars().all()
                return [
                    {
                        "id": message.id,
                        "role": message.role,
                        "content": message.content or {},
                        "created_at": message.created_at,
                        "updated_at": message.updated_at
                    }
                    for message in messages
                ]
            except Exception as e:
                print(f"⚠️ ORM query failed, trying raw SQL: {e}")
                # Fallback to raw SQL
                result = await session.execute(text("""
                    SELECT id, role, message, created_at, updated_at
                    FROM chat_messages
                    WHERE session_id = :session_id
                    ORDER BY created_at ASC
                """), {"session_id": session_id})
                
                rows = result.fetchall()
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
    
    async def add_chat_message(self, session_id: str, role: str, content: Dict[str, Any]):
        """Add a message to chat history"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            message = ChatMessage(
                id=f"{session_id}_{datetime.utcnow().timestamp()}",
                session_id=session_id,
                role=role,
                content=content
            )
            session.add(message)
            await session.commit()
    
    async def get_chat_sessions(self, canvas_id: str) -> List[Dict[str, Any]]:
        """Get all chat sessions for a canvas"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(ChatSession)
                .where(ChatSession.canvas_id == canvas_id)
                .order_by(ChatSession.updated_at.desc())
            )
            sessions = result.scalars().all()
            return [
                {
                    "id": session.id,
                    "canvas_id": session.canvas_id,
                    "metadata": session.metadata or {},
                    "created_at": session.created_at,
                    "updated_at": session.updated_at
                }
                for session in sessions
            ]
    
    async def list_sessions(self, canvas_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List chat sessions, optionally filtered by canvas_id"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select
            if canvas_id:
                result = await session.execute(
                    select(ChatSession)
                    .where(ChatSession.canvas_id == canvas_id)
                    .order_by(ChatSession.updated_at.desc())
                )
            else:
                result = await session.execute(
                    select(ChatSession)
                    .order_by(ChatSession.updated_at.desc())
                )
            sessions = result.scalars().all()
            return [
                {
                    "id": session.id,
                    "canvas_id": session.canvas_id,
                    "title": session.title,
                    "model": session.model,
                    "provider": session.provider,
                    "created_at": session.created_at,
                    "updated_at": session.updated_at
                }
                for session in sessions
            ]
    
    # =========================================================================
    # Template Operations
    # =========================================================================
    
    async def get_templates(self) -> List[Dict[str, Any]]:
        """Get all templates"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(Template).order_by(Template.created_at.desc())
            )
            templates = result.scalars().all()
            return [
                {
                    "id": template.id,
                    "name": template.name,
                    "description": template.description,
                    "prompt_template": template.prompt_template,
                    "negative_prompt": template.negative_prompt,
                    "supports_input_images": template.supports_input_images == 'true',
                    "max_input_images": int(template.max_input_images),
                    "category": template.category,
                    "created_at": template.created_at,
                    "updated_at": template.updated_at
                }
                for template in templates
            ]
    
    async def create_template(self, template_data: Dict[str, Any]):
        """Create a new template"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            template = Template(
                id=template_data["id"],
                name=template_data["name"],
                description=template_data["description"],
                prompt_template=template_data["prompt_template"],
                negative_prompt=template_data.get("negative_prompt"),
                supports_input_images=str(template_data.get("supports_input_images", False)).lower(),
                max_input_images=str(template_data.get("max_input_images", 0)),
                category=template_data.get("category", "general")
            )
            session.add(template)
            await session.commit()
    
    async def get_user_templates(self, user_id: str = None) -> List[Dict[str, Any]]:
        """Get user's custom templates"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select, text
            try:
                # Try ORM first
                query = select(Template).order_by(Template.created_at.desc())
                if user_id:
                    query = query.where(Template.user_id == user_id)
                result = await session.execute(query)
                templates = result.scalars().all()
                return [
                    {
                        "id": template.id,
                        "name": template.name,
                        "description": template.description,
                        "prompt_template": template.prompt_template,
                        "negative_prompt": template.negative_prompt,
                        "supports_input_images": template.supports_input_images == 'true',
                        "max_input_images": int(template.max_input_images),
                        "category": template.category,
                        "created_at": template.created_at,
                        "updated_at": template.updated_at
                    }
                    for template in templates
                ]
            except Exception:
                # Fallback to raw SQL
                result = await session.execute(text("""
                    SELECT id, name, description, prompt_template, negative_prompt,
                           supports_input_images, max_input_images, category, created_at, updated_at
                    FROM templates
                    WHERE user_id = :user_id
                    ORDER BY created_at DESC
                """), {"user_id": user_id})
                
                rows = result.fetchall()
                return [
                    {
                        "id": row[0],
                        "name": row[1],
                        "description": row[2],
                        "prompt_template": row[3],
                        "negative_prompt": row[4],
                        "supports_input_images": row[5] == 'true',
                        "max_input_images": int(row[6]),
                        "category": row[7],
                        "created_at": row[8],
                        "updated_at": row[9]
                    }
                    for row in rows
                ]
    
    async def get_template_assets(self, template_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Get template assets/gallery images"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            try:
                # Try to get assets from template_assets table
                result = await session.execute(text("""
                    SELECT id, template_id, template_name, file_path, file_type, 
                           original_prompt, final_prompt, model, provider, width, height, created_at
                    FROM template_assets
                    WHERE template_id = :template_id
                    ORDER BY created_at DESC
                    LIMIT :limit OFFSET :offset
                """), {
                    "template_id": template_id,
                    "limit": limit,
                    "offset": offset
                })
                
                rows = result.fetchall()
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
                        "created_at": row[11]
                    }
                    for row in rows
                ]
            except Exception:
                # If template_assets table doesn't exist, return empty list
                return []
    
    async def get_template_asset_count(self, template_id: str) -> int:
        """Get total count of template assets"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            try:
                result = await session.execute(text("""
                    SELECT COUNT(*) FROM template_assets WHERE template_id = :template_id
                """), {"template_id": template_id})
                
                count = result.scalar()
                return count if count is not None else 0
            except Exception:
                # If template_assets table doesn't exist, return 0
                return 0
    
    async def save_template_asset(self, asset_id: str, template_id: str, template_name: str, 
                                 file_path: str, original_prompt: str, final_prompt: str, 
                                 model: str, provider: str, canvas_id: str = None, 
                                 session_id: str = None, file_type: str = 'image', 
                                 thumbnail_path: str = None, width: int = None, height: int = None):
        """Save a template asset to the database"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            await session.execute(text("""
                INSERT INTO template_assets (
                    id, template_id, template_name, file_path, file_type,
                    original_prompt, final_prompt, model, provider,
                    canvas_id, session_id, thumbnail_path, width, height,
                    created_at, updated_at
                ) VALUES (
                    :asset_id, :template_id, :template_name, :file_path, :file_type,
                    :original_prompt, :final_prompt, :model, :provider,
                    :canvas_id, :session_id, :thumbnail_path, :width, :height,
                    NOW(), NOW()
                )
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
                    updated_at = NOW()
            """), {
                "asset_id": asset_id,
                "template_id": template_id,
                "template_name": template_name,
                "file_path": file_path,
                "file_type": file_type,
                "original_prompt": original_prompt,
                "final_prompt": final_prompt,
                "model": model,
                "provider": provider,
                "canvas_id": canvas_id,
                "session_id": session_id,
                "thumbnail_path": thumbnail_path,
                "width": width,
                "height": height
            })
            await session.commit()
    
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
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            result = await session.execute(text("""
                INSERT INTO comfy_workflows (name, description, api_json, provider, template_name)
                VALUES (:name, :description, :workflow_data, :provider, :template_name)
                RETURNING id
            """), {
                "name": name,
                "description": description,
                "workflow_data": workflow_data,
                "provider": provider,
                "template_name": template_name
            })
            workflow_id = result.scalar()
            await session.commit()
            return workflow_id or 0
    
    async def list_comfy_workflows(self) -> List[Dict[str, Any]]:
        """List all ComfyUI workflows"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            result = await session.execute(text("""
                SELECT id, name, description, api_json, provider, template_name, created_at, updated_at
                FROM comfy_workflows
                ORDER BY created_at DESC
            """))
            rows = result.fetchall()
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
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            await session.execute(text("DELETE FROM comfy_workflows WHERE id = :id"), {"id": id})
            await session.commit()
    
    async def get_comfy_workflow(self, id: int) -> Dict[str, Any]:
        """Get a specific ComfyUI workflow"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import text
            result = await session.execute(text("""
                SELECT id, name, description, api_json, provider, template_name, created_at, updated_at
                FROM comfy_workflows
                WHERE id = :id
            """), {"id": id})
            row = result.fetchone()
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
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            file = File(
                path=file_path,
                data=file_data,
                file_metadata=metadata or {}
            )
            session.add(file)
            await session.commit()
    
    async def get_file(self, file_path: str) -> Optional[bytes]:
        """Get file data"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import select
            result = await session.execute(select(File).where(File.path == file_path))
            file = result.scalar_one_or_none()
            return file.data if file else None
    
    async def delete_file(self, file_path: str):
        """Delete file"""
        _, session_factory = await self._get_engine()
        async with session_factory() as session:
            from sqlalchemy import delete
            await session.execute(delete(File).where(File.path == file_path))
            await session.commit()
    
    # =========================================================================
    # Health Check
    # =========================================================================
    
    async def health_check(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            _, session_factory = await self._get_engine()
            async with session_factory() as session:
                await session.execute(text("SELECT 1"))
            
            return {
                "status": "healthy",
                "engine_info": await self.get_connection_info()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
