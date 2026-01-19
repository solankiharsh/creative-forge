import os
import traceback
import platform
import subprocess
import mimetypes
from fastapi import APIRouter, Request, HTTPException
from services.config_service import USER_DATA_DIR
from utils.logger_config import logger

router = APIRouter(prefix="/api")

WORKSPACE_ROOT = os.path.join(USER_DATA_DIR, "workspace")


def get_safe_path(base_dir: str, user_path: str) -> str:
    """
    Safely join a base directory with a user-provided path, preventing path traversal attacks.
    
    Args:
        base_dir: The base directory that the path must stay within
        user_path: The user-provided relative path
        
    Returns:
        The full path if it's safe
        
    Raises:
        HTTPException: If the path would escape the base directory
    """
    # Normalize the base directory to an absolute path
    base_dir = os.path.abspath(base_dir)
    
    # Join and normalize the full path
    full_path = os.path.normpath(os.path.join(base_dir, user_path))
    
    # Ensure the resulting path is within the base directory
    # Use os.path.commonpath to check if full_path is under base_dir
    try:
        common = os.path.commonpath([base_dir, full_path])
        if common != base_dir:
            raise HTTPException(
                status_code=400,
                detail="Invalid path: path traversal detected"
            )
    except ValueError:
        # commonpath raises ValueError if paths are on different drives (Windows)
        raise HTTPException(
            status_code=400,
            detail="Invalid path: path traversal detected"
        )
    
    return full_path


@router.post("/update_file")
async def update_file(request: Request):
    try:
        data = await request.json()
        path = data["path"]
        full_path = get_safe_path(WORKSPACE_ROOT, path)
        content = data["content"]
        with open(full_path, "w") as f:
            f.write(content)
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        return {"error": str(e), "path": path}


@router.post("/create_file")
async def create_file(request: Request):
    data = await request.json()
    rel_dir = data["rel_dir"]
    # Validate the relative directory path
    safe_dir = get_safe_path(WORKSPACE_ROOT, rel_dir)
    path = os.path.join(safe_dir, 'Untitled.md')
    # Split the path into directory, filename, and extension
    dir_name, base_name = os.path.split(path)
    name, ext = os.path.splitext(base_name)

    candidate_path = path
    counter = 1
    while os.path.exists(candidate_path):
        # Generate new filename with incremented counter
        new_base = f"{name} {counter}{ext}"
        candidate_path = os.path.join(dir_name, new_base)
        counter += 1
    logger.debug(f'candidate_path: {candidate_path}')
    os.makedirs(os.path.dirname(candidate_path), exist_ok=True)
    with open(candidate_path, "w") as f:
        f.write("")
    return {"path": os.path.relpath(candidate_path, WORKSPACE_ROOT)}


@router.post("/delete_file")
async def delete_file(request: Request):
    data = await request.json()
    path = data["path"]
    # Validate the path is within workspace
    full_path = get_safe_path(WORKSPACE_ROOT, path)
    os.remove(full_path)
    return {"success": True}


@router.post("/rename_file")
async def rename_file(request: Request):
    try:
        data = await request.json()
        old_path = data["old_path"]
        old_path = get_safe_path(WORKSPACE_ROOT, old_path)
        new_title = data["new_title"]
        # Validate new_title doesn't contain path separators or traversal sequences
        if os.path.sep in new_title or '/' in new_title or '..' in new_title:
            raise HTTPException(
                status_code=400,
                detail="Invalid filename: path separators or traversal sequences not allowed"
            )
        if os.path.exists(old_path):
            new_path = os.path.join(os.path.dirname(old_path), new_title)
            # Double-check the new path is still within workspace
            get_safe_path(WORKSPACE_ROOT, os.path.relpath(new_path, WORKSPACE_ROOT))
            os.rename(old_path, new_path)
            return {"success": True, "path": new_path}
        else:
            return {"error": f"File {old_path} does not exist", "path": old_path}
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        return {"error": str(e)}


