"""
Enhanced File Service with Supabase Storage Priority
Handles file serving with proper fallback logic for production deployments
"""

import os
from fastapi import HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from pathlib import Path
from services.config_service import FILES_DIR
from services.storage_service import storage_service
from utils.logger_config import logger
from typing import Optional, Dict, Any
import httpx


class EnhancedFileService:
    """Enhanced file service with Supabase Storage priority and proper fallback"""
    
    def __init__(self):
        self.files_dir = FILES_DIR
        self.storage_service = storage_service
        
    async def get_file_url(self, filename: str, prefer_storage: bool = True) -> str:
        """
        Get the best available URL for a file
        
        Args:
            filename: The filename to serve
            prefer_storage: Whether to prefer Supabase Storage over local files
            
        Returns:
            The best available URL for the file
        """
        # Use Supabase Storage as default, local database only when ENVIRONMENT=local
        environment = os.getenv('ENVIRONMENT', 'dev')
        is_local = environment in ['local', 'development']
        
        if is_local:
            # LOCAL environment: Use local database (original behavior)
            local_path = os.path.join(self.files_dir, filename)
            if os.path.exists(local_path):
                return f"/api/file/{filename}"
            else:
                raise HTTPException(status_code=404, detail="File not found")
        
        # DEV/PROD environment: Use Supabase Storage (enhanced behavior)
        if prefer_storage:
            try:
                # Try to get Supabase Storage URL first
                storage_url = await self.storage_service.get_public_url(f"canvases/{filename}")
                logger.info(f"✅ Using Supabase Storage URL: {storage_url}")
                return storage_url
            except Exception as e:
                logger.warning(f"⚠️ Supabase Storage unavailable: {e}")
                
                # Fallback to local file
                local_path = os.path.join(self.files_dir, filename)
                if os.path.exists(local_path):
                    logger.info(f"📁 Using local file fallback: {local_path}")
                    return f"/api/file/{filename}"
                else:
                    logger.error(f"❌ File not found in storage or local: {filename}")
                    raise HTTPException(status_code=404, detail="File not found")
        else:
            # Development mode: try local first, then Supabase
            local_path = os.path.join(self.files_dir, filename)
            if os.path.exists(local_path):
                logger.info(f"📁 Using local file: {local_path}")
                return f"/api/file/{filename}"
            else:
                # Fallback to Supabase Storage
                try:
                    storage_url = await self.storage_service.get_public_url(f"canvases/{filename}")
                    logger.info(f"✅ Using Supabase Storage fallback: {storage_url}")
                    return storage_url
                except Exception as e:
                    logger.error(f"❌ File not found anywhere: {filename} - {e}")
                    raise HTTPException(status_code=404, detail="File not found")
    
    async def serve_file(self, filename: str) -> FileResponse:
        """
        Serve a file with proper fallback logic
        
        Args:
            filename: The filename to serve
            
        Returns:
            FileResponse or RedirectResponse
        """
        # Use Supabase Storage as default, local database only when ENVIRONMENT=local
        environment = os.getenv('ENVIRONMENT', 'dev')
        is_local = environment in ['local', 'development']
        
        if is_local:
            # LOCAL environment: Use local database (original behavior)
            local_path = os.path.join(self.files_dir, filename)
            if os.path.exists(local_path):
                return FileResponse(local_path)
            else:
                raise HTTPException(status_code=404, detail="File not found")
        
        # DEV/PROD environment: Use Supabase Storage (enhanced behavior)
        try:
            # In production, prefer Supabase Storage first (persistent, shared, CDN-backed)
            # Local storage is ephemeral in containers and not shared across instances
            try:
                storage_url = await self.storage_service.get_public_url(f"canvases/{filename}")
                logger.info(f"✅ Redirecting to Supabase Storage: {storage_url}")
                return RedirectResponse(url=storage_url, status_code=307)
            except Exception as e:
                logger.warning(f"⚠️ Supabase Storage unavailable for {filename}: {e}")
                
                # Fallback to local storage only if Supabase is unavailable
                # This is a temporary fallback - files should be in Supabase Storage
                local_path = os.path.join(self.files_dir, filename)
                if os.path.exists(local_path):
                    logger.warning(f"📁 Using local storage fallback (ephemeral): {local_path}")
                    logger.warning(f"   ⚠️ This file should be in Supabase Storage for production use")
                    return FileResponse(local_path)
                else:
                    logger.error(f"❌ File not found in Supabase Storage or local: {filename}")
                    raise HTTPException(status_code=404, detail="File not found")
                
        except Exception as e:
            logger.error(f"❌ Error serving file {filename}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")
    
    async def get_asset_url_from_database(self, asset_data: Dict[str, Any]) -> str:
        """
        Get the best URL for an asset from database record
        
        Args:
            asset_data: Database record with file information
            
        Returns:
            The best available URL
        """
        # Priority: storage_url > file_path > generate from filename
        if asset_data.get('storage_url'):
            logger.info(f"✅ Using stored Supabase URL: {asset_data['storage_url']}")
            return asset_data['storage_url']
        
        if asset_data.get('file_path'):
            filename = os.path.basename(asset_data['file_path'])
            return await self.get_file_url(filename)
        
        # Fallback: try to construct from filename
        if 'filename' in asset_data:
            return await self.get_file_url(asset_data['filename'])
        
        raise HTTPException(status_code=404, detail="No valid file URL found")
    
    async def verify_file_exists(self, filename: str) -> bool:
        """
        Verify if a file exists in either local storage or Supabase Storage
        
        Args:
            filename: The filename to check
            
        Returns:
            True if file exists, False otherwise
        """
        # Check local storage
        local_path = os.path.join(self.files_dir, filename)
        if os.path.exists(local_path):
            return True
        
        # Check Supabase Storage
        try:
            storage_url = await self.storage_service.get_public_url(f"canvases/{filename}")
            # Make a HEAD request to verify the file exists
            response = httpx.head(storage_url, timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False
    
    async def get_file_info(self, filename: str) -> Dict[str, Any]:
        """
        Get comprehensive file information
        
        Args:
            filename: The filename to get info for
            
        Returns:
            Dictionary with file information
        """
        info = {
            'filename': filename,
            'local_exists': False,
            'storage_exists': False,
            'best_url': None,
            'storage_url': None
        }
        
        # Check local file
        local_path = os.path.join(self.files_dir, filename)
        if os.path.exists(local_path):
            info['local_exists'] = True
            info['local_size'] = os.path.getsize(local_path)
            info['local_mtime'] = os.path.getmtime(local_path)
        
        # Check Supabase Storage
        try:
            storage_url = await self.storage_service.get_public_url(f"canvases/{filename}")
            info['storage_url'] = storage_url
            
            # Verify storage file exists
            response = httpx.head(storage_url, timeout=5.0)
            if response.status_code == 200:
                info['storage_exists'] = True
                info['storage_size'] = int(response.headers.get('content-length', 0))
        except Exception as e:
            logger.warning(f"⚠️ Could not verify Supabase Storage file: {e}")
        
        # Determine best URL
        if info['storage_exists']:
            info['best_url'] = info['storage_url']
        elif info['local_exists']:
            info['best_url'] = f"/api/file/{filename}"
        
        return info


# Global instance
enhanced_file_service = EnhancedFileService()
