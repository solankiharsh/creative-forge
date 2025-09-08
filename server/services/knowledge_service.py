"""
Knowledge Service - Knowledge base service module

This module is responsible for managing knowledge base related features:
- Get enabled knowledge base data from local settings
- Provide a unified knowledge base access interface

Architecture:
- Frontend gets knowledge base data from cloud API
- Frontend stores enabled knowledge base data in local settings
- Python local service reads knowledge base data from settings directly, without accessing cloud API

Main features:
1. Get enabled knowledge base data from settings
2. Provide formatted knowledge base information access interface
3. Integrate with settings service to manage knowledge base data
"""

from typing import List, Dict, Any
from .settings_service import settings_service


class KnowledgeService:
    """
    Knowledge base service class

    Responsible for managing and accessing knowledge base data from local settings
    """

    def __init__(self):
        """Initialize knowledge base service"""
        pass

    def get_enabled_knowledge_ids(self) -> List[str]:
        """
        Get user enabled knowledge base ID list

        Returns:
            List[str]: Enabled knowledge base ID list
        """
        return settings_service.get_enabled_knowledge_ids()

    def get_enabled_knowledge_data(self) -> List[Dict[str, Any]]:
        """
        Get user enabled knowledge base data list

        Returns:
            List[Dict[str, Any]]: Knowledge base data list
        """
        return settings_service.get_enabled_knowledge_data()

    def list_user_enabled_knowledge(self) -> List[Dict[str, Any]]:
        """
        Get user enabled knowledge base detailed information list

        This is the main external interface, returning a list of knowledge bases containing name, description, and content information

        Returns:
            List[Dict[str, Any]]: Knowledge base information list, each item contains:
                - id: Knowledge base ID
                - name: Knowledge base name
                - description: Knowledge base description
                - content: Knowledge base content
                - cover: Cover image URL
                - is_public: Whether public
                - created_at: Creation time
                - updated_at: Update time
        """
        knowledge_list = self.get_enabled_knowledge_data()

        # ensure the returned data contains necessary fields
        formatted_list = []
        for kb in knowledge_list:
            formatted_kb = {
                'id': kb.get('id', ''),
                'name': kb.get('name', ''),
                'description': kb.get('description', ''),
                'content': kb.get('content', ''),
                'cover': kb.get('cover', ''),
                'is_public': kb.get('is_public', False),
                'created_at': kb.get('created_at', ''),
                'updated_at': kb.get('updated_at', ''),
            }
            formatted_list.append(formatted_kb)

        return formatted_list

    async def update_enabled_knowledge_data(
        self, knowledge_data_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Update enabled knowledge base complete data

        Args:
            knowledge_data_list (List[Dict[str, Any]]): Knowledge base data list

        Returns:
            Dict[str, Any]: Operation result
        """
        return await settings_service.update_enabled_knowledge_data(knowledge_data_list)


# Create global knowledge base service instance
knowledge_service = KnowledgeService()


# Provide a convenient global function
def list_user_enabled_knowledge() -> List[Dict[str, Any]]:
    """
    Get user enabled knowledge base detailed information list (global function)

    This is a convenient global function, directly call to get user enabled knowledge base information

    Returns:
        List[Dict[str, Any]]: Knowledge base information list
    """
    return knowledge_service.list_user_enabled_knowledge()
