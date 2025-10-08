#!/usr/bin/env python3
"""
Script to list available Google Generative AI models
"""
import asyncio
import aiohttp
import json

class GoogleModelsLister:
    def __init__(self):
        self.api_key = "AIzaSyBSPm8EtUcYy7MaPhf6gpUcNacx02hav6s"
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
        
    async def list_models(self):
        """List all available models"""
        print("🔍 Listing available Google Generative AI models...")
        
        headers = {
            "Content-Type": "application/json",
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}?key={self.api_key}",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30.0)
                ) as response:
                    print(f"📡 Response Status: {response.status}")
                    
                    if response.status == 200:
                        data = await response.json()
                        print(f"✅ Success! Found {len(data.get('models', []))} models:")
                        
                        # Filter for video generation models
                        video_models = []
                        for model in data.get('models', []):
                            name = model.get('name', '')
                            display_name = model.get('displayName', '')
                            supported_methods = model.get('supportedGenerationMethods', [])
                            
                            print(f"📋 Model: {name}")
                            print(f"   Display Name: {display_name}")
                            print(f"   Supported Methods: {supported_methods}")
                            
                            # Check if it's a video model
                            if 'video' in name.lower() or 'veo' in name.lower() or 'banana' in name.lower():
                                video_models.append(model)
                            print()
                        
                        print(f"\n🎥 Video-related models found: {len(video_models)}")
                        for model in video_models:
                            print(f"   - {model.get('name', 'Unknown')}: {model.get('displayName', 'No description')}")
                        
                        return data
                    else:
                        error_text = await response.text()
                        print(f"❌ Error: HTTP {response.status} - {error_text}")
                        return None
                        
        except Exception as e:
            print(f"❌ Exception: {str(e)}")
            return None

async def main():
    lister = GoogleModelsLister()
    models = await lister.list_models()
    
    if models:
        print(f"\n📊 Total models available: {len(models.get('models', []))}")

if __name__ == "__main__":
    asyncio.run(main())
