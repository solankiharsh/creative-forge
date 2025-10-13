"""
Test Freepik Video Service
Tests the FreepikVideoService for all 3 video generation APIs
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from services.freepik_video_service import FreepikVideoService


async def test_service_initialization():
    """Test service initialization and configuration"""
    print("\n" + "="*80)
    print("TEST 1: Service Initialization")
    print("="*80)
    
    service = FreepikVideoService()
    
    if service.is_configured():
        print("✅ Service is configured")
        print(f"   API URL: {service.api_url}")
        print(f"   API Key: {'*' * 10}...{service.api_token[-4:] if service.api_token else 'NOT SET'}")
    else:
        print("❌ Service is NOT configured")
        print("   Please set FREEPIK_API_KEY in your .env file")
        return False
    
    return True


async def test_kling_video_generation():
    """Test Kling v2.5 Pro video generation"""
    print("\n" + "="*80)
    print("TEST 2: Kling v2.5 Pro Video Generation")
    print("="*80)
    
    service = FreepikVideoService()
    
    # Note: This requires an actual image URL or base64
    # Replace with a real image URL for testing
    test_image = "https://example.com/test-image.jpg"
    test_prompt = "Slowly zoom in on the subject with smooth motion"
    
    print(f"📷 Input Image: {test_image}")
    print(f"💬 Prompt: {test_prompt}")
    print(f"⏱️  Duration: 5 seconds")
    print(f"🎚️  CFG Scale: 0.5")
    
    try:
        print("\n🔄 Creating Kling task...")
        task_id = await service.create_kling_task(
            image=test_image,
            prompt=test_prompt,
            duration=5,
            cfg_scale=0.5,
        )
        print(f"✅ Task created: {task_id}")
        
        print("\n🔄 Polling for completion (max 600s)...")
        result = await service.poll_for_completion(
            task_id=task_id,
            model_type="kling",
            timeout=600,
        )
        
        data = result.get('data', {})
        status = data.get('status')
        generated = data.get('generated', [])
        
        print(f"✅ Video generation complete!")
        print(f"   Status: {status}")
        print(f"   Generated videos: {len(generated)}")
        if generated:
            print(f"   Video URL: {generated[0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


async def test_minimax_768p_text_to_video():
    """Test Minimax Hailuo 02 768p text-to-video generation"""
    print("\n" + "="*80)
    print("TEST 3: Minimax Hailuo 02 768p - Text-to-Video")
    print("="*80)
    
    service = FreepikVideoService()
    
    test_prompt = "A serene landscape with clouds moving slowly across the sky at sunset"
    
    print(f"💬 Prompt: {test_prompt}")
    print(f"⏱️  Duration: 6 seconds")
    print(f"🎨 Resolution: 768p")
    print(f"🔧 Prompt Optimizer: True")
    
    try:
        print("\n🔄 Creating Minimax 768p task...")
        task_id = await service.create_minimax_task(
            prompt=test_prompt,
            resolution="768p",
            duration=6,
            prompt_optimizer=True,
        )
        print(f"✅ Task created: {task_id}")
        
        print("\n🔄 Polling for completion (max 600s)...")
        result = await service.poll_for_completion(
            task_id=task_id,
            model_type="minimax-768p",
            timeout=600,
        )
        
        data = result.get('data', {})
        status = data.get('status')
        generated = data.get('generated', [])
        
        print(f"✅ Video generation complete!")
        print(f"   Status: {status}")
        print(f"   Generated videos: {len(generated)}")
        if generated:
            print(f"   Video URL: {generated[0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


async def test_minimax_1080p_image_to_video():
    """Test Minimax Hailuo 02 1080p image-to-video with keyframes"""
    print("\n" + "="*80)
    print("TEST 4: Minimax Hailuo 02 1080p - Image-to-Video with Keyframes")
    print("="*80)
    
    service = FreepikVideoService()
    
    # Note: Replace with real image URLs for testing
    test_prompt = "Transition from first frame to last frame with smooth interpolation"
    first_frame = "https://example.com/start-frame.jpg"
    last_frame = "https://example.com/end-frame.jpg"
    
    print(f"💬 Prompt: {test_prompt}")
    print(f"📷 First Frame: {first_frame}")
    print(f"📷 Last Frame: {last_frame}")
    print(f"⏱️  Duration: 6 seconds")
    print(f"🎨 Resolution: 1080p")
    print(f"🔧 Prompt Optimizer: True")
    
    try:
        print("\n🔄 Creating Minimax 1080p task...")
        task_id = await service.create_minimax_task(
            prompt=test_prompt,
            resolution="1080p",
            first_frame_image=first_frame,
            last_frame_image=last_frame,
            duration=6,
            prompt_optimizer=True,
        )
        print(f"✅ Task created: {task_id}")
        
        print("\n🔄 Polling for completion (max 600s)...")
        result = await service.poll_for_completion(
            task_id=task_id,
            model_type="minimax-1080p",
            timeout=600,
        )
        
        data = result.get('data', {})
        status = data.get('status')
        generated = data.get('generated', [])
        
        print(f"✅ Video generation complete!")
        print(f"   Status: {status}")
        print(f"   Generated videos: {len(generated)}")
        if generated:
            print(f"   Video URL: {generated[0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


async def test_high_level_methods():
    """Test high-level generation methods"""
    print("\n" + "="*80)
    print("TEST 5: High-Level Generation Methods")
    print("="*80)
    
    service = FreepikVideoService()
    
    print("Testing generate_video_minimax() wrapper...")
    
    try:
        result = await service.generate_video_minimax(
            prompt="A beautiful mountain landscape with moving clouds",
            resolution="768p",
            duration=6,
            prompt_optimizer=True,
            timeout=600,
        )
        
        print(f"✅ High-level method works!")
        print(f"   Result keys: {list(result.keys())}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


async def run_all_tests():
    """Run all tests"""
    print("\n" + "="*80)
    print("FREEPIK VIDEO SERVICE TEST SUITE")
    print("="*80)
    
    # Test 1: Initialization
    test1 = await test_service_initialization()
    
    if not test1:
        print("\n❌ Skipping remaining tests - service not configured")
        return
    
    # Note: The following tests require valid image URLs and API calls
    # Uncomment and modify with real URLs to test
    
    # Test 2: Kling
    # test2 = await test_kling_video_generation()
    
    # Test 3: Minimax 768p Text-to-Video
    # test3 = await test_minimax_768p_text_to_video()
    
    # Test 4: Minimax 1080p Image-to-Video
    # test4 = await test_minimax_1080p_image_to_video()
    
    # Test 5: High-level methods
    # test5 = await test_high_level_methods()
    
    print("\n" + "="*80)
    print("TEST SUITE COMPLETE")
    print("="*80)
    print("\n⚠️  NOTE: Full API tests are commented out")
    print("   Uncomment tests 2-5 and provide real image URLs to test API calls")
    print("   Make sure you have FREEPIK_API_KEY set in .env")


if __name__ == "__main__":
    asyncio.run(run_all_tests())

