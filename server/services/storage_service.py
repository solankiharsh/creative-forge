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
            import json
            
            # Extract filename without directory prefix
            filename = os.path.basename(file_path)
            # Remove extension to get base name
            base_name, _ = os.path.splitext(filename)
            
            # Check for CDN metadata file
            cdn_metadata_path = os.path.join(FILES_DIR, f'{base_name}.cdn.txt')
            metadata_json_path = os.path.join(FILES_DIR, f'{base_name}.metadata.json')
            cdn_url: str | None = None
            if os.path.exists(cdn_metadata_path):
                with open(cdn_metadata_path, 'r') as f:
                    cdn_url = f.read().strip()
            
            # Fallback to metadata JSON if CDN text missing or empty
            if (not cdn_url or not cdn_url.startswith(('http://', 'https://'))) and os.path.exists(metadata_json_path):
                try:
                    with open(metadata_json_path, 'r', encoding='utf-8') as metadata_file:
                        metadata_payload = json.load(metadata_file)
                        cdn_url = metadata_payload.get('cdn_url') or cdn_url
                except Exception as metadata_error:
                    logger.debug(f"Could not parse CDN metadata JSON: {metadata_error}")
            
            # Optimization: Use CDN URL immediately for fast display, then switch to Supabase after background upload
            # This applies to any CDN (Freepik, Replicate, etc.) - CDN URLs may have expiration tokens
            supabase_url = f"{self.storage_url}/object/public/{self.bucket_name}/{file_path}"
            
            if cdn_url and cdn_url.startswith(('http://', 'https://')):
                local_file_path = os.path.join(FILES_DIR, filename)
                
                # Strategy: Use CDN URL immediately for fast display
                # Background upload happens async, and once complete, local file is cleaned up
                # After cleanup, we'll use Supabase URL on next access (more reliable long-term)
                
                # If local file doesn't exist, background upload likely completed and file was cleaned up
                # In this case, prefer Supabase URL (permanent, won't expire)
                if not os.path.exists(local_file_path):
                    # Upload completed and file cleaned up - use Supabase URL (permanent)
                    logger.debug(f"🌐 Upload completed, using Supabase URL (permanent): {supabase_url[:100]}...")
                    return supabase_url
                else:
                    # File exists locally - upload in progress or just started
                    # Use CDN URL immediately for fast display (optimization)
                    logger.debug(f"🌐 Using CDN URL immediately (fast display, upload in progress): {cdn_url[:100]}...")
                    return cdn_url
            
            # Default: return Supabase Storage URL
            logger.debug(f"🌐 Returning Supabase Storage URL: {supabase_url[:100]}...")
            return supabase_url
        except Exception as e:
            logger.debug(f"Could not check for CDN URL: {e}")
        
        # Fallback: return Supabase Storage URL
        supabase_url = f"{self.storage_url}/object/public/{self.bucket_name}/{file_path}"
        logger.debug(f"🌐 Returning Supabase Storage URL (fallback): {supabase_url[:100]}...")
        return supabase_url
    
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

