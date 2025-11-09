"""
Tool Confirmation Models
Request/Response models for tool confirmation operations
"""

from pydantic import BaseModel


class ToolConfirmationRequest(BaseModel):
    session_id: str
    tool_call_id: str
    confirmed: bool