@router.post("/read_file")
async def read_file(request: Request):
    try:
        data = await request.json()
        path = data["path"]
        full_path = get_safe_path(WORKSPACE_ROOT, path)
        if os.path.exists(full_path):
            with open(full_path, "r") as f:
                content = f.read()
                return {"content": content}
        else:
            return {"error": f"File {path} does not exist", "path": path}
    except HTTPException:
        raise
    except Exception as e:
        return {"error": str(e), "path": path}


@router.get("/list_files_in_dir")
async def list_files_in_dir(rel_path: str):
    try:
        full_path = get_safe_path(WORKSPACE_ROOT, rel_path)
        files = os.listdir(full_path)
        file_nodes = []
        for file in files:
            file_path = os.path.join(full_path, file)
            file_nodes.append(
                {
                    "name": file,
                    "is_dir": os.path.isdir(file_path),
                    "rel_path": os.path.join(rel_path, file),
                    "mtime": os.path.getmtime(file_path),  # Get modification time
                }
            )
        # Sort by modification time in descending order
        file_nodes.sort(key=lambda x: x["mtime"], reverse=True)
        # Remove mtime from response as it was only used for sorting
        for node in file_nodes:
            node.pop("mtime")
        return file_nodes
    except Exception as e:
        return []


@router.post("/open_folder_in_explorer")
async def open_folder_in_explorer(request: Request):
    """
    Open the specified folder in the system file browser

    Args:
        request: Request containing the folder path

    Returns:
        Operation result
    """
    try:
        data = await request.json()
        folder_path = data.get("path")

        if not folder_path:
            raise HTTPException(status_code=400, detail="Missing folder path")

        # Verify that the path exists and is a folder
        if not os.path.exists(folder_path):
            raise HTTPException(status_code=404, detail="Folder not found")

        if not os.path.isdir(folder_path):
            raise HTTPException(status_code=400, detail="Path is not a directory")

        # Open the file manager according to different operating systems
        system = platform.system()

        if system == "Windows":
            # Windows
            subprocess.run(["explorer", folder_path], check=True)
        elif system == "Darwin":
            # macOS
            subprocess.run(["open", folder_path], check=True)
        elif system == "Linux":
            # Linux
            subprocess.run(["xdg-open", folder_path], check=True)
        else:
            raise HTTPException(
                status_code=500, detail=f"Unsupported operating system: {system}"
            )

        return {"success": True, "message": "Folder opened in system explorer"}

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"Failed to open folder: {str(e)}")
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error opening folder: {str(e)}")


