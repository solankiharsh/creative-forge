import sqlite3
import json
import os
from typing import List, Dict, Any, Optional
import aiosqlite
from .config_service import USER_DATA_DIR
from .migrations.manager import MigrationManager, CURRENT_VERSION

DB_PATH = os.path.join(USER_DATA_DIR, "localmanus.db")


class DatabaseService:
    def __init__(self):
        self.db_path = DB_PATH
        self._ensure_db_directory()
        self._migration_manager = MigrationManager()
        self._init_db()

    def _ensure_db_directory(self):
        """Ensure the database directory exists"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    def _init_db(self):
        """Initialize the database with the current schema"""
        with sqlite3.connect(self.db_path) as conn:
            # Create version table if it doesn't exist
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS db_version (
                    version INTEGER PRIMARY KEY
                )
            """
            )

            # Get current version
            cursor = conn.execute("SELECT version FROM db_version")
            current_version = cursor.fetchone()
            print(
                'local db version', current_version, 'latest version', CURRENT_VERSION
            )

            if current_version is None:
                # First time setup - start from version 0
                conn.execute("INSERT INTO db_version (version) VALUES (0)")
                self._migration_manager.migrate(conn, 0, CURRENT_VERSION)
            elif current_version[0] < CURRENT_VERSION:
                print(
                    'Migrating database from version',
                    current_version[0],
                    'to',
                    CURRENT_VERSION,
                )
                # Need to migrate
                self._migration_manager.migrate(
                    conn, current_version[0], CURRENT_VERSION
                )

    async def create_canvas(self, id: str, name: str, metadata: Optional[Dict[str, Any]] = None):
        """Create a new canvas with optional metadata"""
        async with aiosqlite.connect(self.db_path) as db:
            metadata_json = json.dumps(metadata or {})
            
            # Initialize with empty Excalidraw data structure
            initial_data = json.dumps({
                "elements": [],
                "appState": {},
                "files": {}
            })
            
            await db.execute(
                """
                INSERT INTO canvases (id, name, data, is_public, share_id, cover_image, share_settings, metadata)
                VALUES (?, ?, ?, FALSE, NULL, '', '{}', ?)
            """,
                (id, name, initial_data, metadata_json),
            )
            await db.commit()

    async def get_canvas_metadata(self, canvas_id: str) -> Optional[Dict[str, Any]]:
        """Get canvas metadata"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT metadata FROM canvases WHERE id = ?",
                (canvas_id,)
            )
            row = await cursor.fetchone()
            if row and row[0]:
                try:
                    return json.loads(row[0])
                except json.JSONDecodeError:
                    return {}
            return {}

    async def list_canvases(self) -> List[Dict[str, Any]]:
        """Get all canvases with thumbnails extracted from canvas data if not set"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                """
                SELECT id, name, description, thumbnail, data, metadata, created_at, updated_at
                FROM canvases
                ORDER BY updated_at DESC
            """
            )
            rows = await cursor.fetchall()
            
            results = []
            for row in rows:
                canvas_dict = dict(row)
                
                # Parse metadata
                metadata = {}
                if canvas_dict.get('metadata'):
                    try:
                        metadata = json.loads(canvas_dict['metadata'])
                    except json.JSONDecodeError:
                        metadata = {}
                canvas_dict['metadata'] = metadata
                
                # If no thumbnail, try to extract first image from canvas data
                if not canvas_dict.get('thumbnail') or canvas_dict['thumbnail'] == '':
                    data_str = canvas_dict.get('data', '{}')
                    try:
                        canvas_data = json.loads(data_str) if data_str else {}
                        files = canvas_data.get('files', {})
                        
                        # First try to find a video file
                        for file_id, file_info in files.items():
                            if isinstance(file_info, dict):
                                data_url = file_info.get('dataURL', '')
                                mime_type = file_info.get('mimeType', '')
                                
                                # Check if it's a video
                                if (mime_type and (mime_type.startswith('video/') or 
                                    (mime_type == 'application/octet-stream' and 
                                     (file_id.endswith('.mp4') or file_id.endswith('.webm') or file_id.endswith('.ogg'))))):
                                    canvas_dict['thumbnail'] = data_url
                                    break
                        
                        # If no video found, look for image files
                        if not canvas_dict.get('thumbnail'):
                            for file_id, file_info in files.items():
                                if isinstance(file_info, dict):
                                    data_url = file_info.get('dataURL', '')
                                    mime_type = file_info.get('mimeType', '')
                                    
                                    # Check if it's an image
                                    if mime_type and mime_type.startswith('image/'):
                                        canvas_dict['thumbnail'] = data_url
                                        break
                    except Exception as e:
                        # If parsing fails, just continue without thumbnail
                        pass
                
                # Remove the data field from the response (too large)
                canvas_dict.pop('data', None)
                
                results.append(canvas_dict)
            
            return results

    async def create_chat_session(
        self,
        id: str,
        model: str,
        provider: str,
        canvas_id: str,
        title: Optional[str] = None,
    ):
        """Save a new chat session"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO chat_sessions (id, model, provider, canvas_id, title)
                VALUES (?, ?, ?, ?, ?)
            """,
                (id, model, provider, canvas_id, title),
            )
            await db.commit()

    async def create_message(self, session_id: str, role: str, message: str):
        """Save a chat message"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO chat_messages (session_id, role, message)
                VALUES (?, ?, ?)
            """,
                (session_id, role, message),
            )
            await db.commit()

    async def get_chat_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get chat history for a session"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                """
                SELECT role, message, id
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id ASC
            """,
                (session_id,),
            )
            rows = await cursor.fetchall()

            messages: List[Any] = []
            for row in rows:
                row_dict = dict(row)
                if row_dict['message']:
                    try:
                        msg = json.loads(row_dict['message'])
                        messages.append(msg)
                    except:
                        pass

            return messages

    async def list_sessions(self, canvas_id: str) -> List[Dict[str, Any]]:
        """List all chat sessions"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            if canvas_id:
                cursor = await db.execute(
                    """
                    SELECT id, title, model, provider, created_at, updated_at
                    FROM chat_sessions
                    WHERE canvas_id = ?
                    ORDER BY updated_at DESC
                """,
                    (canvas_id,),
                )
            else:
                cursor = await db.execute(
                    """
                    SELECT id, title, model, provider, created_at, updated_at
                    FROM chat_sessions
                    ORDER BY updated_at DESC
                """
                )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_chat_sessions(self, canvas_id: str) -> List[Dict[str, Any]]:
        """Get all chat sessions for a canvas (alias for list_sessions for compatibility)"""
        return await self.list_sessions(canvas_id)

    async def save_canvas_data(
        self, id: str, data: str, thumbnail: Optional[str] = None
    ):
        """Save canvas data"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE canvases 
                SET data = ?, thumbnail = ?, updated_at = STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?
            """,
                (data, thumbnail, id),
            )
            await db.commit()

    async def get_canvas_data(self, id: str) -> Optional[Dict[str, Any]]:
        """Get canvas data"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                """
                SELECT data, name, is_public, share_id, cover_image
                FROM canvases
                WHERE id = ?
            """,
                (id,),
            )
            row = await cursor.fetchone()

            sessions = await self.list_sessions(id)

            if row:
                # Parse data
                data = None
                if row['data']:
                    try:
                        data = json.loads(row['data'])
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

                result = {
                    'data': data,
                    'name': row['name'],
                    'sessions': sessions,
                    'is_public': row['is_public'],
                    'share_id': row['share_id'],
                    'cover_image': row['cover_image'],
                }
                return result
            return None

    async def delete_canvas(self, id: str):
        """Delete canvas and related data"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM canvases WHERE id = ?", (id,))
            await db.commit()

    async def rename_canvas(self, id: str, name: str):
        """Rename canvas"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE canvases SET name = ? WHERE id = ?", (name, id))
            await db.commit()

    async def share_canvas(
        self, id: str, is_public: bool = True, cover_image: Optional[str] = None
    ):
        """Share or unshare a canvas"""
        import secrets

        async with aiosqlite.connect(self.db_path) as db:
            if is_public:
                # Generate a unique share ID if not exists
                share_id = secrets.token_urlsafe(16)
                await db.execute(
                    """
                    UPDATE canvases 
                    SET is_public = ?, share_id = ?, cover_image = COALESCE(?, cover_image)
                    WHERE id = ?
                """,
                    (is_public, share_id, cover_image, id),
                )
            else:
                # Unshare - remove share_id
                await db.execute(
                    """
                    UPDATE canvases 
                    SET is_public = ?, share_id = NULL
                    WHERE id = ?
                """,
                    (is_public, id),
                )
            await db.commit()

    async def get_shared_canvas(self, share_id: str) -> Optional[Dict[str, Any]]:
        """Get a shared canvas by share_id"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                """
                SELECT id, name, data, description, thumbnail, cover_image, created_at, updated_at
                FROM canvases
                WHERE share_id = ? AND is_public = TRUE
            """,
                (share_id,),
            )
            row = await cursor.fetchone()

            if row:
                return {
                    'id': row['id'],
                    'name': row['name'],
                    'data': json.loads(row['data']) if row['data'] else {},
                    'description': row['description'],
                    'thumbnail': row['thumbnail'],
                    'cover_image': row['cover_image'],
                    'created_at': row['created_at'],
                    'updated_at': row['updated_at'],
                }
            return None

    async def list_public_canvases(self):
        """List all public canvases"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                """
                SELECT id, name, description, thumbnail, cover_image, created_at, updated_at
                FROM canvases
                WHERE is_public = TRUE
                ORDER BY updated_at DESC
            """
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def create_comfy_workflow(
        self,
        name: str,
        api_json: str,
        description: str,
        inputs: str,
        outputs: Optional[str] = None,
    ):
        """Create a new comfy workflow"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO comfy_workflows (name, api_json, description, inputs, outputs)
                VALUES (?, ?, ?, ?, ?)
            """,
                (name, api_json, description, inputs, outputs),
            )
            await db.commit()

    async def list_comfy_workflows(self) -> List[Dict[str, Any]]:
        """List all comfy workflows"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                "SELECT id, name, description, api_json, inputs, outputs FROM comfy_workflows ORDER BY id DESC"
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def delete_comfy_workflow(self, id: int):
        """Delete a comfy workflow"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM comfy_workflows WHERE id = ?", (id,))
            await db.commit()

    async def get_comfy_workflow(self, id: int) -> Dict[str, Any]:
        """Get comfy workflow dict"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = sqlite3.Row
            cursor = await db.execute(
                "SELECT api_json FROM comfy_workflows WHERE id = ?", (id,)
            )
            row = await cursor.fetchone()

        if not row:
            raise ValueError(f"Workflow with id {id} not found")

        try:
            api_json = row["api_json"]
            if isinstance(api_json, dict):
                return api_json  # type: ignore
            else:
                return json.loads(api_json)  # type: ignore
        except json.JSONDecodeError as exc:
            raise ValueError(f"Stored workflow api_json is not valid JSON: {exc}")


    # Custom GPT and Document Management Methods
    async def store_document(self, document_data: Dict[str, Any]) -> None:
        """Store document metadata"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                INSERT OR REPLACE INTO documents 
                (id, original_name, stored_name, file_path, mime_type, size, uploaded_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (
                    document_data["id"],
                    document_data["original_name"],
                    document_data["stored_name"],
                    document_data["file_path"],
                    document_data["mime_type"],
                    document_data["size"]
                )
            )
            await conn.commit()

    # Ad Generation System Methods
    
    async def create_campaign(self, campaign_id: str, name: str, description: str, target_audience: str = None, campaign_goal: str = None, document_analysis: str = None) -> None:
        """Create a new campaign"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO campaigns (id, name, description, target_audience, campaign_goal, document_analysis)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (campaign_id, name, description, target_audience, campaign_goal, document_analysis))
            await conn.commit()

    async def save_generated_content(self, content_id: str, campaign_id: str, content_type: str, content_data: str, compliance_results: str = None) -> None:
        """Save generated content"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO generated_content (id, campaign_id, content_type, content_data, compliance_results)
                VALUES (?, ?, ?, ?, ?)
            """, (content_id, campaign_id, content_type, content_data, compliance_results))
            await conn.commit()

    async def save_context_memory(self, context_id: str, campaign_id: str, context_data: str, notes: str = None) -> None:
        """Save context memory"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO context_memory (id, campaign_id, context_data, notes)
                VALUES (?, ?, ?, ?)
            """, (context_id, campaign_id, context_data, notes))
            await conn.commit()

    async def save_compliance_audit(self, audit_id: str, content_id: str, content_type: str, compliance_score: int, violations: str = None, suggestions: str = None) -> None:
        """Save compliance audit record"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO compliance_audit (id, content_id, content_type, compliance_score, violations, suggestions)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (audit_id, content_id, content_type, compliance_score, violations, suggestions))
            await conn.commit()

    # Ad Session Persistence Methods (similar to canvas sessions)
    
    async def save_ad_session(self, session_id: str, product_name: str, ads_data: str, session_name: str = None) -> None:
        """Save ad generation session with all generated ads and metadata"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT OR REPLACE INTO ad_sessions (id, product_name, ads_data, session_name, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (session_id, product_name, ads_data, session_name or f"Ad Session {session_id[:8]}"))
            await conn.commit()

    async def get_ad_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve ad session by ID"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute("""
                SELECT * FROM ad_sessions WHERE id = ?
            """, (session_id,))
            row = await cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                session_data = dict(zip(columns, row))
                # Parse JSON ads data
                session_data["ads_data"] = json.loads(session_data["ads_data"])
                return session_data
            return None

    async def list_ad_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent ad sessions"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute("""
                SELECT id, product_name, session_name, created_at, updated_at 
                FROM ad_sessions 
                ORDER BY updated_at DESC 
                LIMIT ?
            """, (limit,))
            rows = await cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            return [dict(zip(columns, row)) for row in rows]

    async def save_ad_with_compliance(self, ad_id: str, session_id: str, ad_data: str, compliance_data: str = None) -> None:
        """Save individual ad with compliance results"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT OR REPLACE INTO generated_ads (id, session_id, ad_data, compliance_data, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (ad_id, session_id, ad_data, compliance_data))
            await conn.commit()

    async def get_compliance_analytics(self, session_id: str = None, days: int = 30) -> Dict[str, Any]:
        """Get intelligent compliance analytics and insights"""
        async with aiosqlite.connect(self.db_path) as conn:
            # Base query conditions
            where_clause = "WHERE ca.checked_at >= datetime('now', '-{} days')".format(days)
            params = []
            
            if session_id:
                where_clause += " AND gc.campaign_id LIKE ?"
                params.append(f"%{session_id}%")

            # Get compliance score distribution
            cursor = await conn.execute(f"""
                SELECT 
                    CASE 
                        WHEN ca.compliance_score >= 90 THEN 'Excellent'
                        WHEN ca.compliance_score >= 70 THEN 'Good'
                        WHEN ca.compliance_score >= 50 THEN 'Fair'
                        ELSE 'Poor'
                    END as score_category,
                    COUNT(*) as count,
                    AVG(ca.compliance_score) as avg_score
                FROM compliance_audit ca
                JOIN generated_content gc ON ca.content_id = gc.id
                {where_clause}
                GROUP BY score_category
            """, params)
            score_distribution = await cursor.fetchall()

            # Get most common violations
            cursor = await conn.execute(f"""
                SELECT ca.violations, COUNT(*) as frequency
                FROM compliance_audit ca
                JOIN generated_content gc ON ca.content_id = gc.id
                {where_clause}
                AND ca.violations IS NOT NULL
                GROUP BY ca.violations
                ORDER BY frequency DESC
                LIMIT 10
            """, params)
            common_violations = await cursor.fetchall()

            # Get compliance trends over time
            cursor = await conn.execute(f"""
                SELECT 
                    DATE(ca.checked_at) as check_date,
                    AVG(ca.compliance_score) as avg_score,
                    COUNT(*) as total_checks
                FROM compliance_audit ca
                JOIN generated_content gc ON ca.content_id = gc.id
                {where_clause}
                GROUP BY DATE(ca.checked_at)
                ORDER BY check_date DESC
                LIMIT 30
            """, params)
            trends = await cursor.fetchall()

            # Get content type performance
            cursor = await conn.execute(f"""
                SELECT 
                    gc.content_type,
                    AVG(ca.compliance_score) as avg_score,
                    COUNT(*) as total_ads,
                    SUM(CASE WHEN ca.compliance_score >= 70 THEN 1 ELSE 0 END) as compliant_ads
                FROM compliance_audit ca
                JOIN generated_content gc ON ca.content_id = gc.id
                {where_clause}
                GROUP BY gc.content_type
            """, params)
            content_performance = await cursor.fetchall()

            return {
                "score_distribution": [{"category": row[0], "count": row[1], "avg_score": row[2]} for row in score_distribution],
                "common_violations": [{"violation": row[0], "frequency": row[1]} for row in common_violations],
                "trends": [{"date": row[0], "avg_score": row[1], "total_checks": row[2]} for row in trends],
                "content_performance": [{"type": row[0], "avg_score": row[1], "total_ads": row[2], "compliant_ads": row[3]} for row in content_performance],
                "period_days": days,
                "session_id": session_id
            }

    async def get_session_compliance_summary(self, session_id: str) -> Dict[str, Any]:
        """Get compliance summary for a specific ad session"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute("""
                SELECT 
                    COUNT(*) as total_ads,
                    AVG(CASE WHEN ga.compliance_data IS NOT NULL THEN 
                        json_extract(ga.compliance_data, '$.status') = 'COMPLIANT' 
                        ELSE 0 END) as compliance_rate,
                    GROUP_CONCAT(DISTINCT json_extract(ga.compliance_data, '$.category')) as categories,
                    GROUP_CONCAT(DISTINCT json_extract(ga.compliance_data, '$.severity')) as severities
                FROM generated_ads ga
                WHERE ga.session_id = ?
            """, (session_id,))
            row = await cursor.fetchone()
            
            if row and row[0] > 0:
                return {
                    "total_ads": row[0],
                    "compliance_rate": row[1] or 0,
                    "categories": row[2].split(',') if row[2] else [],
                    "severities": row[3].split(',') if row[3] else [],
                    "session_id": session_id
                }
            return {"total_ads": 0, "compliance_rate": 0, "categories": [], "severities": [], "session_id": session_id}

    async def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get document by ID"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                "SELECT * FROM documents WHERE id = ?", (document_id,)
            )
            row = await cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                return dict(zip(columns, row))
            return None

    async def store_custom_gpt(self, gpt_data: Dict[str, Any]) -> None:
        """Store custom GPT configuration"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                INSERT OR REPLACE INTO custom_gpts 
                (id, name, description, instructions, document_ids, tools, created_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (
                    gpt_data["id"],
                    gpt_data["name"],
                    gpt_data["description"],
                    gpt_data["instructions"],
                    json.dumps(gpt_data["document_ids"]),
                    json.dumps(gpt_data["tools"])
                )
            )
            await conn.commit()

    # Ad Generation System Methods
    
    async def create_campaign(self, campaign_id: str, name: str, description: str, target_audience: str = None, campaign_goal: str = None, document_analysis: str = None) -> None:
        """Create a new campaign"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO campaigns (id, name, description, target_audience, campaign_goal, document_analysis)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (campaign_id, name, description, target_audience, campaign_goal, document_analysis))
            await conn.commit()

    async def save_generated_content(self, content_id: str, campaign_id: str, content_type: str, content_data: str, compliance_results: str = None) -> None:
        """Save generated content"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO generated_content (id, campaign_id, content_type, content_data, compliance_results)
                VALUES (?, ?, ?, ?, ?)
            """, (content_id, campaign_id, content_type, content_data, compliance_results))
            await conn.commit()

    async def save_context_memory(self, context_id: str, campaign_id: str, context_data: str, notes: str = None) -> None:
        """Save context memory"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO context_memory (id, campaign_id, context_data, notes)
                VALUES (?, ?, ?, ?)
            """, (context_id, campaign_id, context_data, notes))
            await conn.commit()

    async def save_compliance_audit(self, audit_id: str, content_id: str, content_type: str, compliance_score: int, violations: str = None, suggestions: str = None) -> None:
        """Save compliance audit record"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO compliance_audit (id, content_id, content_type, compliance_score, violations, suggestions)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (audit_id, content_id, content_type, compliance_score, violations, suggestions))
            await conn.commit()

    async def get_custom_gpt(self, gpt_id: str) -> Optional[Dict[str, Any]]:
        """Get custom GPT by ID"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                "SELECT * FROM custom_gpts WHERE id = ?", (gpt_id,)
            )
            row = await cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                gpt_data = dict(zip(columns, row))
                # Parse JSON fields
                gpt_data["document_ids"] = json.loads(gpt_data["document_ids"])
                gpt_data["tools"] = json.loads(gpt_data["tools"])
                return gpt_data
            return None

    async def update_custom_gpt(self, gpt_id: str, gpt_data: Dict[str, Any]) -> None:
        """Update custom GPT configuration"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                UPDATE custom_gpts 
                SET name = ?, description = ?, instructions = ?, document_ids = ?, tools = ?
                WHERE id = ?
                """,
                (
                    gpt_data["name"],
                    gpt_data["description"],
                    gpt_data["instructions"],
                    json.dumps(gpt_data["document_ids"]),
                    json.dumps(gpt_data["tools"]),
                    gpt_id
                )
            )
            await conn.commit()

    # Ad Generation System Methods
    
    async def create_campaign(self, campaign_id: str, name: str, description: str, target_audience: str = None, campaign_goal: str = None, document_analysis: str = None) -> None:
        """Create a new campaign"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO campaigns (id, name, description, target_audience, campaign_goal, document_analysis)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (campaign_id, name, description, target_audience, campaign_goal, document_analysis))
            await conn.commit()

    async def save_generated_content(self, content_id: str, campaign_id: str, content_type: str, content_data: str, compliance_results: str = None) -> None:
        """Save generated content"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO generated_content (id, campaign_id, content_type, content_data, compliance_results)
                VALUES (?, ?, ?, ?, ?)
            """, (content_id, campaign_id, content_type, content_data, compliance_results))
            await conn.commit()

    async def save_context_memory(self, context_id: str, campaign_id: str, context_data: str, notes: str = None) -> None:
        """Save context memory"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO context_memory (id, campaign_id, context_data, notes)
                VALUES (?, ?, ?, ?)
            """, (context_id, campaign_id, context_data, notes))
            await conn.commit()

    async def save_compliance_audit(self, audit_id: str, content_id: str, content_type: str, compliance_score: int, violations: str = None, suggestions: str = None) -> None:
        """Save compliance audit record"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO compliance_audit (id, content_id, content_type, compliance_score, violations, suggestions)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (audit_id, content_id, content_type, compliance_score, violations, suggestions))
            await conn.commit()

    async def list_custom_gpts(self) -> List[Dict[str, Any]]:
        """List all custom GPTs"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                "SELECT id, name, description, created_at FROM custom_gpts ORDER BY created_at DESC"
            )
            rows = await cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            return [dict(zip(columns, row)) for row in rows]

    async def delete_custom_gpt(self, gpt_id: str) -> None:
        """Delete custom GPT"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("DELETE FROM custom_gpts WHERE id = ?", (gpt_id,))
            await conn.commit()

    # Ad Generation System Methods
    
    async def create_campaign(self, campaign_id: str, name: str, description: str, target_audience: str = None, campaign_goal: str = None, document_analysis: str = None) -> None:
        """Create a new campaign"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO campaigns (id, name, description, target_audience, campaign_goal, document_analysis)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (campaign_id, name, description, target_audience, campaign_goal, document_analysis))
            await conn.commit()

    async def save_generated_content(self, content_id: str, campaign_id: str, content_type: str, content_data: str, compliance_results: str = None) -> None:
        """Save generated content"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO generated_content (id, campaign_id, content_type, content_data, compliance_results)
                VALUES (?, ?, ?, ?, ?)
            """, (content_id, campaign_id, content_type, content_data, compliance_results))
            await conn.commit()

    async def save_context_memory(self, context_id: str, campaign_id: str, context_data: str, notes: str = None) -> None:
        """Save context memory"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO context_memory (id, campaign_id, context_data, notes)
                VALUES (?, ?, ?, ?)
            """, (context_id, campaign_id, context_data, notes))
            await conn.commit()

    async def save_compliance_audit(self, audit_id: str, content_id: str, content_type: str, compliance_score: int, violations: str = None, suggestions: str = None) -> None:
        """Save compliance audit record"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO compliance_audit (id, content_id, content_type, compliance_score, violations, suggestions)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (audit_id, content_id, content_type, compliance_score, violations, suggestions))
            await conn.commit()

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
        """Save a template-generated asset"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO template_assets 
                (id, template_id, template_name, canvas_id, session_id, file_path, 
                 file_type, thumbnail_path, original_prompt, final_prompt, model, 
                 provider, width, height)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                asset_id, template_id, template_name, canvas_id, session_id, file_path,
                file_type, thumbnail_path, original_prompt, final_prompt, model,
                provider, width, height
            ))
            await conn.commit()

    async def get_template_assets(
        self,
        template_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get assets generated from a specific template"""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = await conn.execute("""
                SELECT id, template_id, template_name, file_path, file_type, 
                       thumbnail_path, original_prompt, final_prompt, model, provider,
                       width, height, created_at
                FROM template_assets
                WHERE template_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, (template_id, limit, offset))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_template_asset_count(self, template_id: str) -> int:
        """Get total count of assets generated from a template"""
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute("""
                SELECT COUNT(*) FROM template_assets WHERE template_id = ?
            """, (template_id,))
            row = await cursor.fetchone()
            return row[0] if row else 0
    
    async def delete_template_asset(self, asset_id: str):
        """Delete a template asset"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                "DELETE FROM template_assets WHERE id = ?",
                (asset_id,)
            )
            await conn.commit()

    async def create_user_template(
        self,
        template_id: str,
        name: str,
        description: Optional[str],
        thumbnail: str,
        canvas_id: str,
        session_id: str,
        messages: str,  # JSON string
        canvas_data: str,  # JSON string
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        is_public: bool = False
    ):
        """Create a new user template"""
        # Convert messages to JSON string if it's a list
        if isinstance(messages, list):
            messages = json.dumps(messages)
        
        # Convert canvas_data to JSON string if it's a dict
        if isinstance(canvas_data, dict):
            canvas_data = json.dumps(canvas_data)
        
        # Convert tags to JSON string if it's a list
        tags_json = json.dumps(tags or [])
        
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                INSERT INTO user_templates (
                    id, name, description, thumbnail, canvas_id, session_id,
                    messages, canvas_data, category, tags, is_public
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                template_id, name, description, thumbnail, canvas_id, session_id,
                messages, canvas_data, category, tags_json, is_public
            ))
            await conn.commit()

    async def get_user_templates(self) -> List[Dict[str, Any]]:
        """Get all user-created templates"""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = await conn.execute("""
                SELECT id, name, description, thumbnail, canvas_id, session_id,
                       canvas_data, created_at, updated_at
                FROM user_templates
                ORDER BY created_at DESC
            """)
            rows = await cursor.fetchall()
            
            # Convert rows to dict and parse JSON fields
            templates = []
            for row in rows:
                template = dict(row)
                # Parse JSON fields
                if template.get('messages'):
                    try:
                        template['messages'] = json.loads(template['messages'])
                    except:
                        template['messages'] = []
                if template.get('canvas_data'):
                    try:
                        template['canvas_data'] = json.loads(template['canvas_data'])
                    except:
                        template['canvas_data'] = {}
                
                # Format for compatibility with existing template structure
                template['category'] = 'User Created'
                template['model'] = 'custom'
                template['provider'] = 'user'
                
                templates.append(template)
            
            return templates

    async def delete_user_template(self, template_id: str):
        """Delete a user template"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("""
                DELETE FROM user_templates WHERE id = ?
            """, (template_id,))
            await conn.commit()

# Create a singleton instance
db_service = DatabaseService()

