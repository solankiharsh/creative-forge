"""
Settings Service - Settings service module

This module is responsible for managing all application configuration settings, including:
- Proxy configuration (proxy settings)
- System prompts (system prompts)
- Other application configuration items

Main features:
1. Read and write JSON formatted settings file
2. Provide default settings configuration
3. Sensitive information masking (e.g. password)
4. Settings merge and update operations
5. Global settings status management

File structure:
- DEFAULT_SETTINGS: Default configuration template
- SettingsService: Core settings service class
- settings_service: Global service instance
- app_settings: Global settings cache
"""

import os
import traceback
import json

# User data directory path, use environment variable if available, otherwise use default path
USER_DATA_DIR = os.getenv(
    "USER_DATA_DIR",
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "user_data"),
)

# Global settings cache, used for quick access to settings during application runtime
app_settings = {}

# Default settings configuration template
# Defines the basic configuration structure and default values for the application
DEFAULT_SETTINGS = {
    "proxy": "system",  # Proxy setting: '' (no proxy), 'system' (use system proxy), or specific proxy URL address
    "enabled_knowledge": [],  # Enabled knowledge base ID list (for compatibility)
    "enabled_knowledge_data": [],  # Enabled knowledge base complete data list
}


class SettingsService:
    """
    Settings service class

    Responsible for managing all application configuration settings, including reading, writing, updating, etc.
    Use TOML format to store configuration files, support settings merge and sensitive information masking.

    Use TOML format to store configuration files, support settings merge and sensitive information masking.

    Attributes:
        root_dir (str): Project root directory path
        settings_file (str): Full path to the settings file
    """

    def __init__(self):
        """
        Initialize settings service

        Set project root directory and configuration file path.
        Configuration file path can be customized via environment variable SETTINGS_PATH.
        """
        self.root_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        self.settings_file = os.getenv(
            "SETTINGS_PATH", os.path.join(USER_DATA_DIR, "settings.json")
        )

    async def exists_settings(self):
        """
        Check if the settings file exists

        Returns:
            bool: If the settings file exists, return True, otherwise return False
        """
        return os.path.exists(self.settings_file)

    def get_settings(self):
        """
        Get all settings configuration (for API response)

        Returns:
            dict: Dictionary containing all settings, sensitive information has been masked
        """
        try:
            if not os.path.exists(self.settings_file):
                # If the settings file does not exist, create default settings file
                self.create_default_settings()

            # Read JSON configuration file
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)

            # Merge with default settings, ensure all required keys exist
            merged_settings = {**DEFAULT_SETTINGS}
            for key, value in settings.items():
                if (
                    key in merged_settings
                    and isinstance(merged_settings[key], dict)
                    and isinstance(value, dict)
                ):
                    # For dictionary type settings, perform deep merge
                    merged_settings[key].update(value)
                else:
                    # Other types directly overwrite
                    merged_settings[key] = value

            # Update global settings cache (store the unmasked complete version)
            global app_settings
            app_settings = merged_settings
            return merged_settings
        except Exception as e:
            print(f"Error loading settings: {e}")
            traceback.print_exc()
            return DEFAULT_SETTINGS

    def get_raw_settings(self):
        """
        Get raw settings (internal use, no sensitive information masking)

        This method returns the complete settings configuration, including sensitive information, mainly used for:
        1. System internal logic use
        2. Proxy configuration and other scenarios requiring complete information
        3. Settings verification and processing

        Returns:
            dict: Dictionary containing all settings, including sensitive information

        Note:
            This method returns data containing sensitive information,仅供内部使用，不应直接用于 API 响
        """
        try:
            if not os.path.exists(self.settings_file):
                # If the settings file does not exist, create default settings file
                self.create_default_settings()

            # Read JSON configuration file
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)

            # Merge with default settings
            merged_settings = {**DEFAULT_SETTINGS}
            for key, value in settings.items():
                if (
                    key in merged_settings
                    and isinstance(merged_settings[key], dict)
                    and isinstance(value, dict)
                ):
                    merged_settings[key].update(value)
                else:
                    merged_settings[key] = value

            # Update global settings cache
            global app_settings
            app_settings = merged_settings
            return merged_settings
        except Exception as e:
            print(f"Error loading raw settings: {e}")
            return DEFAULT_SETTINGS

    def get_proxy_config(self):
        """
        Get proxy configuration

        Returns:
            str: Proxy configuration string
                - '' : No proxy
                - 'system' : Use system proxy
                - URL address : Use specified proxy server
        """
        settings = self.get_raw_settings()
        return settings.get('proxy', '')

    def get_enabled_knowledge_ids(self):
        """
        Get enabled knowledge base ID list

        Returns:
            list: Enabled knowledge base ID list
        """
        settings = self.get_raw_settings()
        return settings.get('enabled_knowledge', [])

    async def update_enabled_knowledge(self, knowledge_ids):
        """
        Update enabled knowledge base list

        Args:
            knowledge_ids (list): Knowledge base ID list

        Returns:
            dict: Operation result
        """
        return await self.update_settings({"enabled_knowledge": knowledge_ids})

    def get_enabled_knowledge_data(self):
        """
        Get enabled knowledge base complete data list

        Returns:
            list: Knowledge base data list, each item contains name, description, content等信息
        """
        settings = self.get_raw_settings()
        return settings.get('enabled_knowledge_data', [])

    async def update_enabled_knowledge_data(self, knowledge_data_list):
        """
        Update enabled knowledge base complete data

        Args:
            knowledge_data_list (list): Knowledge base data list, containing complete knowledge base information

        Returns:
            dict: Operation result
        """
        # Update both ID list and complete data
        knowledge_ids = [kb.get('id', '') for kb in knowledge_data_list if kb.get('id')]
        return await self.update_settings(
            {
                "enabled_knowledge": knowledge_ids,
                "enabled_knowledge_data": knowledge_data_list,
            }
        )

    def create_default_settings(self):
        """
        Create default settings file

        When the settings file does not exist, create a new configuration file based on DEFAULT_SETTINGS template.
        It will automatically create the necessary directory structure.

        Raises:
            Exception: When file creation fails
        """
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)

            # Write default settings to JSON file
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(DEFAULT_SETTINGS, f, indent=2)
        except Exception as e:
            print(f"Error creating default settings: {e}")

    async def update_settings(self, data):
        """
        Update settings configuration

        This method will:
        1. Read existing settings, if the file does not exist use default settings
        2. Merge new data with existing settings (deep merge dictionary type)
        3. Save updated settings to file
        4. Update global settings cache

        Args:
            data (dict): Data to be updated, can be partial settings

        Returns:
            dict: Dictionary containing operation status and message
                - status (str): "success" or "error"
                - message (str): Description of operation result

        Example:
            result = await settings_service.update_settings({
                "proxy": {"enable": True, "url": "http://proxy.com:8080"}
            })
        """
        try:
            # Load existing settings, if file does not exist use default settings
            existing_settings = DEFAULT_SETTINGS.copy()
            if os.path.exists(self.settings_file):
                try:
                    with open(self.settings_file, 'r', encoding='utf-8') as f:
                        existing_settings = json.load(f)
                except Exception as e:
                    print(f"Error reading existing settings: {e}")

            # Merge new data to existing settings
            for key, value in data.items():
                if (
                    key in existing_settings
                    and isinstance(existing_settings[key], dict)
                    and isinstance(value, dict)
                ):
                    # For dictionary type, perform deep merge instead of replace
                    existing_settings[key].update(value)
                else:
                    # Other types directly overwrite
                    existing_settings[key] = value

            # Ensure the directory exists
            os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)

            # Save updated settings to file
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(existing_settings, f, indent=2)

            # Update global settings cache
            global app_settings
            app_settings = existing_settings

            return {"status": "success", "message": "Settings updated successfully"}
        except Exception as e:
            traceback.print_exc()
            return {"status": "error", "message": str(e)}


# Create global settings service instance
# The entire application uses this singleton instance to manage settings
settings_service = SettingsService()

# Initialize settings when module is imported
# Ensure global settings cache is loaded when application starts
settings_service.get_raw_settings()
