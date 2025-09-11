"""
Custom GPT Router - Handles document upload and custom tool generation
Similar to OpenAI's Custom GPTs with document knowledge integration
"""

import os
import uuid
import shutil
import logging
from typing import List, Any
from pydantic import SecretStr
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from services.db_service import db_service
from services.config_service import FILES_DIR, config_service

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/custom-gpt", tags=["custom-gpt"])


class CustomGPTRequest(BaseModel):
    name: str
    description: str
    instructions: str
    document_ids: List[str] = []


class ToolGenerationRequest(BaseModel):
    gpt_id: str
    tool_name: str
    tool_description: str
    instructions: str


@router.post("/upload-document")
async def upload_document(file: UploadFile = File(...)):
    """Upload a document for custom GPT knowledge base"""
    try:
        logger.info(f"📤 Uploading document: {file.filename}")
        logger.info(f"📊 File size: {file.size} bytes")
        logger.info(f"📄 MIME type: {file.content_type}")

        # Generate unique file ID
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename or "")[1]
        stored_filename = f"{file_id}{file_extension}"
        file_path = os.path.join(FILES_DIR, stored_filename)

        # Save file
        os.makedirs(FILES_DIR, exist_ok=True)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"💾 File saved to: {file_path}")

        # Store document metadata in database
        document_data = {
            "id": file_id,
            "original_name": file.filename,
            "stored_name": stored_filename,
            "file_path": file_path,
            "mime_type": file.content_type,
            "size": os.path.getsize(file_path),
            "uploaded_at": "NOW()",
        }

        await db_service.store_document(document_data)
        logger.info(f"✅ Document stored in database with ID: {file_id}")

        return JSONResponse(
            {"success": True, "document_id": file_id, "filename": file.filename}
        )

    except Exception as e:
        logger.error(f"❌ Failed to upload document: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(
            status_code=500, detail=f"Failed to upload document: {str(e)}"
        )


@router.post("/create-gpt")
async def create_custom_gpt(request: CustomGPTRequest):
    """Create a custom GPT with uploaded documents"""
    try:
        logger.info(f"🤖 Creating custom GPT: {request.name}")
        logger.info(f"📝 Description: {request.description}")
        logger.info(f"📚 Document IDs: {request.document_ids}")

        gpt_id = str(uuid.uuid4())

        # Store GPT configuration
        gpt_data = {
            "id": gpt_id,
            "name": request.name,
            "description": request.description,
            "instructions": request.instructions,
            "document_ids": request.document_ids,
            "created_at": "NOW()",
            "tools": [],
        }

        await db_service.store_custom_gpt(gpt_data)
        logger.info(f"✅ Custom GPT created with ID: {gpt_id}")

        return JSONResponse(
            {
                "success": True,
                "gpt_id": gpt_id,
                "message": f"Custom GPT '{request.name}' created successfully",
            }
        )

    except Exception as e:
        logger.error(f"❌ Failed to create custom GPT: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(
            status_code=500, detail=f"Failed to create custom GPT: {str(e)}"
        )