@router.get("/browse_filesystem")
async def browse_filesystem(path: str = ""):
    """
    Browse the file system of any location on the computer

    Args:
        path: The path to browse, if empty, start from the user's home directory

    Returns:
        List containing folder and file information
    """
    try:
        # If path is empty, start from the user's home directory
        if not path:
            path = os.path.expanduser("~")

        # Ensure that the path exists and is accessible
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail="Path not found")

        if not os.path.isdir(path):
            raise HTTPException(status_code=400, detail="Path is not a directory")

        items = []

        try:
            # Get all items in the directory
            for item in os.listdir(path):
                item_path = os.path.join(path, item)

                # Skip hidden files (optional)
                if item.startswith('.'):
                    continue

                try:
                    stat = os.stat(item_path)
                    is_dir = os.path.isdir(item_path)

                    # Get file type
                    file_type = "folder" if is_dir else get_file_type(item_path)

                    # Get file size (only for files)
                    size = stat.st_size if not is_dir else None

                    # Get modification time
                    mtime = stat.st_mtime

                    # Check if it is an image or video file
                    is_media = file_type in ["image", "video"]

                    item_info = {
                        "name": item,
                        "path": item_path,
                        "type": file_type,
                        "size": size,
                        "mtime": mtime,
                        "is_directory": is_dir,
                        "is_media": is_media,
                        "has_thumbnail": is_media,  # Can generate thumbnail
                    }

                    items.append(item_info)

                except (OSError, PermissionError):
                    # Skip files that cannot be accessed
                    continue

        except PermissionError:
            raise HTTPException(status_code=403, detail="Permission denied")

        # Sort by type and name: folders first, then by name
        items.sort(key=lambda x: (not x["is_directory"], x["name"].lower()))

        return {
            "current_path": path,
            "parent_path": (
                os.path.dirname(path) if path != os.path.dirname(path) else None
            ),
            "items": items,
        }

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/get_media_files")
async def get_media_files(path: str):
    """
    Get all media files (images and videos) in the specified folder

    Args:
        path: Folder path

    Returns:
        List of media files
    """
    try:
        if not os.path.exists(path) or not os.path.isdir(path):
            raise HTTPException(status_code=400, detail="Invalid directory path")

        media_files = []

        try:
            for item in os.listdir(path):
                item_path = os.path.join(path, item)

                if os.path.isfile(item_path):
                    file_type = get_file_type(item_path)

                    if file_type in ["image", "video"]:
                        stat = os.stat(item_path)

                        media_files.append(
                            {
                                "name": item,
                                "path": item_path,
                                "type": file_type,
                                "size": stat.st_size,
                                "mtime": stat.st_mtime,
                            }
                        )

        except PermissionError:
            raise HTTPException(status_code=403, detail="Permission denied")

        # Sort by modification time
        media_files.sort(key=lambda x: x["mtime"], reverse=True)

        return media_files

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/get_file_thumbnail")
async def get_file_thumbnail(file_path: str):
    """
    Get the thumbnail information of the file

    Args:
        file_path: File path

    Returns:
        Thumbnail information or file information
    """
    try:
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found")

        file_type = get_file_type(file_path)

        return {
            "path": file_path,
            "type": file_type,
            "exists": True,
            "can_preview": file_type in ["image", "video"],
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_file_type(file_path: str) -> str:
    """
    Determine the file type based on the file extension

    Args:
        file_path: File path

    Returns:
        File type: 'image', 'video', 'audio', 'document', 'archive', 'code', 'file'
    """
    if os.path.isdir(file_path):
        return "folder"

    _, ext = os.path.splitext(file_path.lower())

    image_extensions = {
        '.jpg',
        '.jpeg',
        '.png',
        '.gif',
        '.bmp',
        '.tiff',
        '.webp',
        '.svg',
        '.ico',
    }
    video_extensions = {
        '.mp4',
        '.avi',
        '.mkv',
        '.mov',
        '.wmv',
        '.flv',
        '.webm',
        '.m4v',
        '.3gp',
    }
    audio_extensions = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a'}
    document_extensions = {'.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.pages'}
    archive_extensions = {'.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz'}
    code_extensions = {
        '.py',
        '.js',
        '.html',
        '.css',
        '.java',
        '.cpp',
        '.c',
        '.php',
        '.rb',
        '.go',
        '.rs',
    }

    if ext in image_extensions:
        return "image"
    elif ext in video_extensions:
        return "video"
    elif ext in audio_extensions:
        return "audio"
    elif ext in document_extensions:
        return "document"
    elif ext in archive_extensions:
        return "archive"
    elif ext in code_extensions:
        return "code"
    else:
        return "file"


@router.get("/get_file_info")
async def get_file_info(file_path: str):
    """
    Get detailed information about the file

    Args:
        file_path: File path

    Returns:
        Detailed information about the file
    """
    try:
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found")

        stat = os.stat(file_path)
        file_type = get_file_type(file_path)

        return {
            "name": os.path.basename(file_path),
            "path": file_path,
            "type": file_type,
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "ctime": stat.st_ctime,
            "is_directory": os.path.isdir(file_path),
            "is_media": file_type in ["image", "video"],
            "mime_type": mimetypes.guess_type(file_path)[0]
            or "application/octet-stream",
        }

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
