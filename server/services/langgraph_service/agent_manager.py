from typing import List, Dict, Any, Optional
from langgraph.prebuilt import create_react_agent  # type: ignore
from langgraph.graph.graph import CompiledGraph
from langchain_core.tools import BaseTool
from models.tool_model import ToolInfoJson
from services.langgraph_service.configs.image_vide_creator_config import (
    ImageVideoCreatorAgentConfig,
)
from .configs import PlannerAgentConfig, create_handoff_tool, BaseAgentConfig
from services.tool_service import tool_service


class AgentManager:
    """
    AgentManager is responsible for creating and managing all agents.
    This class is responsible for getting agent configurations and creating actual LangGraph agents.
    """

    @staticmethod
    def create_agents(
        model: Any, tool_list: List[ToolInfoJson], system_prompt: str = ""
    ) -> List[CompiledGraph]:
        """Create all agents

        Args:
            model: language model instance
            registered_tools: registered tool names
            system_prompt: system prompt

        Returns:
            List[Any]: created agents
        """
        # filter tools for different agent types
        image_tools = [tool for tool in tool_list if tool.get('type') == 'image']
        video_tools = [tool for tool in tool_list if tool.get('type') == 'video']

        print(f"📸 image tools: {image_tools}")
        print(f"🎬 video tools: {video_tools}")

        planner_config = PlannerAgentConfig()
        planner_agent = AgentManager._create_langgraph_agent(model, planner_config)

        # image_designer_config = ImageDesignerAgentConfig(
        #     image_tools, system_prompt)
        # print('👇image_designer_config tools', image_designer_config.tools)
        # print('👇image_designer_config system_prompt', image_designer_config.system_prompt)
        # image_designer_agent = AgentManager._create_langgraph_agent(
        #     model, image_designer_config)

        # video_designer_config = VideoDesignerAgentConfig(
        #     video_tools)
        # video_designer_agent = AgentManager._create_langgraph_agent(
        #     model, video_designer_config)

        image_video_creator_config = ImageVideoCreatorAgentConfig(tool_list)
        image_video_creator_agent = AgentManager._create_langgraph_agent(
            model, image_video_creator_config
        )

        return [planner_agent, image_video_creator_agent]

    @staticmethod
    def _create_langgraph_agent(model: Any, config: BaseAgentConfig) -> CompiledGraph:
        """Create a single LangGraph agent based on the configuration

        Args:
            model: language model instance
            config: agent configuration dictionary

        Returns:
            Any: created LangGraph agent instance
        """
        # create agent handoff tools
        handoff_tools: List[BaseTool] = []
        for handoff in config.handoffs:
            handoff_tool = create_handoff_tool(
                agent_name=handoff['agent_name'],
                description=handoff['description'],
            )
            if handoff_tool:
                handoff_tools.append(handoff_tool)

        # get business tools
        business_tools: List[BaseTool] = []
        missing_tools = []
        for tool_json in config.tools:
            tool_id = tool_json['id']
            tool = tool_service.get_tool(tool_id)
            if tool:
                business_tools.append(tool)
            else:
                missing_tools.append(tool_id)
        
        # 🔍 DEBUG: Log agent creation details
        print("\n" + "=" * 80)
        print(f"🤖 CREATING AGENT: {config.name}")
        print("=" * 80)
        print(f"System prompt length: {len(config.system_prompt)} chars")
        print(f"System prompt preview (first 500 chars):")
        print(config.system_prompt[:500])
        print(f"\nRequested tools ({len(config.tools)}):")
        for tool_json in config.tools:
            print(f"  - {tool_json['id']}")
        print(f"\nSuccessfully loaded tools ({len(business_tools)}):")
        for tool in business_tools:
            tool_name = getattr(tool, 'name', 'unknown')
            tool_desc = getattr(tool, 'description', 'no description')[:100]
            print(f"  ✅ {tool_name}: {tool_desc}...")
            # Check if it's the nano banana tool
            if 'gemini' in tool_name.lower() or 'nano' in tool_name.lower() or 'banana' in tool_name.lower():
                print(f"    ✅ NANO BANANA TOOL FOUND!")
                print(f"    Full description: {tool_desc}")
            # Check if it's Recraft v3
            if 'recraft' in tool_name.lower():
                print(f"    ✅ RECRAFT V3 TOOL FOUND!")
        if missing_tools:
            print(f"\n⚠️  MISSING TOOLS ({len(missing_tools)}):")
            for tool_id in missing_tools:
                print(f"  ❌ {tool_id}")
                # Check if tool exists in tool_service
                all_tools = tool_service.get_all_tools()
                if tool_id in all_tools:
                    print(f"      Tool exists in tool_service but get_tool() returned None")
                else:
                    print(f"      Tool NOT found in tool_service.get_all_tools()")
        print("=" * 80 + "\n")
        
        # create and return LangGraph agent
        return create_react_agent(
            name=config.name,
            model=model,
            tools=[*business_tools, *handoff_tools],
            prompt=config.system_prompt,
        )

    @staticmethod
    def get_last_active_agent(
        messages: List[Dict[str, Any]], agent_names: List[str]
    ) -> Optional[str]:
        """Get the last active agent

        Args:
            messages: message history
            agent_names: agent names

        Returns:
            Optional[str]: the last active agent name, if none, return None
        """
        for message in reversed(messages):
            if message.get('role') == 'assistant':
                message_name = message.get('name')
                if message_name and message_name in agent_names:
                    return message_name
        return None
