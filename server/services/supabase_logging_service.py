"""
Supabase Logging Service
Handles authentication, bot registration, and AI interaction logging to Supabase
"""

import os
import json
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import httpx
from loguru import logger


@dataclass
class BotLogData:
    """Data structure for bot logging"""
    request_timestamp: str
    response_timestamp: str
    user_message: Optional[str] = None
    system_prompt: Optional[str] = None
    response_text: Optional[str] = None
    input_attachments: Optional[Dict[str, Any]] = None
    output_attachments: Optional[Dict[str, Any]] = None
    chat_history_length: Optional[int] = None
    duration: Optional[float] = None
    cost: Optional[float] = None
    thread_id: Optional[str] = None
    additional_metadata: Optional[Dict[str, Any]] = None


class SupabaseLoggingService:
    """Service for logging AI bot interactions to Supabase"""
    
    def __init__(self):
        self.base_url = os.getenv('BOTLOG_ENDPOINT_BASE', 'https://hxahxetavymrpkwtqeay.supabase.co')
        self.api_key = os.getenv('BOTLOG_API_KEY', '')
        self.email = os.getenv('BOTLOG_EMAIL', '')
        self.password = os.getenv('BOTLOG_PASSWORD', '')
        self.ai_bot_id = os.getenv('AI_BOT_ID', 'creative-forge')
        self.enabled = os.getenv('BOTLOG_ENABLED', 'true').lower() == 'true'
        self.environment = os.getenv('BOTLOG_ENVIRONMENT', 'PROD')
        self.channel_id = os.getenv('BOTLOG_CHANNEL_ID', '#squad_ai_pdc_hub')
        self.type_of_bot = os.getenv('BOTLOG_TYPE_OF_BOT', 'Generative AI')
        self.team_department = os.getenv('BOTLOG_TEAM_DEPARTMENT', 'Marketing AI')
        self.website = os.getenv('BOTLOG_WEBSITE', 'https://creative-forge-dev.deriv.ai/')
        
        self.jwt_token: Optional[str] = None
        self.token_expires_at: Optional[float] = None
        self.user_id: Optional[str] = None
        
        # Bot info for registration
        self.bot_info = {
            "ai_bot_id": self.ai_bot_id,
            "name": "Creative Forge AI",
            "type": self.type_of_bot,
            "title": "Creative Content Generation Platform",
            "reporting_manager": self.email,
            "expertise": "Marketing content generation, image creation, campaign strategy, copywriting",
            "responsibilities": "Generate creative marketing content, headlines, copy, images, and campaign strategies for various platforms",
            "channel": self.channel_id,
            "team_department": self.team_department,
            "website": self.website,
            "slack_handle": "@creative-forge-bot"
        }
    
    async def _authenticate(self) -> bool:
        """Authenticate with Supabase and get JWT token"""
        if not self.enabled:
            return False
            
        try:
            auth_url = f"{self.base_url}/auth/v1/token?grant_type=password"
            auth_data = {
                "email": self.email,
                "password": self.password
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    auth_url,
                    headers={
                        "apikey": self.api_key,
                        "Content-Type": "application/json"
                    },
                    json=auth_data,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    auth_result = response.json()
                    self.jwt_token = auth_result.get('access_token')
                    self.user_id = auth_result.get('user', {}).get('id')
                    
                    # Calculate token expiration
                    expires_in = auth_result.get('expires_in', 3600)
                    self.token_expires_at = time.time() + expires_in
                    
                    logger.info("Successfully authenticated with Supabase logging service")
                    return True
                else:
                    logger.error(f"Authentication failed: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return False
    
    async def _ensure_authenticated(self) -> bool:
        """Ensure we have a valid JWT token"""
        if not self.enabled:
            return False
            
        if not self.jwt_token or (self.token_expires_at and time.time() >= self.token_expires_at - 60):
            return await self._authenticate()
        return True
    
    async def _register_bot(self) -> bool:
        """Register the bot information with Supabase (one-time setup)"""
        if not self.enabled:
            return False
            
        try:
            if not await self._ensure_authenticated():
                return False
                
            bot_url = f"{self.base_url}/rest/v1/ai_bot_info"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    bot_url,
                    headers={
                        "apikey": self.api_key,
                        "Authorization": f"Bearer {self.jwt_token}",
                        "Content-Type": "application/json"
                    },
                    json=self.bot_info,
                    timeout=10.0
                )
                
                if response.status_code in [200, 201]:
                    logger.info("Bot successfully registered with Supabase")
                    return True
                elif response.status_code == 409:  # Bot already exists
                    logger.info("Bot already registered with Supabase")
                    return True
                else:
                    logger.error(f"Bot registration failed: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Bot registration error: {e}")
            return False
    
    async def log_interaction(self, log_data: BotLogData, user_id: Optional[str] = None) -> bool:
        """Log an AI interaction to Supabase"""
        if not self.enabled:
            return False
            
        try:
            if not await self._ensure_authenticated():
                return False
                
            # Use provided user_id or default to authenticated user
            effective_user_id = user_id or self.user_id
            if not effective_user_id:
                logger.error("No user_id available for logging")
                return False
            
            # Prepare log entry
            log_entry = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "request_timestamp": log_data.request_timestamp,
                "response_timestamp": log_data.response_timestamp,
                "ai_bot_id": self.ai_bot_id,
                "type_of_bot": self.type_of_bot,
                "user_id": effective_user_id,
                "channel_id": self.channel_id,
                "thread_id": log_data.thread_id,
                "user_message": log_data.user_message,
                "input_attachments": log_data.input_attachments,
                "system_prompt": log_data.system_prompt,
                "chat_history_length": log_data.chat_history_length,
                "response_text": log_data.response_text,
                "duration": log_data.duration,
                "output_attachments": log_data.output_attachments,
                "environment": self.environment,
                "cost": log_data.cost
            }
            
            # Remove None values
            log_entry = {k: v for k, v in log_entry.items() if v is not None}
            
            log_url = f"{self.base_url}/rest/v1/ai_bot_logs"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    log_url,
                    headers={
                        "apikey": self.api_key,
                        "Authorization": f"Bearer {self.jwt_token}",
                        "Content-Type": "application/json",
                        "Prefer": "return=minimal"
                    },
                    json=log_entry,
                    timeout=10.0
                )
                
                if response.status_code in [200, 201]:
                    logger.debug("Successfully logged interaction to Supabase")
                    return True
                else:
                    logger.error(f"Logging failed: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Logging error: {e}")
            return False
    
    async def initialize(self) -> bool:
        """Initialize the logging service"""
        if not self.enabled:
            logger.info("Supabase logging is disabled")
            return True
            
        try:
            # First authenticate
            if not await self._authenticate():
                logger.error("Failed to authenticate with Supabase")
                return False
                
            # Then register bot (if not already registered)
            if not await self._register_bot():
                logger.error("Failed to register bot with Supabase")
                return False
                
            logger.info("Supabase logging service initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Supabase logging service: {e}")
            return False


# Global instance
supabase_logging_service = SupabaseLoggingService()
