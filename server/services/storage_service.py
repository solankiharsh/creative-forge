"""
Supabase Storage Service
Handles file uploads, downloads, and management using Supabase Storage REST API
"""

import os
import httpx
from typing import Optional, Dict, Any, BinaryIO
from pathlib import Path
from loguru import logger
from dotenv import load_dotenv

load_dotenv()


class SupabaseStorageService:
    """Service for managing file storage in Supabase Storage"""
    
    # Directory structure for organized storage
    DIRECTORIES = {
        'canvases': 'canvases/',  # Canvas/generated images
        'templates': 'templates/',  # Template cover images
        'avatars': 'avatars/',  # User avatars
        'uploads': 'uploads/',  # User uploads
        'temp': 'temp/',  # Temporary files
    }
    
    def __init__(self):
        self.supabase_url = os.getenv('VITE_SUPABASE_URL', '').rstrip('/')
        
        # 🔒 SECURITY: Use service role key for backend uploads (more secure than anon key)
        # Service role key bypasses RLS policies and has full permissions
        # Falls back to anon key for backward compatibility (but less secure)
        self.supabase_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY') or os.getenv('VITE_SUPABASE_ANON_KEY', '')
        # Default bucket name should match what's used in template_router.py
        # Based on template_router.py, the correct bucket is 'creative-forge-images'
        self.bucket_name = os.getenv('SUPABASE_STORAGE_BUCKET', 'creative-forge-images')
        
        if not self.supabase_url or not self.supabase_key:
            logger.warning("⚠️ Supabase Storage Service: Missing environment variables - VITE_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or VITE_SUPABASE_ANON_KEY) must be set")
            # Don't raise an exception, just log a warning and continue
            self.supabase_url = None
            self.supabase_key = None
            self.storage_url = None
        else:
            self.storage_url = f"{self.supabase_url}/storage/v1"
        
        # Log which key type is being used (for debugging)
        key_type = "service_role" if os.getenv('SUPABASE_SERVICE_ROLE_KEY') else "anon"
        logger.info(f"✅ Supabase Storage Service initialized: bucket={self.bucket_name}, auth={key_type}")
    
    def get_full_path(self, filename: str, directory: str = 'canvases') -> str:
        """
        Get full storage path with directory prefix
        
        Args:
            filename: File name (e.g., "abc123.jpg")
            directory: Directory type ('canvases', 'templates', 'avatars', 'uploads', 'temp')
            
        Returns:
            Full path (e.g., "canvases/abc123.jpg")
        """
        if directory in self.DIRECTORIES:
            return f"{self.DIRECTORIES[directory]}{filename}"
        return filename  # No prefix if unknown directory
    
    async def upload_file(
        self, 
        file_path: str, 
        file_data: bytes, 
        content_type: str = "image/jpeg",
        upsert: bool = True,
        directory: Optional[str] = None
    ) -> str:
        """
        Upload file to Supabase Storage and return public URL
        
        Args:
            file_path: Path within bucket (e.g., "abc123.jpg" or "canvases/abc123.jpg")
            file_data: File content as bytes
            content_type: MIME type
            upsert: If True, overwrite existing file
            directory: Optional directory type ('canvases', 'templates', etc)
            
        Returns:
            Public URL of uploaded file
        """
        # Check if Supabase is configured
        if not self.storage_url:
            # Supabase not configured - return local URL
            filename = os.path.basename(file_path)
            logger.info(f"⚠️ Supabase not configured, using local storage: /api/file/{filename}")
            return f"/api/file/{filename}"
        
        # Add directory prefix if specified and not already in path
        if directory and '/' not in file_path:
            file_path = self.get_full_path(file_path, directory)
        try:
            url = f"{self.storage_url}/object/{self.bucket_name}/{file_path}"
            
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": content_type,
                "x-upsert": str(upsert).lower()
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    url,
                    content=file_data,
                    headers=headers
                )
                
                if response.status_code in [200, 201]:
                    # Get public URL (must await since it's async)
                    public_url = await self.get_public_url(file_path)
                    logger.info(f"✅ Uploaded to Supabase Storage: {file_path}")
                    return public_url
                else:
                    # Log status only - avoid logging response body (may contain secrets)
                    logger.error(f"Upload failed: {response.status_code}")
                    raise Exception(f"Upload failed: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"❌ Error uploading to Supabase Storage: {e}")
            raise
    
    async def get_public_url(self, file_path: str) -> str:
        """
        Get public URL for a file in Supabase Storage
        
        PRIORITY: Always returns Supabase URL if file exists in Supabase.
        Only falls back to CDN URL if file doesn't exist in Supabase yet.
        
        Args:
            file_path: Path within bucket (e.g., "canvases/abc123.jpg") or filename (e.g., "abc123.jpg")
            
        Returns:
            Public URL (Supabase Storage URL preferred, CDN URL as fallback, or local file service URL)
        """
        # Check if Supabase is configured
        if not self.storage_url:
            # Supabase not configured - skip Supabase check and use local file
            logger.debug(f"⚠️ Supabase not configured, using local file: {file_path}")
        else:
            # ✅ CRITICAL FIX: Check if file exists in Supabase FIRST
            # This ensures we always return Supabase URL if file is available
            file_exists_in_supabase = await self.file_exists(file_path)
            
            if file_exists_in_supabase:
                # File exists in Supabase - return Supabase URL (this is what we want!)
                supabase_url = f"{self.storage_url}/object/public/{self.bucket_name}/{file_path}"
                logger.debug(f"✅ File exists in Supabase, returning Supabase URL: {supabase_url[:100]}...")
                return supabase_url
        
        # File doesn't exist in Supabase - check for CDN URL as fallback
        try:
            from services.config_service import FILES_DIR
            import os
            
            # Extract filename without directory prefix
            filename = os.path.basename(file_path)
            # Remove extension to get base name
            base_name, _ = os.path.splitext(filename)
            
            # Check for CDN metadata file (may contain CDN URL or Supabase URL after migration)
            cdn_metadata_path = os.path.join(FILES_DIR, f'{base_name}.cdn.txt')
            if os.path.exists(cdn_metadata_path):
                with open(cdn_metadata_path, 'r') as f:
                    stored_url = f.read().strip()
                if stored_url:
                    # Check if it's already a Supabase URL (after background migration)
                    if 'supabase' in stored_url.lower() or 'storage' in stored_url.lower():
                        logger.debug(f"🌐 Returning Supabase URL from metadata for {file_path}: {stored_url[:100]}...")
                        return stored_url
                    # Check if it's a CDN URL - trigger migration
                    elif 'cdn-magnific.freepik.com' in stored_url or 'freepik.com' in stored_url:
                        # Trigger background migration to Supabase (with error handling & retry)
                        logger.info(f"🔄 CDN image not in Supabase, triggering migration: {filename}")
                        import asyncio
                        asyncio.create_task(
                            self._migrate_cdn_image_with_retry(
                                filename, stored_url, cdn_metadata_path
                            )
                        )
                        # Return CDN URL temporarily (will be updated after migration)
                        logger.debug(f"🌐 Returning Freepik CDN URL (temporary) for {file_path}: {stored_url[:100]}...")
                        return stored_url
        except Exception as e:
            logger.debug(f"Could not check for CDN URL: {e}")
        
        # Final fallback: return local file service URL if file doesn't exist in Supabase
        # This prevents "Internal server error" when browser tries to load non-existent Supabase URL
        from services.config_service import FILES_DIR
        import os
        filename = os.path.basename(file_path)
        local_file_path = os.path.join(FILES_DIR, filename)
        
        if os.path.exists(local_file_path):
            # File exists locally but not in Supabase - return local URL
            logger.debug(f"🌐 File exists locally but not in Supabase, returning local URL: /api/file/{filename}")
            return f"/api/file/{filename}"
        else:
            # File doesn't exist anywhere
            if self.storage_url:
                # Supabase is configured - return Supabase URL format for consistency
                supabase_url = f"{self.storage_url}/object/public/{self.bucket_name}/{file_path}"
                logger.warning(f"⚠️ File not found locally or in Supabase, returning Supabase URL format: {supabase_url[:100]}...")
                return supabase_url
            else:
                # Supabase not configured - return local URL format anyway
                logger.warning(f"⚠️ File not found locally and Supabase not configured, returning local URL format: /api/file/{filename}")
                return f"/api/file/{filename}"
    
    async def _migrate_cdn_image_with_retry(
        self,
        filename: str,
        cdn_url: str,
        cdn_metadata_path: str,
        max_retries: int = 3,
    ) -> None:
        """Migrate CDN image to Supabase with retry. Handles errors and logs failures."""
        last_error = None
        for attempt in range(max_retries):
            try:
                await self._migrate_cdn_image_async(filename, cdn_url, cdn_metadata_path)
                return
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    import asyncio
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
        logger.error(f"❌ CDN migration failed for {filename} after {max_retries} attempts: {last_error}")

    async def _migrate_cdn_image_async(
        self,
        filename: str,
        cdn_url: str,
        cdn_metadata_path: str,
    ) -> None:
        """
        Migrate a single CDN image to Supabase.
        """
        try:
            import aiohttp
            import os
            from services.config_service import FILES_DIR
            
            logger.info(f"🔄 Migrating CDN image to Supabase: {filename}")
            
            # Check if already in Supabase
            file_exists = await self.file_exists(f"canvases/{filename}")
            if file_exists:
                # Update metadata to point to Supabase
                supabase_url = await self.get_public_url(f"canvases/{filename}")
                with open(cdn_metadata_path, 'w') as f:
                    f.write(supabase_url)
                logger.info(f"✅ Already in Supabase, updated metadata: {filename}")
                return
            
            # Download from CDN (SSL verification enabled for security)
            connector = aiohttp.TCPConnector()
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(cdn_url, timeout=aiohttp.ClientTimeout(total=60.0)) as response:
                    if response.status != 200:
                        logger.warning(f"⚠️ Failed to download from CDN (status {response.status}): {cdn_url[:100]}...")
                        return
                    
                    image_data = await response.read()
            
            # Save locally if not exists
            file_path = os.path.join(FILES_DIR, filename)
            if not os.path.exists(file_path):
                with open(file_path, 'wb') as f:
                    f.write(image_data)
                logger.info(f"💾 Saved locally: {file_path}")
            
            # Determine mime type
            if filename.endswith('.jpg') or filename.endswith('.jpeg'):
                mime_type = 'image/jpeg'
            elif filename.endswith('.png'):
                mime_type = 'image/png'
            elif filename.endswith('.webp'):
                mime_type = 'image/webp'
            else:
                mime_type = 'image/jpeg'
            
            # Upload to Supabase
            supabase_url = await self.upload_file(
                filename,
                image_data,
                content_type=mime_type,
                directory='canvases'
            )
            logger.info(f"✅ Migrated to Supabase: {supabase_url[:100]}...")
            
            # Update metadata file
            with open(cdn_metadata_path, 'w') as f:
                f.write(supabase_url)
            logger.info(f"📝 Updated metadata to point to Supabase: {filename}")
            
        except Exception as e:
            logger.warning(f"⚠️ Background migration failed for {filename}: {e}")
    
    async def get_signed_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        Get temporary signed URL for private files
        
        Args:
            file_path: Path within bucket
            expires_in: URL expiration time in seconds
            
        Returns:
            Signed URL
        """
        if not self.storage_url:
            # Supabase not configured - return local URL
            filename = os.path.basename(file_path)
            logger.warning(f"⚠️ Supabase not configured, returning local URL: /api/file/{filename}")
            return f"/api/file/{filename}"
            
        try:
            url = f"{self.storage_url}/object/sign/{self.bucket_name}/{file_path}"
            
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json"
            }
            
            payload = {"expiresIn": expires_in}
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers=headers
                )
                
                if response.status_code == 200:
                    result = response.json()
                    signed_path = result.get('signedURL', '')
                    return f"{self.supabase_url}{signed_path}"
                else:
                    raise Exception(f"Failed to get signed URL: {response.status_code} - {response.text}")
                    
        except Exception as e:
            logger.error(f"Error getting signed URL: {e}")
            raise
    
    async def delete_file(self, file_path: str) -> bool:
        """
        Delete file from Supabase Storage
        
        Args:
            file_path: Path within bucket
            
        Returns:
            True if deleted successfully
        """
        if not self.storage_url:
            logger.warning(f"⚠️ Supabase not configured, cannot delete file: {file_path}")
            return False
            
        try:
            url = f"{self.storage_url}/object/{self.bucket_name}/{file_path}"
            
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
            }
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.delete(url, headers=headers)
                
                if response.status_code in [200, 204]:
                    logger.info(f"✅ Deleted from Supabase Storage: {file_path}")
                    return True
                else:
                    logger.error(f"Delete failed: {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            return False
    
    async def list_files(self, prefix: str = "", limit: int = 100, offset: int = 0) -> list:
        """
        List files in bucket
        
        Args:
            prefix: Filter by path prefix
            limit: Max number of files to return
            offset: Pagination offset
            
        Returns:
            List of file objects
        """
        if not self.storage_url:
            logger.warning(f"⚠️ Supabase not configured, cannot list files")
            return []
            
        try:
            url = f"{self.storage_url}/object/list/{self.bucket_name}"
            
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "prefix": prefix,
                "limit": limit,
                "offset": offset,
                "sortBy": {
                    "column": "created_at",
                    "order": "desc"
                }
            }
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers=headers
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"List files failed: {response.status_code}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error listing files: {e}")
            return []
    
    async def file_exists(self, file_path: str) -> bool:
        """
        Check if file exists in Supabase Storage
        
        Args:
            file_path: Path within bucket
            
        Returns:
            True if file exists
        """
        # Check if Supabase is configured
        if not self.storage_url:
            return False
            
        try:
            # Try to get file info
            url = f"{self.storage_url}/object/info/{self.bucket_name}/{file_path}"
            
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
            }
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=headers)
                return response.status_code == 200
                
        except Exception:
            return False
    
    async def move_file(self, from_path: str, to_path: str) -> bool:
        """
        Move/rename file in Supabase Storage
        
        Args:
            from_path: Source path
            to_path: Destination path
            
        Returns:
            True if moved successfully
        """
        if not self.storage_url:
            logger.warning(f"⚠️ Supabase not configured, cannot move file: {from_path}")
            return False
            
        try:
            url = f"{self.storage_url}/object/move"
            
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "bucketId": self.bucket_name,
                "sourceKey": from_path,
                "destinationKey": to_path
            }
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers=headers
                )
                
                if response.status_code == 200:
                    logger.info(f"✅ Moved file: {from_path} → {to_path}")
                    return True
                else:
                    logger.error(f"Move failed: {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error moving file: {e}")
            return False


# Global instance
storage_service = SupabaseStorageService()

