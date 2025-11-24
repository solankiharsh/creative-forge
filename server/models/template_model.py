"""
Template Models
Request/Response models for template operations
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class GenerateTemplateAssetRequest(BaseModel):
    prompt: str


class CreateUserTemplateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    canvas_id: Optional[str] = None
    session_id: Optional[str] = None
    messages: Optional[List[Dict[str, Any]]] = None
    canvas_data: Optional[Dict[str, Any]] = None
    thumbnail: Optional[str] = None
    tags: Optional[List[str]] = []


class CreateTemplateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    model: str
    provider: str
    thumbnail: Optional[str] = None
    workflow: Dict[str, Any]
    is_public: bool = False
    tags: Optional[List[str]] = []
    # For persona templates: the full prompt template (markdown) that defines the persona
    persona_prompt_template: Optional[str] = None

