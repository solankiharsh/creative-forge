#!/usr/bin/env python3
"""
Test Supabase Storage Integration
Verifies the complete flow: upload → storage → retrieval
"""

import asyncio
import httpx
import sys
from pathlib import Path

# Colors for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

async def test_supabase_storage():
    """Test complete Supabase Storage flow"""
    
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}🧪 Supabase Storage Integration Test{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")
    
    base_url = "http://localhost:8080"
    test_results = []
    
    # Test 1: Check if server is running
    print(f"{YELLOW}Test 1: Checking if server is running...{RESET}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{base_url}/health", timeout=5.0)
            if response.status_code == 200:
                print(f"{GREEN}✅ Server is running on {base_url}{RESET}\n")
                test_results.append(("Server Running", True))
            else:
                print(f"{RED}❌ Server returned status: {response.status_code}{RESET}\n")
                test_results.append(("Server Running", False))
                return test_results
    except Exception as e:
        print(f"{RED}❌ Server not running: {e}{RESET}\n")
        print(f"{YELLOW}💡 Start server with: cd server && python main.py{RESET}\n")
        test_results.append(("Server Running", False))
        return test_results
    
    # Test 2: Create a test image
    print(f"{YELLOW}Test 2: Creating test image...{RESET}")
    try:
        from PIL import Image
        import io
        
        # Create a simple test image (100x100 red square)
        img = Image.new('RGB', (100, 100), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        print(f"{GREEN}✅ Test image created (100x100 red square){RESET}\n")
        test_results.append(("Create Test Image", True))
    except Exception as e:
        print(f"{RED}❌ Failed to create test image: {e}{RESET}\n")
        test_results.append(("Create Test Image", False))
        return test_results
    
    # Test 3: Upload image to server
    print(f"{YELLOW}Test 3: Uploading image to server...{RESET}")
    try:
        async with httpx.AsyncClient() as client:
            files = {
                'file': ('test_image.png', img_bytes.getvalue(), 'image/png')
            }
            response = await client.post(
                f"{base_url}/api/upload_image",
                files=files,
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                file_id = result.get('file_id')
                url = result.get('url')
                storage_url = result.get('storage_url')
                local_url = result.get('local_url')
                
                print(f"{GREEN}✅ Image uploaded successfully!{RESET}")
                print(f"   📄 File ID: {file_id}")
                print(f"   🔗 URL: {url}")
                
                if storage_url:
                    print(f"   ☁️  Supabase URL: {GREEN}{storage_url}{RESET}")
                    supabase_used = True
                else:
                    print(f"   📁 Local URL: {YELLOW}{local_url}{RESET}")
                    print(f"   {YELLOW}⚠️  Supabase Storage not used (fallback to local){RESET}")
                    supabase_used = False
                
                print()
                test_results.append(("Upload Image", True))
                test_results.append(("Supabase Storage Used", supabase_used))
            else:
                print(f"{RED}❌ Upload failed: {response.status_code}{RESET}")
                print(f"   Response: {response.text}\n")
                test_results.append(("Upload Image", False))
                return test_results
                
    except Exception as e:
        print(f"{RED}❌ Upload error: {e}{RESET}\n")
        test_results.append(("Upload Image", False))
        return test_results
    
    # Test 4: Verify image can be retrieved
    print(f"{YELLOW}Test 4: Retrieving image from URL...{RESET}")
    try:
        async with httpx.AsyncClient() as client:
            # Try Supabase URL first, then fall back to local
            test_url = storage_url if storage_url else url
            
            response = await client.get(test_url, timeout=10.0)
            
            if response.status_code == 200:
                img_data = response.content
                print(f"{GREEN}✅ Image retrieved successfully!{RESET}")
                print(f"   📊 Size: {len(img_data)} bytes")
                print(f"   📍 From: {'Supabase Storage' if storage_url and 'supabase.co' in test_url else 'Local Storage'}")
                
                # Verify it's a valid image
                try:
                    from PIL import Image
                    img_retrieved = Image.open(io.BytesIO(img_data))
                    width, height = img_retrieved.size
                    print(f"   🖼️  Dimensions: {width}x{height}")
                    print(f"   ✅ Valid image format\n")
                    test_results.append(("Retrieve Image", True))
                except Exception as e:
                    print(f"   {RED}❌ Invalid image data: {e}{RESET}\n")
                    test_results.append(("Retrieve Image", False))
            else:
                print(f"{RED}❌ Failed to retrieve image: {response.status_code}{RESET}\n")
                test_results.append(("Retrieve Image", False))
                
    except Exception as e:
        print(f"{RED}❌ Retrieval error: {e}{RESET}\n")
        test_results.append(("Retrieve Image", False))
    
    # Test 5: Check Supabase Storage directly (if used)
    if supabase_used and storage_url:
        print(f"{YELLOW}Test 5: Verifying Supabase Storage directly...{RESET}")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.head(storage_url, timeout=10.0)
                
                if response.status_code == 200:
                    print(f"{GREEN}✅ File exists in Supabase Storage{RESET}")
                    print(f"   📦 Content-Type: {response.headers.get('content-type')}")
                    print(f"   📏 Content-Length: {response.headers.get('content-length')} bytes")
                    print(f"   🔒 Cache-Control: {response.headers.get('cache-control', 'not set')}\n")
                    test_results.append(("Supabase Storage Direct Access", True))
                else:
                    print(f"{RED}❌ File not accessible in Supabase Storage: {response.status_code}{RESET}\n")
                    test_results.append(("Supabase Storage Direct Access", False))
        except Exception as e:
            print(f"{RED}❌ Supabase Storage check failed: {e}{RESET}\n")
            test_results.append(("Supabase Storage Direct Access", False))
    
    return test_results


def print_summary(results):
    """Print test summary"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}📊 Test Summary{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{GREEN}✅ PASS{RESET}" if result else f"{RED}❌ FAIL{RESET}"
        print(f"  {status} - {test_name}")
    
    print(f"\n{BLUE}{'='*60}{RESET}")
    if passed == total:
        print(f"{GREEN}🎉 All tests passed! ({passed}/{total}){RESET}")
        print(f"{GREEN}✅ Supabase Storage is working correctly!{RESET}")
    else:
        print(f"{YELLOW}⚠️  {passed}/{total} tests passed{RESET}")
        if any(name == "Supabase Storage Used" and not result for name, result in results):
            print(f"\n{YELLOW}💡 Supabase Storage not being used - Check:{RESET}")
            print(f"   1. Server logs for Supabase Storage initialization")
            print(f"   2. Environment variables: VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY")
            print(f"   3. Supabase bucket 'images' exists and is public")
    print(f"{BLUE}{'='*60}{RESET}\n")


if __name__ == "__main__":
    try:
        results = asyncio.run(test_supabase_storage())
        print_summary(results)
        
        # Exit with appropriate code
        passed = sum(1 for _, result in results if result)
        total = len(results)
        sys.exit(0 if passed == total else 1)
        
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Test interrupted by user{RESET}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n{RED}Test failed with error: {e}{RESET}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)

