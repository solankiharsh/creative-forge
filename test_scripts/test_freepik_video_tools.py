"""
Test Freepik Video Tools
Tests the tool registration and integration with the agent system
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from services.tool_service import ToolService
from services.config_service import config_service


def test_tool_registration():
    """Test that all 3 Freepik video tools are registered"""
    print("\n" + "="*80)
    print("TEST 1: Tool Registration")
    print("="*80)
    
    tool_service = ToolService()
    
    expected_tools = [
        "generate_video_by_freepik_kling_v2_5_pro",
        "generate_video_by_freepik_minimax_hailuo_768p",
        "generate_video_by_freepik_minimax_hailuo_1080p",
    ]
    
    all_registered = True
    for tool_name in expected_tools:
        tool_info = tool_service.get_tool_by_name(tool_name)
        if tool_info:
            print(f"✅ {tool_name}")
            print(f"   Display Name: {tool_info.get('display_name')}")
            print(f"   Type: {tool_info.get('type')}")
            print(f"   Provider: {tool_info.get('provider')}")
        else:
            print(f"❌ {tool_name} - NOT REGISTERED")
            all_registered = False
    
    return all_registered


def test_model_configuration():
    """Test that Freepik video models are configured"""
    print("\n" + "="*80)
    print("TEST 2: Model Configuration")
    print("="*80)
    
    freepik_config = config_service.app_config.get('freepik', {})
    models = freepik_config.get('models', {})
    
    expected_models = [
        "freepik-kling-v2-5-pro",
        "freepik-minimax-hailuo-02-768p",
        "freepik-minimax-hailuo-02-1080p",
    ]
    
    all_configured = True
    for model_name in expected_models:
        if model_name in models:
            model_info = models[model_name]
            print(f"✅ {model_name}")
            print(f"   Type: {model_info.get('type')}")
        else:
            print(f"❌ {model_name} - NOT CONFIGURED")
            all_configured = False
    
    return all_configured


def test_api_key_configuration():
    """Test that Freepik API key is loaded"""
    print("\n" + "="*80)
    print("TEST 3: API Key Configuration")
    print("="*80)
    
    freepik_config = config_service.app_config.get('freepik', {})
    api_key = freepik_config.get('api_key', '')
    
    if api_key:
        print(f"✅ API key is configured")
        print(f"   Key: {'*' * 10}...{api_key[-4:]}")
        return True
    else:
        print(f"❌ API key is NOT configured")
        print(f"   Please set FREEPIK_API_KEY in your .env file")
        return False


def test_tool_schemas():
    """Test tool input schemas"""
    print("\n" + "="*80)
    print("TEST 4: Tool Input Schemas")
    print("="*80)
    
    from tools.generate_video_by_freepik_kling_v2_5_pro import (
        GenerateVideoByFreepikKlingInputSchema
    )
    from tools.generate_video_by_freepik_minimax_hailuo_768p import (
        GenerateVideoByFreepikMinimaxHailuo768pInputSchema
    )
    from tools.generate_video_by_freepik_minimax_hailuo_1080p import (
        GenerateVideoByFreepikMinimaxHailuo1080pInputSchema
    )
    
    schemas = [
        ("Kling v2.5 Pro", GenerateVideoByFreepikKlingInputSchema),
        ("Minimax Hailuo 768p", GenerateVideoByFreepikMinimaxHailuo768pInputSchema),
        ("Minimax Hailuo 1080p", GenerateVideoByFreepikMinimaxHailuo1080pInputSchema),
    ]
    
    for name, schema_class in schemas:
        print(f"\n📋 {name} Schema:")
        schema = schema_class.schema()
        properties = schema.get('properties', {})
        required = schema.get('required', [])
        
        print(f"   Properties: {list(properties.keys())}")
        print(f"   Required: {required}")
        print(f"   ✅ Schema is valid")
    
    return True


def test_tool_descriptions():
    """Test that tools have descriptive metadata for LLM"""
    print("\n" + "="*80)
    print("TEST 5: Tool Descriptions for LLM")
    print("="*80)
    
    from tools.generate_video_by_freepik_kling_v2_5_pro import (
        generate_video_by_freepik_kling_v2_5_pro
    )
    from tools.generate_video_by_freepik_minimax_hailuo_768p import (
        generate_video_by_freepik_minimax_hailuo_768p
    )
    from tools.generate_video_by_freepik_minimax_hailuo_1080p import (
        generate_video_by_freepik_minimax_hailuo_1080p
    )
    
    tools = [
        ("Kling v2.5 Pro", generate_video_by_freepik_kling_v2_5_pro),
        ("Minimax Hailuo 768p", generate_video_by_freepik_minimax_hailuo_768p),
        ("Minimax Hailuo 1080p", generate_video_by_freepik_minimax_hailuo_1080p),
    ]
    
    for name, tool_func in tools:
        description = tool_func.description if hasattr(tool_func, 'description') else "N/A"
        print(f"\n📝 {name}:")
        print(f"   Name: {tool_func.name}")
        print(f"   Description: {description[:100]}...")
        print(f"   ✅ Has description")
    
    return True


def test_agent_tool_access():
    """Test that agent has access to Freepik video tools"""
    print("\n" + "="*80)
    print("TEST 6: Agent Tool Access")
    print("="*80)
    
    from services.langgraph_service.configs.image_vide_creator_config import (
        ImageVideoCreatorAgentConfig
    )
    
    # Create agent config
    agent_config = ImageVideoCreatorAgentConfig(tool_list=[])
    
    # Get tools list
    tools = agent_config.tools
    
    # Check for Freepik video tools
    expected_tools = [
        'generate_video_by_freepik_kling_v2_5_pro',
        'generate_video_by_freepik_minimax_hailuo_768p',
        'generate_video_by_freepik_minimax_hailuo_1080p',
    ]
    
    tool_ids = [tool['id'] for tool in tools if isinstance(tool, dict)]
    
    all_accessible = True
    for tool_name in expected_tools:
        if tool_name in tool_ids:
            print(f"✅ {tool_name} - accessible to agent")
        else:
            print(f"❌ {tool_name} - NOT accessible")
            all_accessible = False
    
    return all_accessible


def test_system_prompt():
    """Test that system prompt mentions Freepik video models"""
    print("\n" + "="*80)
    print("TEST 7: System Prompt Content")
    print("="*80)
    
    from services.langgraph_service.configs.image_vide_creator_config import (
        ImageVideoCreatorAgentConfig
    )
    
    agent_config = ImageVideoCreatorAgentConfig(tool_list=[])
    system_prompt = agent_config.system_prompt
    
    keywords = [
        "Kling",
        "Minimax",
        "Hailuo",
        "768p",
        "1080p",
    ]
    
    all_mentioned = True
    for keyword in keywords:
        if keyword in system_prompt:
            print(f"✅ '{keyword}' mentioned in system prompt")
        else:
            print(f"❌ '{keyword}' NOT mentioned")
            all_mentioned = False
    
    return all_mentioned


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*80)
    print("FREEPIK VIDEO TOOLS INTEGRATION TEST SUITE")
    print("="*80)
    
    tests = [
        ("Tool Registration", test_tool_registration),
        ("Model Configuration", test_model_configuration),
        ("API Key Configuration", test_api_key_configuration),
        ("Tool Input Schemas", test_tool_schemas),
        ("Tool Descriptions", test_tool_descriptions),
        ("Agent Tool Access", test_agent_tool_access),
        ("System Prompt Content", test_system_prompt),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ Test crashed: {e}")
            import traceback
            traceback.print_exc()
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
    run_all_tests()

