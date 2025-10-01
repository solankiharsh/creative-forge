#!/usr/bin/env python3
"""
Monitor Midjourney progress programmatically
"""

import asyncio
import sys
import os
import ssl
import aiohttp
import time
from datetime import datetime

# Add the server directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import discord
from services.config_service import config_service

class MidjourneyMonitor:
    def __init__(self):
        self.config = config_service.app_config.get('discord_midjourney', {})
        self.bot_token = self.config.get("bot_token", "")
        self.channel_id = int(self.config.get("channel_id", ""))
        self.guild_id = int(self.config.get("guild_id", ""))
        self.official_midjourney_id = 936929561302675456
        self.test_message_id = None
        self.responses = []
        
    async def monitor_channel(self, duration=300):  # Monitor for 5 minutes
        """Monitor the channel for responses"""
        print(f"🔍 Monitoring channel for {duration} seconds...")
        print("=" * 50)
        
        start_time = time.time()
        last_message_id = None
        
        while time.time() - start_time < duration:
            try:
                # Get recent messages
                channel = self.client.get_channel(self.channel_id)
                if not channel:
                    print("❌ Channel not found")
                    break
                
                # Get messages after our test message
                messages = []
                async for message in channel.history(limit=10, after=discord.Object(id=self.test_message_id) if self.test_message_id else None):
                    messages.append(message)
                
                # Check for new responses
                for message in messages:
                    if message.id not in [r['id'] for r in self.responses]:
                        self.responses.append({
                            'id': message.id,
                            'author': message.author,
                            'content': message.content,
                            'timestamp': message.created_at,
                            'attachments': len(message.attachments),
                            'embeds': len(message.embeds)
                        })
                        
                        # Analyze the response
                        await self.analyze_response(message)
                
                # Wait before next check
                await asyncio.sleep(5)
                
            except Exception as e:
                print(f"❌ Error monitoring: {e}")
                await asyncio.sleep(5)
        
        print(f"\n⏰ Monitoring completed after {duration} seconds")
        await self.print_summary()
    
    async def analyze_response(self, message):
        """Analyze a response message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        print(f"\n📨 [{timestamp}] New message detected:")
        print(f"   Author: {message.author.display_name} (ID: {message.author.id})")
        print(f"   Content: {message.content[:100]}{'...' if len(message.content) > 100 else ''}")
        
        # Check if it's the official Midjourney bot
        if message.author.id == self.official_midjourney_id:
            print("   🎯 OFFICIAL MIDJOURNEY BOT RESPONDED!")
            if message.attachments:
                print(f"   🖼️  Image attachments: {len(message.attachments)}")
                for i, attachment in enumerate(message.attachments):
                    print(f"      {i+1}. {attachment.filename} ({attachment.size} bytes)")
            if message.embeds:
                print(f"   📋 Embeds: {len(message.embeds)}")
        elif message.author.id == self.client.user.id:
            print("   🤖 Your bot (MidJourneyProxyBot)")
        else:
            print("   �� Other user")
    
    async def print_summary(self):
        """Print monitoring summary"""
        print("\n📊 MONITORING SUMMARY")
        print("=" * 30)
        print(f"Total responses detected: {len(self.responses)}")
        
        official_responses = [r for r in self.responses if r['author'].id == self.official_midjourney_id]
        bot_responses = [r for r in self.responses if r['author'].id == self.client.user.id]
        other_responses = [r for r in self.responses if r['author'].id not in [self.official_midjourney_id, self.client.user.id]]
        
        print(f"Official Midjourney bot responses: {len(official_responses)}")
        print(f"Your bot responses: {len(bot_responses)}")
        print(f"Other user responses: {len(other_responses)}")
        
        if official_responses:
            print("\n🎯 OFFICIAL MIDJOURNEY BOT RESPONSES:")
            for i, response in enumerate(official_responses, 1):
                print(f"   {i}. [{response['timestamp'].strftime('%H:%M:%S')}] {response['content'][:50]}...")
                if response['attachments']:
                    print(f"      🖼️  {response['attachments']} image(s)")
        else:
            print("\n❌ NO RESPONSES FROM OFFICIAL MIDJOURNEY BOT")
            print("   This suggests:")
            print("   1. The official bot is not in the server")
            print("   2. The official bot doesn't have proper permissions")
            print("   3. The official bot requires a different command format")
            print("   4. The official bot is not responding to your bot's commands")
    
    async def run_test(self):
        """Run the complete test"""
        print("🚀 Starting Midjourney Progress Monitor")
        print("=" * 40)
        
        try:
            # Create SSL context
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            
            # Create client
            intents = discord.Intents.default()
            intents.guilds = True
            intents.message_content = True
            
            self.client = discord.Client(intents=intents, connector=connector)
            
            @self.client.event
            async def on_ready():
                print(f"✅ Connected as {self.client.user}")
                
                # Get the channel
                channel = self.client.get_channel(self.channel_id)
                if not channel:
                    print(f"❌ Channel {self.channel_id} not found")
                    await self.client.close()
                    return
                
                print(f"✅ Found channel: {channel.name}")
                
                # Send test command
                print("\n🎨 Sending test command...")
                test_prompt = "A beautiful sunset over mountains --v 6 --ar 16:9"
                message = await channel.send(f"/imagine prompt: {test_prompt}")
                self.test_message_id = message.id
                print(f"✅ Test command sent! Message ID: {message.id}")
                print(f"   Command: /imagine prompt: {test_prompt}")
                
                # Start monitoring
                await self.monitor_channel(duration=300)  # Monitor for 5 minutes
                
                await self.client.close()
            
            # Connect
            await self.client.start(self.bot_token)
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()

async def main():
    """Main function"""
    monitor = MidjourneyMonitor()
    await monitor.run_test()

if __name__ == "__main__":
    asyncio.run(main())
