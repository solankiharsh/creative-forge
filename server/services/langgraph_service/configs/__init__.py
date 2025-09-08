"""Agent configuration module

This module contains all agent configuration definitions. These configuration classes are used to define the behavior, tools, and system prompts of the agents.
The actual agent instances are created by the AgentManager based on these configurations.
"""

from .base_config import BaseAgentConfig, create_handoff_tool, ToolConfig
from .planner_config import PlannerAgentConfig
from .image_designer_config import ImageDesignerAgentConfig
from .video_designer_config import VideoDesignerAgentConfig

__all__ = [
    'BaseAgentConfig',
    'ToolConfig',
    'create_handoff_tool',
    'PlannerAgentConfig',
    'ImageDesignerAgentConfig',
    'VideoDesignerAgentConfig',
]
