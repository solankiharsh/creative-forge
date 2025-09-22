import asyncio
import discord
import json
import logging
import os
import re
import time
from typing import Dict, List, Optional, Any
from services.config_service import config_service

logger = logging.getLogger(__name__)

class DiscordMidjourneyService:
    """
    Discord Midjourney service for generating images through Discord bot integration.
    """
    
    def __init__(self):
        """Initialize the Discord Midjourney service."""
        # Get configuration from config service
        config = config_service.get_config().get("discord_midjourney", {})
        
        self.bot_token = str(config.get("bot_token", ""))
        self.application_id = str(config.get("application_id", ""))
        self.channel_id = str(config.get("channel_id", ""))
        self.guild_id = str(config.get("guild_id", ""))
        
        # Midjourney bot specific settings
        self.midjourney_bot_id = "936929561302675456"  # Official Midjourney bot ID
        self.max_retries = 3
        self.retry_delay = 5
        
        # Check if Discord Midjourney is properly configured
        self.is_configured = bool(
            self.bot_token and 
            self.channel_id and 
            self.guild_id and 
            self.application_id
        )
        
        if not self.is_configured:
            logger.warning("Discord Midjourney service is not properly configured. Missing required credentials.")
            return
        
        try:
            # Setup Discord client with proper intents
            intents = discord.Intents.default()
            intents.message_content = True
            intents.guilds = True
            intents.guild_messages = True
            intents.guild_reactions = True
            
            self.client = discord.Client(intents=intents)
            self.is_ready = False
            
            # Event handlers
            self.client.event(self.on_ready)
            self.client.event(self.on_message)
            
            # Task tracking
            self.pending_tasks: Dict[str, Dict] = {}
            self.completed_tasks: Dict[str, Dict] = {}
            
            logger.info("Discord Midjourney service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Discord Midjourney service: {e}")
            self.is_configured = False

    async def on_ready(self):
        """Event handler for when the bot is ready."""
        logger.info(f"Discord Midjourney bot logged in as {self.client.user}")
        self.is_ready = True

    async def on_message(self, message):
        """Event handler for incoming messages."""
        if not self.is_configured or not self.is_ready:
            return
            
        # Only process messages from Midjourney bot
        if message.author.id != int(self.midjourney_bot_id):
            return
            
        # Only process messages in our configured channel
        if str(message.channel.id) != self.channel_id:
            return
            
        # Process the message for task completion
        await self._process_midjourney_message(message)

    async def _process_midjourney_message(self, message):
        """Process Midjourney bot messages for task completion."""
        try:
            content = message.content.lower()
            
            # Check for task completion patterns
            for task_id, task_info in self.pending_tasks.items():
                if task_info.get("prompt", "").lower() in content:
                    # Task completed
                    task_info["status"] = "completed"
                    task_info["result"] = {
                        "message_id": str(message.id),
                        "content": message.content,
                        "attachments": [att.url for att in message.attachments] if message.attachments else []
                    }
                    task_info["completed_at"] = time.time()
                    
                    # Move to completed tasks
                    self.completed_tasks[task_id] = task_info
                    del self.pending_tasks[task_id]
                    
                    logger.info(f"Task {task_id} completed successfully")
                    break
                    
        except Exception as e:
            logger.error(f"Error processing Midjourney message: {e}")

    async def start_bot(self):
        """Start the Discord bot."""
        if not self.is_configured:
            logger.warning("Cannot start Discord bot - service not properly configured")
            return False
            
        try:
            await self.client.start(self.bot_token)
            return True
        except Exception as e:
            logger.error(f"Failed to start Discord bot: {e}")
            return False

    async def stop_bot(self):
        """Stop the Discord bot."""
        if not self.is_configured or not self.client:
            return
            
        try:
            await self.client.close()
            logger.info("Discord bot stopped")
        except Exception as e:
            logger.error(f"Error stopping Discord bot: {e}")

    async def generate_image(self, prompt: str, task_id: str = None) -> Dict[str, Any]:
        """
        Generate an image using Midjourney through Discord.
        
        Args:
            prompt: The image generation prompt
            task_id: Optional task ID for tracking
            
        Returns:
            Dictionary with generation result
        """
        if not self.is_configured:
            return {
                "success": False,
                "error": "Discord Midjourney service is not properly configured",
                "task_id": task_id
            }
            
        if not self.is_ready:
            return {
                "success": False,
                "error": "Discord bot is not ready",
                "task_id": task_id
            }
            
        try:
            # Generate task ID if not provided
            if not task_id:
                task_id = f"mj_{int(time.time())}"
            
            # Create task info
            task_info = {
                "prompt": prompt,
                "status": "pending",
                "created_at": time.time(),
                "task_id": task_id
            }
            
            # Add to pending tasks
            self.pending_tasks[task_id] = task_info
            
            # Send command to Discord channel
            channel = self.client.get_channel(int(self.channel_id))
            if not channel:
                return {
                    "success": False,
                    "error": "Could not find Discord channel",
                    "task_id": task_id
                }
            
            # Send the Midjourney command
            command = f"/imagine prompt:{prompt}"
            await channel.send(command)
            
            logger.info(f"Sent Midjourney command for task {task_id}: {command}")
            
            return {
                "success": True,
                "task_id": task_id,
                "status": "pending",
                "message": "Image generation started"
            }
            
        except Exception as e:
            logger.error(f"Error generating image: {e}")
            return {
                "success": False,
                "error": str(e),
                "task_id": task_id
            }

    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        Get the status of a generation task.
        
        Args:
            task_id: The task ID to check
            
        Returns:
            Dictionary with task status
        """
        if not self.is_configured:
            return {
                "success": False,
                "error": "Discord Midjourney service is not properly configured"
            }
            
        # Check pending tasks
        if task_id in self.pending_tasks:
            task_info = self.pending_tasks[task_id]
            return {
                "success": True,
                "task_id": task_id,
                "status": task_info["status"],
                "created_at": task_info["created_at"]
            }
        
        # Check completed tasks
        if task_id in self.completed_tasks:
            task_info = self.completed_tasks[task_id]
            return {
                "success": True,
                "task_id": task_id,
                "status": task_info["status"],
                "result": task_info.get("result"),
                "completed_at": task_info.get("completed_at")
            }
        
        return {
            "success": False,
            "error": "Task not found",
            "task_id": task_id
        }

    async def wait_for_completion(self, task_id: str, timeout: int = 300) -> Dict[str, Any]:
        """
        Wait for a task to complete.
        
        Args:
            task_id: The task ID to wait for
            timeout: Maximum time to wait in seconds
            
        Returns:
            Dictionary with completion result
        """
        if not self.is_configured:
            return {
                "success": False,
                "error": "Discord Midjourney service is not properly configured"
            }
            
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status_result = await self.get_task_status(task_id)
            
            if not status_result["success"]:
                return status_result
                
            if status_result["status"] == "completed":
                return status_result
                
            # Wait before checking again
            await asyncio.sleep(5)
        
        return {
            "success": False,
            "error": "Task timed out",
            "task_id": task_id
        }

    def is_service_available(self) -> bool:
        """Check if the Discord Midjourney service is available."""
        return self.is_configured and self.is_ready

    async def health_check(self) -> Dict[str, Any]:
        """Perform a health check on the Discord Midjourney service."""
        if not self.is_configured:
            return {
                "status": "unavailable",
                "reason": "Service not properly configured",
                "details": {
                    "bot_token_configured": bool(self.bot_token),
                    "channel_id_configured": bool(self.channel_id),
                    "guild_id_configured": bool(self.guild_id),
                    "application_id_configured": bool(self.application_id)
                }
            }
            
        if not self.is_ready:
            return {
                "status": "unavailable", 
                "reason": "Discord bot not ready"
            }
            
        return {
            "status": "healthy",
            "details": {
                "bot_ready": self.is_ready,
                "pending_tasks": len(self.pending_tasks),
                "completed_tasks": len(self.completed_tasks)
            }
        }


# Global service instance - only initialize if properly configured
discord_midjourney_service = None

def get_discord_midjourney_service():
    """Get the Discord Midjourney service instance."""
    global discord_midjourney_service
    if discord_midjourney_service is None:
        discord_midjourney_service = DiscordMidjourneyService()
    return discord_midjourney_service

# Initialize service only if configured
try:
    service = DiscordMidjourneyService()
    if service.is_configured:
        discord_midjourney_service = service
        logger.info("Discord Midjourney service initialized successfully")
    else:
        logger.warning("Discord Midjourney service not configured - skipping initialization")
except Exception as e:
    logger.error(f"Failed to initialize Discord Midjourney service: {e}")
    discord_midjourney_service = None
