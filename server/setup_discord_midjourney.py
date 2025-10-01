#!/usr/bin/env python3
"""
Complete Discord Midjourney Setup Guide
This script will help you set up Discord Midjourney integration step by step.
"""

import asyncio
import sys
import os
import ssl
import aiohttp
import json

# Add the server directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import discord
from services.config_service import config_service

class DiscordMidjourneySetup:
    def __init__(self):
        self.bot_token = ""
        self.application_id = ""
        self.channel_id = ""
        self.guild_id = ""
        self.client = None
        
    def print_header(self, title):
        print(f"\n{'='*60}")
        print(f"🔧 {title}")
        print(f"{'='*60}")
    
    def print_step(self, step_num, title):
        print(f"\n📋 Step {step_num}: {title}")
        print("-" * 40)
    
    def get_user_input(self, prompt, required=True):
        """Get user input with validation"""
        while True:
            value = input(f"{prompt}: ").strip()
            if value or not required:
                return value
            print("❌ This field is required. Please try again.")
    
    def setup_discord_application(self):
        """Guide user through Discord application setup"""
        self.print_header("Discord Application Setup")
        
        print("""
🎯 To set up Discord Midjourney integration, you need to:

1. Create a Discord Bot Application
2. Get your bot token
3. Invite the bot to your server
4. Add Midjourney bot to your server
5. Configure the integration

Let's start with the Discord application setup...
        """)
        
        self.print_step(1, "Create Discord Application")
        print("""
1. Go to: https://discord.com/developers/applications
2. Click "New Application"
3. Give it a name (e.g., "Creative Forge Midjourney Bot")
4. Click "Create"
        """)
        
        input("Press Enter when you've created the application...")
        
        self.print_step(2, "Get Application ID")
        print("""
1. In your application, go to "General Information"
2. Copy the "Application ID"
        """)
        
        self.application_id = self.get_user_input("Enter your Application ID")
        
        self.print_step(3, "Create Bot")
        print("""
1. Go to "Bot" section in the left sidebar
2. Click "Add Bot"
3. Click "Yes, do it!"
        """)
        
        input("Press Enter when you've created the bot...")
        
        self.print_step(4, "Get Bot Token")
        print("""
1. In the Bot section, find "Token"
2. Click "Copy" to copy your bot token
3. ⚠️  KEEP THIS SECRET! Don't share it publicly.
        """)
        
        self.bot_token = self.get_user_input("Enter your Bot Token")
        
        self.print_step(5, "Configure Bot Permissions")
        print("""
1. In the Bot section, scroll down to "Privileged Gateway Intents"
2. Enable "Message Content Intent" (this is important!)
3. You can leave other intents as default
        """)
        
        input("Press Enter when you've configured the intents...")
        
        return True
    
    def setup_discord_server(self):
        """Guide user through Discord server setup"""
        self.print_header("Discord Server Setup")
        
        self.print_step(1, "Create or Use Existing Server")
        print("""
You need a Discord server where:
- Your bot will be invited
- Midjourney bot will be added
- Images will be generated

You can use an existing server or create a new one.
        """)
        
        input("Press Enter when you have a Discord server ready...")
        
        self.print_step(2, "Invite Your Bot")
        print("""
1. Go to OAuth2 > URL Generator in your Discord application
2. Select scopes: ✅ bot, ✅ applications.commands
3. Select bot permissions:
   ✅ Send Messages
   ✅ Read Message History
   ✅ Add Reactions
   ✅ Use Slash Commands
   ✅ Embed Links
   ✅ Attach Files
4. Copy the generated URL
5. Open the URL in your browser
6. Select your server and authorize
        """)
        
        input("Press Enter when you've invited your bot...")
        
        self.print_step(3, "Add Midjourney Bot")
        print("""
1. Go to: https://discord.gg/midjourney
2. Find the Midjourney bot in the member list
3. Right-click on the Midjourney bot
4. Select "Add to Server"
5. Select your server and authorize
        """)
        
        input("Press Enter when you've added Midjourney bot...")
        
        return True
    
    def get_discord_ids(self):
        """Get Discord server and channel IDs"""
        self.print_header("Get Discord IDs")
        
        self.print_step(1, "Enable Developer Mode")
        print("""
1. In Discord, go to User Settings (gear icon)
2. Go to "Advanced"
3. Enable "Developer Mode"
        """)
        
        input("Press Enter when you've enabled Developer Mode...")
        
        self.print_step(2, "Get Server ID")
        print("""
1. Right-click on your server name
2. Select "Copy Server ID"
        """)
        
        self.guild_id = self.get_user_input("Enter your Server ID")
        
        self.print_step(3, "Get Channel ID")
        print("""
1. Right-click on the channel where you want to generate images
2. Select "Copy Channel ID"
        """)
        
        self.channel_id = self.get_user_input("Enter your Channel ID")
        
        return True
    
    async def test_connection(self):
        """Test Discord connection"""
        self.print_header("Test Connection")
        
        try:
            # Create SSL context that doesn't verify certificates
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            # Create custom connector
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            
            # Create client with minimal intents
            intents = discord.Intents.default()
            intents.guilds = True
            intents.guild_messages = True
            
            self.client = discord.Client(intents=intents, connector=connector)
            
            @self.client.event
            async def on_ready():
                print(f"✅ Bot connected as {self.client.user}")
                print(f"✅ Bot is in {len(self.client.guilds)} guilds")
                
                # List channels
                for guild in self.client.guilds:
                    if str(guild.id) == self.guild_id:
                        print(f"✅ Found your server: {guild.name}")
                        print("Available channels:")
                        for channel in guild.channels:
                            if isinstance(channel, discord.TextChannel):
                                marker = "✅" if str(channel.id) == self.channel_id else "  "
                                print(f"{marker} {channel.name} (ID: {channel.id})")
                        break
                
                await self.client.close()
            
            # Connect with timeout
            await asyncio.wait_for(self.client.start(self.bot_token), timeout=30)
            return True
            
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False
    
    async def test_midjourney_command(self):
        """Test sending Midjourney command"""
        self.print_header("Test Midjourney Command")
        
        try:
            # Create SSL context
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            intents = discord.Intents.default()
            intents.guilds = True
            intents.guild_messages = True
            
            self.client = discord.Client(intents=intents, connector=connector)
            
            @self.client.event
            async def on_ready():
                print(f"✅ Bot connected as {self.client.user}")
                
                # Find the channel
                channel = self.client.get_channel(int(self.channel_id))
                if channel:
                    print(f"✅ Found channel: {channel.name}")
                    
                    # Send test message
                    await channel.send("🤖 Test message from Creative Forge bot!")
                    print("✅ Test message sent")
                    
                    # Send Midjourney command
                    prompt = "A simple test image --v 6 --ar 1:1"
                    message = await channel.send(f"/imagine prompt: {prompt}")
                    print(f"✅ Midjourney command sent! Message ID: {message.id}")
                    print("🎨 Check your Discord channel for the generated image!")
                    
                else:
                    print(f"❌ Channel {self.channel_id} not found")
                
                await self.client.close()
            
            await asyncio.wait_for(self.client.start(self.bot_token), timeout=30)
            return True
            
        except Exception as e:
            print(f"❌ Midjourney test failed: {e}")
            return False
    
    def save_configuration(self):
        """Save configuration to file"""
        self.print_header("Save Configuration")
        
        config = {
            "discord_midjourney": {
                "bot_token": self.bot_token,
                "application_id": self.application_id,
                "channel_id": self.channel_id,
                "guild_id": self.guild_id,
                "models": {
                    "midjourney-discord": {
                        "type": "image",
                        "description": "Discord Midjourney bot integration"
                    }
                },
                "is_custom": True
            }
        }
        
        # Save to a config file
        config_file = "discord_midjourney_config.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"✅ Configuration saved to {config_file}")
        print("\n📋 Your Configuration:")
        print(f"  Bot Token: {'✅ Set' if self.bot_token else '❌ Not set'}")
        print(f"  Application ID: {self.application_id}")
        print(f"  Channel ID: {self.channel_id}")
        print(f"  Guild ID: {self.guild_id}")
        
        return True
    
    async def run_setup(self):
        """Run the complete setup process"""
        print("🚀 Discord Midjourney Integration Setup")
        print("This will guide you through setting up Discord Midjourney integration step by step.")
        
        try:
            # Step 1: Discord Application Setup
            if not self.setup_discord_application():
                return False
            
            # Step 2: Discord Server Setup
            if not self.setup_discord_server():
                return False
            
            # Step 3: Get Discord IDs
            if not self.get_discord_ids():
                return False
            
            # Step 4: Test Connection
            print("\n🔧 Testing Discord connection...")
            if not await self.test_connection():
                print("❌ Connection test failed. Please check your configuration.")
                return False
            
            # Step 5: Test Midjourney Command
            print("\n🎨 Testing Midjourney command...")
            if not await self.test_midjourney_command():
                print("❌ Midjourney test failed. Please check your setup.")
                return False
            
            # Step 6: Save Configuration
            if not self.save_configuration():
                return False
            
            self.print_header("Setup Complete!")
            print("""
🎉 Congratulations! Your Discord Midjourney integration is now set up!

Next steps:
1. Copy the configuration from discord_midjourney_config.json
2. Add it to your Creative Forge configuration
3. Use the Midjourney Enhanced tools in Creative Forge

Your bot should now be able to generate images through Discord!
            """)
            
            return True
            
        except KeyboardInterrupt:
            print("\n\n❌ Setup cancelled by user.")
            return False
        except Exception as e:
            print(f"\n❌ Setup failed: {e}")
            return False

async def main():
    """Main setup function"""
    setup = DiscordMidjourneySetup()
    success = await setup.run_setup()
    
    if success:
        print("\n🎉 Setup completed successfully!")
    else:
        print("\n❌ Setup failed. Please try again.")

if __name__ == "__main__":
    asyncio.run(main())
