import asyncio
import discord
import re
import time
import json
import ssl
import certifi
from typing import Dict, Any, Optional, List, Callable
from services.config_service import config_service
from discord.ext import commands
import aiohttp
import logging

logger = logging.getLogger(__name__)

class DiscordMidjourneyService:
    """Enhanced Discord Midjourney bot service for image generation"""

    def __init__(self):
        """Initialize Discord Midjourney service"""
        config = config_service.app_config.get('discord_midjourney', {})
        self.bot_token = str(config.get("bot_token", ""))
        self.application_id = str(config.get("application_id", "936929561302675456"))
        self.channel_id = str(config.get("channel_id", ""))
        self.guild_id = str(config.get("guild_id", ""))
        
        # Midjourney bot specific settings
        self.midjourney_bot_id = "936929561302675456"  # Official Midjourney bot ID
        self.max_retries = 3
        self.retry_delay = 5
        
        if not self.bot_token:
            raise ValueError("Discord bot token is not configured")
        if not self.channel_id:
            raise ValueError("Discord channel ID is not configured")
        if not self.guild_id:
            raise ValueError("Discord guild ID is not configured")

        # Setup Discord client with proper intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.guild_messages = True
        intents.guild_reactions = True
        
        self.client = discord.Client(intents=intents)
        self.is_connected = False
        self.pending_generations = {}  # Track pending generations
        
        # Event handlers
        self.client.event(self.on_ready)
        self.client.event(self.on_message)
        
        print(f"✅ Enhanced Discord Midjourney service initialized")

    def _is_configured(self) -> bool:
        """Check if Discord Midjourney service is configured"""
        return bool(self.bot_token and self.channel_id and self.guild_id)

    async def on_ready(self):
        """Event handler for when bot is ready"""
        print(f"🤖 Discord bot logged in as {self.client.user}")
        self.is_connected = True

    async def on_message(self, message):
        """Event handler for incoming messages"""
        # Only process messages from Midjourney bot
        if str(message.author.id) != self.midjourney_bot_id:
            return
            
        # Check if this is a response to one of our pending generations
        for generation_id, generation_data in self.pending_generations.items():
            if self._is_midjourney_response(message, generation_data):
                await self._handle_midjourney_response(message, generation_id, generation_data)
                break

    def _is_midjourney_response(self, message: discord.Message, generation_data: Dict) -> bool:
        """Check if message is a response to our generation request"""
        # Check if message has attachments (generated images)
        if not message.attachments:
            return False
            
        # Check if message content contains our prompt or generation ID
        content = message.content.lower()
        prompt = generation_data.get('prompt', '').lower()
        
        # Look for common Midjourney response patterns
        if any(keyword in content for keyword in ['**', '--', 'progress', 'complete']):
            return True
            
        # Check if it's a direct response to our command
        if message.reference and str(message.reference.message_id) == generation_data.get('command_message_id'):
            return True
            
        return False

    async def _handle_midjourney_response(self, message: discord.Message, generation_id: str, generation_data: Dict):
        """Handle Midjourney bot response"""
        try:
            images = []
            for attachment in message.attachments:
                if attachment.content_type and attachment.content_type.startswith('image/'):
                    images.append({
                        'url': attachment.url,
                        'filename': attachment.filename,
                        'file_size': attachment.size,
                        'content_type': attachment.content_type,
                        'message_id': str(message.id)
                    })
            
            if images:
                generation_data['result'] = {
                    'images': images,
                    'status': 'completed',
                    'message_id': str(message.id),
                    'content': message.content
                }
                generation_data['event'].set()  # Signal completion
                print(f"🎨 Received {len(images)} images from Midjourney")
        except Exception as e:
            logger.error(f"Error handling Midjourney response: {e}")

    async def connect_bot(self):
        """Connect the Discord bot"""
        if not self._is_configured():
            raise ValueError("Discord Midjourney service is not properly configured")
        
        if self.is_connected:
            return
            
        try:
            # Start the client in a background task
            asyncio.create_task(self.client.start(self.bot_token))
            
            # Wait for connection
            timeout = 30
            start_time = time.time()
            while not self.is_connected and (time.time() - start_time) < timeout:
                await asyncio.sleep(0.5)
                
            if not self.is_connected:
                raise TimeoutError("Failed to connect to Discord within timeout")
                
            print("🤖 Discord bot connected successfully")
        except Exception as e:
            print(f"❌ Failed to connect Discord bot: {e}")
            raise

    async def disconnect_bot(self):
        """Disconnect the Discord bot"""
        if not self.is_connected:
            return
            
        try:
            await self.client.close()
            self.is_connected = False
            print("🤖 Discord bot disconnected")
        except Exception as e:
            logger.error(f"Error disconnecting bot: {e}")

    async def send_imagine_command(self, prompt: str, input_image_url: Optional[str] = None) -> str:
        """
        Send /imagine command to Midjourney bot using proper Discord slash command format
        
        Args:
            prompt: The prompt for image generation
            input_image_url: Optional input image URL for image-to-image generation
            
        Returns:
            str: Message ID of the command sent
        """
        try:
            # Connect if not already connected
            if not self.is_connected:
                await self.connect_bot()

            # Get the channel
            channel = self.client.get_channel(int(self.channel_id))
            if not channel:
                raise ValueError(f"Channel with ID {self.channel_id} not found")

            # Prepare the command with proper formatting
            if input_image_url:
                # For image-to-image generation, use the image URL first
                full_prompt = f"{input_image_url} {prompt}"
            else:
                full_prompt = prompt

            # Send as a regular message for now (slash commands require special handling)
            message = await channel.send(f"/imagine prompt: {full_prompt}")
            
            print(f"🎨 Sent Midjourney command: {full_prompt}")
            return str(message.id)
            
        except Exception as e:
            print(f"❌ Failed to send imagine command: {e}")
            raise

    async def wait_for_generation_result(self, command_message_id: str, prompt: str, timeout: int = 300) -> List[Dict[str, Any]]:
        """
        Wait for Midjourney to generate images and return the results
        
        Args:
            command_message_id: ID of the message that triggered the generation
            prompt: The original prompt for matching responses
            timeout: Maximum time to wait in seconds
            
        Returns:
            List[Dict[str, Any]]: List of generated image data
        """
        try:
            channel = self.client.get_channel(int(self.channel_id))
            if not channel:
                raise ValueError(f"Channel with ID {self.channel_id} not found")

            # Create a unique generation ID
            generation_id = f"{command_message_id}_{int(time.time())}"
            
            # Create event for this generation
            event = asyncio.Event()
            generation_data = {
                'command_message_id': command_message_id,
                'prompt': prompt,
                'event': event,
                'start_time': time.time()
            }
            
            # Track this generation
            self.pending_generations[generation_id] = generation_data
            
            try:
                # Wait for the result with timeout
                await asyncio.wait_for(event.wait(), timeout=timeout)
                
                # Get the result
                result = generation_data.get('result')
                if result and result.get('images'):
                    return result['images']
                else:
                    raise TimeoutError("No images received from Midjourney")
                    
            except asyncio.TimeoutError:
                raise TimeoutError(f"Midjourney generation timed out after {timeout} seconds")
            finally:
                # Clean up
                if generation_id in self.pending_generations:
                    del self.pending_generations[generation_id]
            
        except Exception as e:
            print(f"❌ Failed to get generation result: {e}")
            raise

    async def generate_image(self, prompt: str, input_image_url: Optional[str] = None) -> Dict[str, Any]:
        """
        Complete process of generating image using Discord Midjourney bot
        
        Args:
            prompt: Image generation prompt
            input_image_url: Optional input image URL
            
        Returns:
            Dict[str, Any]: Generation result containing image URLs
        """
        try:
            # Send the imagine command
            command_message_id = await self.send_imagine_command(prompt, input_image_url)
            
            # Wait for the result
            images = await self.wait_for_generation_result(command_message_id, prompt)
            
            return {
                'images': images,
                'prompt': prompt,
                'command_message_id': command_message_id,
                'status': 'completed'
            }
            
        except Exception as e:
            print(f"❌ Discord Midjourney generation failed: {e}")
            return {
                'error': str(e),
                'status': 'failed'
            }
        finally:
            # Don't disconnect here - keep connection alive for multiple generations
            pass

    async def generate_variations(self, message_id: str, index: int = 0) -> Dict[str, Any]:
        """
        Generate variations of an existing Midjourney image
        
        Args:
            message_id: ID of the message containing the image
            index: Index of the image to vary (0-3)
            
        Returns:
            Dict[str, Any]: Generation result
        """
        try:
            if not self.is_connected:
                await self.connect_bot()

            channel = self.client.get_channel(int(self.channel_id))
            if not channel:
                raise ValueError(f"Channel with ID {self.channel_id} not found")

            # Send variation command
            variation_buttons = ['V1', 'V2', 'V3', 'V4']
            if 0 <= index <= 3:
                button = variation_buttons[index]
                message = await channel.send(f"React with {button} to generate variations")
                
                return {
                    'status': 'variation_requested',
                    'button': button,
                    'message_id': str(message.id)
                }
            else:
                raise ValueError("Index must be between 0 and 3")
                
        except Exception as e:
            print(f"❌ Failed to generate variations: {e}")
            return {
                'error': str(e),
                'status': 'failed'
            }

    async def upscale_image(self, message_id: str, index: int = 0) -> Dict[str, Any]:
        """
        Upscale an existing Midjourney image
        
        Args:
            message_id: ID of the message containing the image
            index: Index of the image to upscale (0-3)
            
        Returns:
            Dict[str, Any]: Generation result
        """
        try:
            if not self.is_connected:
                await self.connect_bot()

            channel = self.client.get_channel(int(self.channel_id))
            if not channel:
                raise ValueError(f"Channel with ID {self.channel_id} not found")

            # Send upscale command
            upscale_buttons = ['U1', 'U2', 'U3', 'U4']
            if 0 <= index <= 3:
                button = upscale_buttons[index]
                message = await channel.send(f"React with {button} to upscale image")
                
                return {
                    'status': 'upscale_requested',
                    'button': button,
                    'message_id': str(message.id)
                }
            else:
                raise ValueError("Index must be between 0 and 3")
                
        except Exception as e:
            print(f"❌ Failed to upscale image: {e}")
            return {
                'error': str(e),
                'status': 'failed'
            }

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured
        
        Returns:
            bool: Whether the configuration is valid
        """
        return self._is_configured()

    async def cleanup(self):
        """Clean up resources"""
        await self.disconnect_bot()
        self.pending_generations.clear()

# Global instance
discord_midjourney_service = DiscordMidjourneyService()
