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
        self.bucket_name = os.getenv('SUPABASE_STORAGE_BUCKET', 'images')
        
        if not self.supabase_url or not self.supabase_key:
            logger.warning("⚠️ Supabase Storage Service: Missing environment variables - VITE_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or VITE_SUPABASE_ANON_KEY) must be set")
            # Don't raise an exception, just log a warning and continue
            self.supabase_url = None
            self.supabase_key = None
        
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
                    # Get public URL
                    public_url = self.get_public_url(file_path)
                    logger.info(f"✅ Uploaded to Supabase Storage: {file_path}")
                    return public_url
                else:
                    error_msg = f"Upload failed: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    raise Exception(error_msg)
                    
        except Exception as e:
            logger.error(f"❌ Error uploading to Supabase Storage: {e}")
            raise
    
    def get_public_url(self, file_path: str) -> str:
        """
        Get public URL for a file in Supabase Storage
        
        For Freepik CDN URLs (stored in .cdn.txt files), returns the CDN URL directly.
        Otherwise, constructs Supabase Storage URL.
        Falls back to local file service if file exists locally but Supabase upload may have failed.
        
        Args:
            file_path: Path within bucket (e.g., "canvases/abc123.jpg") or filename (e.g., "abc123.jpg")
            
        Returns:
            Public URL (CDN URL, Supabase Storage URL, or local file service URL as fallback)
        """
        # Check if this is a Freepik CDN-backed file
        # CDN URLs are stored in a .cdn.txt file with the same base name
        try:
            from services.config_service import FILES_DIR
            import os
            
            # Extract filename without directory prefix
            filename = os.path.basename(file_path)
            # Remove extension to get base name
            base_name = os.path.splitext(filename)[0]
            
            # Check for CDN metadata file
            cdn_metadata_path = os.path.join(FILES_DIR, f'{base_name}.cdn.txt')
            if os.path.exists(cdn_metadata_path):
                with open(cdn_metadata_path, 'r') as f:
                    cdn_url = f.read().strip()
                if cdn_url and ('cdn-magnific.freepik.com' in cdn_url or 'freepik.com' in cdn_url):
                    logger.debug(f"🌐 Returning Freepik CDN URL for {file_path}: {cdn_url[:100]}...")
                    return cdn_url
        except Exception as e:
            logger.debug(f"Could not check for CDN URL: {e}")
        
        # Check if file exists locally - if so, use local file service as fallback
        # This handles cases where Supabase upload failed but file was saved locally
        # Only use local fallback for recently created files (within last 10 minutes)
        # to avoid always using local URLs for old files
        try:
            from services.config_service import FILES_DIR
            import os
            import time
            
            # Extract filename without directory prefix
            filename = os.path.basename(file_path)
            local_file_path = os.path.join(FILES_DIR, filename)
            
            # Check if file exists locally and was created recently
            if os.path.exists(local_file_path):
                file_mtime = os.path.getmtime(local_file_path)
                current_time = time.time()
                # Only use local fallback if file was created within last 10 minutes
                if current_time - file_mtime < 600:  # 10 minutes
                    # Use local file service URL as fallback
                    backend_port = os.getenv('BACKEND_PORT', '57988')
                    local_url = f"http://localhost:{backend_port}/api/file/{filename}"
                    logger.info(f"⚠️ Using local file service fallback for {filename} (file created {int(current_time - file_mtime)}s ago)")
                    return local_url
        except Exception as e:
            logger.debug(f"Could not check for local file fallback: {e}")
        
        # Default: return Supabase Storage URL
        return f"{self.storage_url}/object/public/{self.bucket_name}/{file_path}"
    
    async def get_signed_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        Get temporary signed URL for private files
        
        Args:
            file_path: Path within bucket
            expires_in: URL expiration time in seconds
            
        Returns:
            Signed URL
        """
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
                    logger.error(f"Delete failed: {response.status_code} - {response.text}")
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
                    logger.error(f"List files failed: {response.status_code} - {response.text}")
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
                    logger.error(f"Move failed: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error moving file: {e}")
            return False


# Global instance
storage_service = SupabaseStorageService()

