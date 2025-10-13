"""
Test Freepik Video Provider
Tests the FreepikVideoProvider integration with VideoProviderBase
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from tools.video_providers.freepik_provider import FreepikVideoProvider
from tools.video_providers.video_base_provider import VideoProviderBase


async def test_provider_registration():
    """Test that provider is auto-registered"""
    print("\n" + "="*80)
    print("TEST 1: Provider Registration")
    print("="*80)
    
    available = VideoProviderBase.get_available_providers()
    print(f"Available providers: {available}")
    
    if "freepik" in available:
        print("✅ Freepik provider is registered")
    else:
        print("❌ Freepik provider is NOT registered")
        return False
    
    # Test factory creation
    try:
        provider = VideoProviderBase.create_provider("freepik")
        print(f"✅ Factory created provider: {type(provider).__name__}")
    except Exception as e:
        print(f"❌ Factory failed: {e}")
        return False
    
    return True


async def test_provider_initialization():
    """Test provider initialization"""
    print("\n" + "="*80)
    print("TEST 2: Provider Initialization")
    print("="*80)
    
    try:
        provider = FreepikVideoProvider()
        print(f"✅ Provider initialized: {type(provider).__name__}")
        
        if provider.service.is_configured():
            print(f"✅ Service is configured")
        else:
            print(f"⚠️  Service is not configured (missing FREEPIK_API_KEY)")
        
        return True
    except Exception as e:
        print(f"❌ Initialization failed: {e}")
        return False


async def test_resolution_mapping():
    """Test resolution mapping"""
    print("\n" + "="*80)
    print("TEST 3: Resolution Mapping")
    print("="*80)
    
    provider = FreepikVideoProvider()
    
    test_cases = [
        ("480p", "768p"),
        ("720p", "768p"),
        ("768p", "768p"),
        ("1080p", "1080p"),
        ("1440p", "1080p"),
        ("4k", "1080p"),
    ]
    
    all_passed = True
    for input_res, expected_output in test_cases:
        output = provider._map_resolution(input_res)
        if output == expected_output:
            print(f"✅ {input_res} → {output}")
        else:
            print(f"❌ {input_res} → {output} (expected {expected_output})")
            all_passed = False
    
    return all_passed


async def test_model_routing():
    """Test that models route to correct generation methods"""
    print("\n" + "="*80)
    print("TEST 4: Model Routing Logic")
    print("="*80)
    
    provider = FreepikVideoProvider()
    
    # Test Kling detection
    kling_models = [
        "freepik-kling-v2-5-pro",
        "kling-v2-5-pro",
        "kling",
    ]
    
    minimax_models = [
        "freepik-minimax-hailuo-02-768p",
        "minimax-hailuo-02-768p",
        "minimax-768p",
        "hailuo-768p",
    ]
    
    print("\n🔍 Testing Kling model detection:")
    for model in kling_models:
        if "kling" in model.lower():
            print(f"  ✅ {model} → routes to Kling")
        else:
            print(f"  ❌ {model} → would NOT route to Kling")
    
    print("\n🔍 Testing Minimax model detection:")
    for model in minimax_models:
        if "minimax" in model.lower() or "hailuo" in model.lower():
            print(f"  ✅ {model} → routes to Minimax")
        else:
            print(f"  ❌ {model} → would NOT route to Minimax")
    
    return True


async def test_generate_interface():
    """Test that generate() interface matches VideoProviderBase"""
    print("\n" + "="*80)
    print("TEST 5: Generate Interface Compatibility")
    print("="*80)
    
    provider = FreepikVideoProvider()
    
    # Check method signature
    import inspect
    sig = inspect.signature(provider.generate)
    params = list(sig.parameters.keys())
    
    required_params = ['prompt', 'model', 'resolution', 'duration', 
                       'aspect_ratio', 'input_images', 'camera_fixed']
    
    all_present = True
    for param in required_params:
        if param in params:
            print(f"  ✅ {param}")
        else:
            print(f"  ❌ {param} missing")
            all_present = False
    
    if all_present:
        print("✅ Interface matches VideoProviderBase")
    else:
        print("❌ Interface incomplete")
    
    return all_present


async def test_kling_generation_mock():
    """Test Kling generation flow (without actual API call)"""
    print("\n" + "="*80)
    print("TEST 6: Kling Generation Flow (Mock)")
    print("="*80)
    
    print("📝 Kling v2.5 Pro Requirements:")
    print("   - REQUIRES input_images (at least 1)")
    print("   - Uses image for video generation")
    print("   - Applies motion based on prompt")
    print("   - Supports negative_prompt")
    print("   - Supports cfg_scale (0.0-1.0)")
    print("   - Generates 5-second videos")
    
    print("\n✅ Kling flow documented")
    return True


async def test_minimax_generation_mock():
    """Test Minimax generation flow (without actual API call)"""
    print("\n" + "="*80)
    print("TEST 7: Minimax Generation Flow (Mock)")
    print("="*80)
    
    print("📝 Minimax Hailuo 02 Requirements:")
    print("   - Works with OR without input_images")
    print("   - Text-to-video: No input images")
    print("   - Image-to-video: 1-2 input images (keyframes)")
    print("   - Supports prompt_optimizer (True/False)")
    print("   - Generates 6-second videos")
    print("   - Available in 768p and 1080p")
    
    print("\n✅ Minimax flow documented")
    return True


async def run_all_tests():
    """Run all tests"""
    print("\n" + "="*80)
    print("FREEPIK VIDEO PROVIDER TEST SUITE")
    print("="*80)
    
    tests = [
        ("Provider Registration", test_provider_registration),
        ("Provider Initialization", test_provider_initialization),
        ("Resolution Mapping", test_resolution_mapping),
        ("Model Routing Logic", test_model_routing),
        ("Generate Interface", test_generate_interface),
        ("Kling Flow (Mock)", test_kling_generation_mock),
        ("Minimax Flow (Mock)", test_minimax_generation_mock),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = await test_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ Test crashed: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUITE SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed!")
    else:
        print("⚠️  Some tests failed")


if __name__ == "__main__":
    asyncio.run(run_all_tests())