@router.post("/generate-tool")
async def generate_tool(request: ToolGenerationRequest):
    """Generate a custom tool based on GPT instructions and documents"""
    try:
        logger.info(f"🚀 Starting tool generation request")
        logger.info(f"🎯 GPT ID: {request.gpt_id}")
        logger.info(f"🔧 Tool Name: {request.tool_name}")
        logger.info(f"📝 Tool Description: {request.tool_description}")

        # Ensure config service is initialized
        logger.info("🔧 Ensuring config service is initialized...")
        await config_service.initialize()
        logger.info("✅ Config service initialized")

        # Get GPT data including documents
        logger.info(f"📊 Fetching GPT data for ID: {request.gpt_id}")
        gpt_data = await db_service.get_custom_gpt(request.gpt_id)
        if not gpt_data:
            logger.error(f"❌ Custom GPT not found: {request.gpt_id}")
            raise HTTPException(status_code=404, detail="Custom GPT not found")

        logger.info(f"✅ Found GPT: {gpt_data.get('name', 'Unknown')}")
        logger.info(f"📚 GPT has {len(gpt_data.get('document_ids', []))} documents")

        # Get document contents
        documents: List[dict[str, Any]] = []
        for doc_id in gpt_data.get("document_ids", []):
            logger.info(f"📄 Fetching document: {doc_id}")
            doc_data = await db_service.get_document(doc_id)
            if doc_data:
                documents.append(doc_data)
                logger.info(
                    f"✅ Loaded document: {doc_data.get('original_name', 'Unknown')}"
                )
            else:
                logger.warning(f"⚠️ Document not found: {doc_id}")

        logger.info(f"📚 Total documents loaded: {len(documents)}")

        # Generate the tool using AI
        logger.info("🤖 Importing tool generation service...")
        from services.tool_generation_service import tool_generation_service

        logger.info("🚀 Starting AI tool generation...")
        tool_code = await tool_generation_service.generate_tool(
            tool_name=request.tool_name,
            tool_description=request.tool_description,
            instructions=request.instructions,
            documents=documents,
            gpt_context=gpt_data,
        )

        logger.info(
            f"✅ Tool code generated successfully ({len(tool_code)} characters)"
        )

        # Save the generated tool
        tool_filename = f"{request.tool_name.lower().replace(' ', '_')}.py"
        tool_path = os.path.join(
            "/Users/harshsolanki/Developer/creative-forge-new/server/tools",
            tool_filename,
        )

        logger.info(f"💾 Saving tool to: {tool_path}")
        with open(tool_path, "w") as f:
            f.write(tool_code)

        logger.info(f"✅ Tool saved successfully")

        # Update GPT with new tool
        gpt_data["tools"].append(
            {
                "name": request.tool_name,
                "filename": tool_filename,
                "description": request.tool_description,
            }
        )

        await db_service.update_custom_gpt(request.gpt_id, gpt_data)
        logger.info(f"✅ GPT updated with new tool")

        return JSONResponse(
            {
                "success": True,
                "tool_filename": tool_filename,
                "message": f"Tool '{request.tool_name}' generated successfully",
            }
        )

    except Exception as e:
        logger.error(f"❌ Tool generation failed: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(
            status_code=500, detail=f"Failed to generate tool: {str(e)}"
        )


@router.get("/list-gpts")
async def list_custom_gpts():
    """List all custom GPTs"""
    try:
        logger.info("📋 Listing all custom GPTs")
        gpts = await db_service.list_custom_gpts()
        logger.info(f"✅ Found {len(gpts)} custom GPTs")
        return JSONResponse({"success": True, "gpts": gpts})
    except Exception as e:
        logger.error(f"❌ Failed to list GPTs: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to list GPTs: {str(e)}")


@router.get("/gpt/{gpt_id}")
async def get_custom_gpt(gpt_id: str):
    """Get custom GPT details"""
    try:
        logger.info(f"📊 Fetching GPT details: {gpt_id}")
        gpt_data = await db_service.get_custom_gpt(gpt_id)
        if not gpt_data:
            logger.error(f"❌ Custom GPT not found: {gpt_id}")
            raise HTTPException(status_code=404, detail="Custom GPT not found")
        logger.info(f"✅ Found GPT: {gpt_data.get('name', 'Unknown')}")
        return JSONResponse({"success": True, "gpt": gpt_data})
    except Exception as e:
        logger.error(f"❌ Failed to get GPT: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get GPT: {str(e)}")


@router.delete("/gpt/{gpt_id}")
async def delete_custom_gpt(gpt_id: str):
    """Delete a custom GPT"""
    try:
        logger.info(f"🗑️ Deleting GPT: {gpt_id}")
        await db_service.delete_custom_gpt(gpt_id)
        logger.info(f"✅ GPT deleted successfully: {gpt_id}")
        return JSONResponse({"success": True, "message": "GPT deleted successfully"})
    except Exception as e:
        logger.error(f"❌ Failed to delete GPT: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to delete GPT: {str(e)}")
