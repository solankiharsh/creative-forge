"""
Environment Configuration Service

This service reads configuration values from environment variables
(which are populated by Terraform/AWS infrastructure) and provides
them to the UI for auto-filling while allowing UI overrides.
"""

import os
import logging
from typing import Dict, Optional, Any
import copy
from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class EnvironmentConfigService:
    """Service for managing environment-based configuration"""
    
    def __init__(self):
        # Debug: Log some environment variables at startup
        logger.info("🔧 EnvironmentConfigService initializing...")
        
        # Try multiple locations, gracefully handle missing files
        env_paths = [
            Path(__file__).parent.parent / ".env",  # Project root
            Path(__file__).parent / ".env",  # Server directory  
            Path("/app/.env"),  # Docker container
            Path(".env"),  # Current working directory
        ]
        
        # Load environment variables from the first found file
        loaded_env_file = None
        for path in env_paths:
            if path.exists():
                load_dotenv(dotenv_path=path)
                loaded_env_file = path
                logger.info(f"Loaded environment variables from {path}")
                break
        
        if loaded_env_file:
            logger.info(f"ℹ️ No .env file found, using container environment variables")
        else:
            logger.info(f"ℹ️ No .env file found in any location.")
        
        # Log all environment variables that start with common prefixes
        all_env_vars = dict(os.environ)
        logger.info(f"📊 Total environment variables: {len(all_env_vars)}")
        
        # Log environment variables that might be relevant
        relevant_prefixes = ['OPENAI', 'GOOGLE', 'ANTHROPIC', 'RECRAFT', 'FREEPIK', 'DISCORD', 'COMFYUI', 'OLLAMA', 'LITELLM']
        logger.info("🔍 Scanning for relevant environment variables:")
        
        for prefix in relevant_prefixes:
            matching_vars = {k: v[:10] + "..." if len(v) > 10 else v for k, v in all_env_vars.items() if k.startswith(prefix)}
            if matching_vars:
                logger.info(f"   ✅ {prefix}*: {list(matching_vars.keys())}")
                for k, v in matching_vars.items():
                    logger.info(f"      • {k}: {v}")
            else:
                logger.info(f"   ❌ {prefix}*: No variables found")
        
        # Also check for AWS/ECS specific variables
        aws_vars = {k: v for k, v in all_env_vars.items() if any(keyword in k.upper() for keyword in ['AWS', 'ECS', 'TASK'])}
        if aws_vars:
            logger.info(f"🐳 AWS/ECS environment variables found: {len(aws_vars)}")
            for k in aws_vars.keys():
                logger.info(f"   • {k}")
        else:
            logger.info("🐳 No AWS/ECS environment variables found")
        
        # Log some common environment variables
        sample_env_vars = ['OPENAI_API_KEY', 'GOOGLE_API_KEY', 'ANTHROPIC_API_KEY', 'RECRAFT_API_KEY']
        logger.info("🔑 Checking specific API keys:")
        for var in sample_env_vars:
            value = os.getenv(var)
            if value:
                logger.info(f"   ✅ {var}: {value[:10]}...")
            else:
                logger.info(f"   ❌ {var}: Not found")
        
        logger.info("🎯 EnvironmentConfigService initialization complete")
        
        self.env_mapping = {
            # Map environment variable names to provider configurations
            'openai': {
                'api_key': 'OPENAI_API_KEY',
                'url': 'OPENAI_BASE_URL',
            },
            'google': {
                'api_key': 'GOOGLE_API_KEY',
            },
            'anthropic': {
                'api_key': 'ANTHROPIC_API_KEY',
            },
            'recraft': {
                'api_key': 'RECRAFT_API_KEY',
            },
            'freepik': {
                'api_key': 'FREEPIK_API_KEY',
            },
            'discord_midjourney': {
                'bot_token': 'DISCORD_MIDJOURNEY_BOT_TOKEN',
                'application_id': 'DISCORD_MIDJOURNEY_APPLICATION_ID',
                'channel_id': 'DISCORD_MIDJOURNEY_CHANNEL_ID',
                'guild_id': 'DISCORD_MIDJOURNEY_GUILD_ID',
            },
            'litellm': {
                'api_key': 'LITELLM_API_KEY',
                'url': 'LITELLM_BASE_URL',
            },
            'comfyui': {
                'url': 'COMFYUI_URL',
                'api_key': 'COMFYUI_API_KEY',
            },
            'ollama': {
                'url': 'OLLAMA_URL',
                'api_key': 'OLLAMA_API_KEY',
            }
        }
    
    def get_env_value(self, env_key: str, default: str = "") -> str:
        """
        Get value from environment variable
        
        Args:
            env_key: Environment variable name
            default: Default value if not found
            
        Returns:
            Environment variable value or default
        """
        value = os.getenv(env_key, default)
        if value:
            logger.info(f"Found environment value for {env_key}: {env_key[:10]}...")
        else:
            logger.debug(f"No environment value found for {env_key}")
        return value
    
    def get_provider_configs(self) -> Dict[str, Dict[str, str]]:
        """
        Get all provider configurations from environment variables
        
        Returns:
            Dictionary with provider configurations from environment
        """
        provider_configs = {}
        
        for provider, env_keys in self.env_mapping.items():
            provider_config = {}
            
            for config_key, env_key in env_keys.items():
                env_value = self.get_env_value(env_key)
                if env_value:
                    provider_config[config_key] = env_value
            
            # Only include provider if it has at least one configuration
            if provider_config:
                provider_configs[provider] = provider_config
        
        logger.info(f"Loaded environment configurations for {len(provider_configs)} providers")
        return provider_configs
    
    def get_all_env_values(self) -> Dict[str, str]:
        """
        Get all relevant environment values for the UI
        
        Returns:
            Dictionary of all environment variables that the UI can use
        """
        env_values = {}
        
        # Collect all environment variables that we care about
        all_env_keys = set()
        for provider_env_keys in self.env_mapping.values():
            all_env_keys.update(provider_env_keys.values())
        
        # Add additional environment variables that might be useful
        additional_env_keys = {
            'USER_DATA_DIR',
            'CONFIG_PATH', 
            'VITE_BASE_API_URL',
            'CORS_ORIGINS',
        }
        all_env_keys.update(additional_env_keys)
        
        # Get values for all keys
        for env_key in all_env_keys:
            value = self.get_env_value(env_key)
            if value:
                env_values[env_key] = value
        
        return env_values
    
    def merge_with_user_config(self, user_config: Dict[str, Any], env_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge user configuration with environment configuration
        User config takes precedence over environment config
        
        Args:
            user_config: Configuration from UI/user input
            env_config: Configuration from environment variables
            
        Returns:
            Merged configuration with user config taking precedence
        """
        merged_config = copy.deepcopy(env_config)
        
        # Deep merge user config over environment config
        for provider, provider_config in user_config.items():
            if provider in merged_config:
                # Merge provider-level configuration
                for key, value in provider_config.items():
                    if value:  # Only override if user provided a non-empty value
                        merged_config[provider][key] = value
            else:
                # Add new provider configuration
                merged_config[provider] = provider_config
        
        return merged_config


# Global instance
env_config_service = EnvironmentConfigService() 