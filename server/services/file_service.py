"""
File Service for Creative Forge
Handles file operations, validation, security checks, and business logic.
"""

from loguru import logger
import hashlib
import time
from pathlib import Path
from typing import Optional, Dict, List, Union
from fastapi import HTTPException
from fastapi.responses import FileResponse, RedirectResponse
import os



class FileService:
    """Service class for handling file operations and validation"""

    def __init__(self, user_data_dir: Optional[str] = None):
        """Initialize the file service"""
        if user_data_dir:
            self.user_data_dir = Path(user_data_dir).resolve()  # Resolve to absolute path
        else:
            # Default to server/user_data/files
            self.user_data_dir = (Path(__file__).parent.parent / "user_data" / "files").resolve()

        # Ensure the directory exists
        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Log initialization details for debugging
        logger.info(f"🔧 FileService initializing...")
        logger.info(f"📂 User data directory: {self.user_data_dir}")
        logger.info(f"📂 Directory exists: {self.user_data_dir.exists()}")
        logger.info(f"📂 Directory is writable: {os.access(self.user_data_dir, os.W_OK) if self.user_data_dir.exists() else 'Unknown'}")
        
        # Count existing files
        if self.user_data_dir.exists():
            existing_files = list(self.user_data_dir.iterdir())
            image_files = [f for f in existing_files if f.is_file() and f.suffix.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.webp']]
            logger.info(f"📊 Found {len(existing_files)} total files, {len(image_files)} image files")
            
            # Log first few image files for debugging
            if image_files:
                logger.info(f"📋 Sample image files: {[f.name for f in image_files[:5]]}")
            else:
                logger.warning(f"⚠️ No image files found in directory")
        else:
            logger.error(f"❌ User data directory does not exist and could not be created")

        # File cache for metadata (in-memory cache)
        self._file_cache: Dict[
            str, Dict[str, Union[Dict[str, Union[str, int, float]], float]]
        ] = {}
        self._cache_ttl = 300  # 5 minutes cache TTL
        self._last_cache_cleanup = time.time()

        # Supported file types and their MIME types
        self.supported_extensions = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
            '.mp4': 'application/octet-stream',  # Supabase doesn't support video/mp4
            '.webm': 'application/octet-stream',  # Supabase doesn't support video/webm
            '.pdf': 'application/pdf',
            '.svg': 'image/svg+xml',
        }

        # Placeholder mapping for non-existing files
        # Updated to use files that actually exist or provide better fallbacks
        self.placeholder_mapping = {
            'draw-pose-to-video.jpg': '26ou9EbPKk.png',  # Use an existing file
            'zimomo-remix.jpg': 'CDQdCoAss_.png',        # Use an existing file  
            'draw-to-video.jpg': 'jSeaYNzhd6.png',       # Use an existing file
            'fashion-poster.jpg': 'G4x-FxRvQt.png',      # Use an existing file
            'moodboards.jpg': '7VgBxYPyEL.png',          # Use an existing file
            'rednote-poster.jpg': 'spm4Sc26-N.png',      # Use an existing file
            'rick-morty.jpg': 'b2BH1KbhxL.png',          # Use an existing file
            'gta-style.jpg': 'FaQYN8LVsk.png',           # Use an existing file
        }

        logger.info(f"✅ FileService initialized with directory: {self.user_data_dir}")
        logger.info(f"📋 Placeholder mappings configured: {len(self.placeholder_mapping)} mappings")

    def _cleanup_cache(self) -> None:
        """Clean up expired cache entries"""
        current_time = time.time()
        if current_time - self._last_cache_cleanup > 60:  # Clean up every minute
            expired_keys = [
                key
                for key, data in self._file_cache.items()
                if current_time - data.get('cached_at', 0) > self._cache_ttl
            ]
            for key in expired_keys:
                del self._file_cache[key]
            self._last_cache_cleanup = current_time
            if expired_keys:
                logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")

    def _get_cache_key(self, filename: str) -> str:
        """Generate cache key for a file"""
        return hashlib.md5(filename.encode()).hexdigest()

    def _get_cached_metadata(self, filename: str) -> Optional[Dict]:
        """Get cached metadata for a file"""
        self._cleanup_cache()
        cache_key = self._get_cache_key(filename)
        cached_data = self._file_cache.get(cache_key)

        if (
            cached_data
            and time.time() - cached_data.get('cached_at', 0) < self._cache_ttl
        ):
            logger.debug(f"Cache hit for {filename}")
            return cached_data.get('metadata')

        return None

    def _cache_metadata(self, filename: str, metadata: Dict) -> None:
        """Cache metadata for a file"""
        cache_key = self._get_cache_key(filename)
        self._file_cache[cache_key] = {'metadata': metadata, 'cached_at': time.time()}
        logger.debug(f"Cached metadata for {filename}")

    def get_content_type(self, filename: str) -> Optional[str]:
        """Determine content type based on file extension"""
        ext = Path(filename).suffix.lower()
        return self.supported_extensions.get(ext)

    def validate_file_path(self, filename: str) -> Path:
        """Validate file path and prevent directory traversal attacks"""
        # Check if this is a placeholder request
        if filename in self.placeholder_mapping:
            filename = self.placeholder_mapping[filename]
            logger.info(f"Placeholder mapping: {Path(filename).name} -> {filename}")

        # Normalize the filename to prevent path manipulation
        safe_filename = Path(filename).name

        # Construct the full file path
        file_path = self.user_data_dir / safe_filename

        # Security check: ensure the file is within the user_data/files directory
        try:
            file_path = file_path.resolve()
            if not file_path.is_relative_to(self.user_data_dir.resolve()):
                raise HTTPException(
                    status_code=403, detail="Access denied: Invalid file path"
                )
        except (ValueError, RuntimeError):
            raise HTTPException(
                status_code=403, detail="Access denied: Invalid file path"
            )

        return file_path

    async def serve_file(self, filename: str) -> FileResponse:
        """
        Serve a file with proper validation and security checks
        Uses Supabase Storage by default, local files only when ENVIRONMENT=local

        Args:
            filename: The name of the file to serve

        Returns:
            FileResponse or RedirectResponse with the requested file

        Raises:
            HTTPException: If file not found or access denied
        """
        # Check environment - use local only when explicitly set to local/development
        environment = os.getenv('ENVIRONMENT', 'dev')
        is_local = environment in ['local', 'development']
        
        if is_local:
            # LOCAL environment: Use local files only
            try:
                # Validate and get the file path
                file_path = self.validate_file_path(filename)
                
                logger.info(f"🔍 [LOCAL] Attempting to serve file: {filename}")
                logger.info(f"📁 Full file path: {file_path}")

                # Check if file exists
                if not file_path.exists():
                    logger.warning(f"❌ [LOCAL] File not found: {filename}")
                    raise HTTPException(status_code=404, detail="File not found")

                # Get content type
                content_type = self.get_content_type(filename)
                
                # Get file size for Range request handling
                file_size = file_path.stat().st_size
                
                # Create file response with proper Range support
                response = FileResponse(
                    file_path, 
                    media_type=content_type, 
                    filename=filename,
                    # Disable automatic Range handling to prevent 416 errors
                    # We'll handle Range requests manually if needed
                )

                # Add security and caching headers
                cache_duration = 86400 if content_type and content_type.startswith('image/') else 3600
                
                response.headers.update(
                    {
                        "Cache-Control": f"public, max-age={cache_duration}, immutable",
                        "Accept-Ranges": "bytes",
                        "Content-Length": str(file_size),
                        "ETag": f'"{hashlib.md5(str(file_path.stat().st_mtime).encode()).hexdigest()}"',
                        "Last-Modified": time.strftime(
                            '%a, %d %b %Y %H:%M:%S GMT',
                            time.gmtime(file_path.stat().st_mtime),
                        ),
                        "X-Content-Type-Options": "nosniff",
                        "X-Frame-Options": "DENY",
                    }
                )

                logger.info(f"✅ [LOCAL] Successfully served file: {filename}")
                return response

            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"❌ [LOCAL] Error serving file {filename}: {str(e)}")
                raise HTTPException(status_code=500, detail="Internal server error")
        
        # DEV/PROD environment: Use Supabase Storage by default
        try:
            from services.storage_service import storage_service
            
            # Try Supabase Storage first (default)
            storage_path = f"canvases/{filename}"
            try:
                file_exists = await storage_service.file_exists(storage_path)
                
                if file_exists:
                    storage_url = storage_service.get_public_url(storage_path)
                    logger.debug(f"✅ [SUPABASE] File found: {filename}")
                    return RedirectResponse(url=storage_url, status_code=307)
                else:
                    logger.debug(f"ℹ️ [SUPABASE] File not in storage: {filename}, checking local...")
            except Exception as e:
                logger.debug(f"⚠️ [SUPABASE] Storage check failed for {filename}: {e}, checking local...")
            
            # Fallback to local file if Supabase doesn't have it
            file_path = self.validate_file_path(filename)
            
            if file_path.exists():
                logger.debug(f"📁 [FALLBACK] Serving from local: {filename}")
                content_type = self.get_content_type(filename)
                file_size = file_path.stat().st_size
                response = FileResponse(
                    file_path, media_type=content_type, filename=filename
                )
                cache_duration = 86400 if content_type and content_type.startswith('image/') else 3600
                response.headers.update({
                    "Cache-Control": f"public, max-age={cache_duration}, immutable",
                    "Accept-Ranges": "bytes",
                    "Content-Length": str(file_size),
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                })
                return response
            else:
                logger.error(f"❌ [SUPABASE] File not found in storage or local: {filename}")
                raise HTTPException(status_code=404, detail="File not found")
                
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"❌ [SUPABASE] Error serving file {filename}: {str(e)}")
            raise HTTPException(status_code=500, detail="Internal server error")

    async def handle_serve_file_request(self, file_path: str) -> FileResponse:
        """
        Handle /api/serve_file?file_path=... requests
        Uses Supabase Storage by default, local files only when ENVIRONMENT=local

        Args:
            file_path: The file path from the query parameter (may be URL encoded)

        Returns:
            FileResponse or RedirectResponse with the requested file
        """
        import urllib.parse
        
        # URL decode the file path first
        decoded_path = urllib.parse.unquote(file_path)
        
        # Extract filename from file_path - handle various path formats
        filename = Path(decoded_path).name
        
        # Check if this is a placeholder request (for template/demo images only)
        if filename in self.placeholder_mapping:
            mapped_filename = self.placeholder_mapping[filename]
            logger.debug(f"📋 Placeholder mapping: {filename} -> {mapped_filename}")
            filename = mapped_filename
        
        # Serve the file (will use Supabase by default or local based on ENVIRONMENT)
        return await self.serve_file(filename)

    def list_available_files(self) -> List[Dict[str, Union[str, int, float]]]:
        """
        List all available files with metadata

        Returns:
            List of file information dictionaries
        """
        try:
            files: List[Dict[str, Union[str, int, float]]] = []
            for file_path in self.user_data_dir.iterdir():
                if file_path.is_file():
                    # Check cache first
                    cached_metadata = self._get_cached_metadata(file_path.name)
                    if cached_metadata:
                        files.append(cached_metadata)
                        continue

                    # Generate metadata
                    stat = file_path.stat()
                    metadata = {
                        'name': file_path.name,
                        'size': stat.st_size,
                        'size_human': self._format_file_size(stat.st_size),
                        'modified': stat.st_mtime,
                        'modified_human': time.strftime(
                            '%Y-%m-%d %H:%M:%S', time.localtime(stat.st_mtime)
                        ),
                        'type': self.get_content_type(file_path.name) or 'unknown',
                        'extension': file_path.suffix.lower(),
                        'hash': self._calculate_file_hash(file_path),
                    }

                    # Cache the metadata
                    self._cache_metadata(file_path.name, metadata)
                    files.append(metadata)

            # Sort by modification time (newest first)
            files.sort(key=lambda x: x['modified'], reverse=True)
            return files

        except Exception as e:
            logger.error(f"Error listing files: {str(e)}")
            return []

    def get_file_info(
        self, filename: str
    ) -> Optional[Dict[str, Union[str, int, float]]]:
        """
        Get information about a specific file

        Args:
            filename: The name of the file

        Returns:
            File information dictionary or None if not found
        """
        try:
            # Check cache first
            cached_metadata = self._get_cached_metadata(filename)
            if cached_metadata:
                return cached_metadata

            file_path = self.validate_file_path(filename)

            if not file_path.exists():
                return None

            # Generate metadata
            stat = file_path.stat()
            metadata = {
                'name': file_path.name,
                'size': stat.st_size,
                'size_human': self._format_file_size(stat.st_size),
                'modified': stat.st_mtime,
                'modified_human': time.strftime(
                    '%Y-%m-%d %H:%M:%S', time.localtime(stat.st_mtime)
                ),
                'type': self.get_content_type(file_path.name) or 'unknown',
                'extension': file_path.suffix.lower(),
                'path': str(file_path),
                'hash': self._calculate_file_hash(file_path),
            }

            # Cache the metadata
            self._cache_metadata(filename, metadata)
            return metadata

        except Exception as e:
            logger.error(f"Error getting file info for {filename}: {str(e)}")
            return None

    def _format_file_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format"""
        if size_bytes == 0:
            return "0B"

        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1

        return f"{size_bytes:.1f}{size_names[i]}"

    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate MD5 hash of a file"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.warning(f"Could not calculate hash for {file_path}: {e}")
            return ""


# Create a global instance
from .config_service import FILES_DIR
file_service = FileService(FILES_DIR)
