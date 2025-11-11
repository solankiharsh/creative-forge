"""
Workflow Models
Request/Response models for workflow operations
"""

from typing import Optional
from pydantic import BaseModel


class CreateWorkflowRequest(BaseModel):
    name: str
    api_json: dict  # or str if you want it as string
    description: str
    inputs: list  # or str if you want it as string
    outputs: Optional[str] = None

