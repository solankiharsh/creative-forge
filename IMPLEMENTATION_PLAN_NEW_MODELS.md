# Implementation Plan: New Models Integration

## Summary
Add support for:
1. **Gemini 2.5 Flash Image Preview** (Freepik API + Google API)
2. **Wan v2.2 Video Models** (3 resolutions: 720p, 580p, 480p via Freepik)
3. **New Text Models** (gpt-5-2025-08-07, gpt-4.1, claude-sonnet-4.5)

## Phase 1: Gemini 2.5 Flash Image Preview

### 1.1 Freepik Gemini Service (NEW)
**File**: `server/services/freepik_gemini_service.py`

**Pattern**: Follow `freepik_seedream_service.py` structure

**Implementation**:
```python
class FreepikGeminiService:
    """
    Freepik Gemini 2.5 Flash API service
    
    Endpoints:
    - POST /v1/ai/gemini-2-5-flash-image-preview - Create task
    - GET /v1/ai/gemini-2-5-flash-image-preview/{task-id} - Get status
    
    Features:
    - Support reference_images (base64 or URLs)
    - Support webhook_url for async notifications
    - Poll-based completion checking
    """
```

**Methods to implement**:
- `__init__()` - Initialize with lazy config loading
- `_ensure_config_loaded()` - Load from config_service
- `_is_configured()` - Check API key exists
- `_build_headers()` - Return `{"x-freepik-api-key": token, "Content-Type": "application/json"}`
- `create_task(prompt, reference_images=None, webhook_url=None)` - POST to create task
- `get_task_status(task_id)` - GET task status
- `poll_for_completion(task_id, max_attempts=150, interval=2.0)` - Poll until COMPLETED/FAILED
- `generate_image(prompt, reference_images=None)` - Orchestrate full workflow
- `is_configured()` - Public config check

**API Details**:
- Endpoint: `https://api.freepik.com/v1/ai/gemini-2-5-flash-image-preview`
- Headers: `x-freepik-api-key`
- Payload: `{"prompt": str, "reference_images": [str], "webhook_url": str?}`
- Response: `{"data": {"task_id": str}}`
- Status: `CREATED → IN_PROGRESS → COMPLETED/FAILED`

---

### 1.2 Google Gemini Service (EXTEND)
**File**: `server/services/google_service.py`

**Add Method**:
```python
async def generate_image_gemini(
    self,
    prompt: str,
    reference_images: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate image using Google's Gemini 2.5 Flash Image Preview
    
    Endpoint: https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image-preview:predict
    """
```

**Implementation Notes**:
- Use Google's native API format (similar to Veo3 pattern)
- Add `?key={api_key}` to URL
- Payload structure:
  ```json
  {
    "instances": [{
      "prompt": str,
      "reference_images": [str]  // Optional
    }],
    "parameters": {
      "sampleCount": 1
    }
  }
  ```
- Parse response: `predictions[0].image_url` or `predictions[0].content`

---

### 1.3 Gemini Image Provider (NEW)
**File**: `server/tools/image_providers/gemini_provider.py`

**Pattern**: Follow `freepik_provider.py` structure (already exists, needs extension)

**Update Class**:
```python
class GeminiImageProvider(ImageProviderBase):
    """Gemini 2.5 Flash Image generation - supports Freepik and Google APIs"""
    
    def __init__(self):
        super().__init__()
        self.freepik_service = FreepikGeminiService()
        self.google_service = GoogleService()
```

**Add Method**:
```python
async def _generate_with_gemini(
    self,
    prompt: str,
    input_images: Optional[list[str]],
    provider: str,  # 'freepik' or 'google'
    metadata: Optional[Dict[str, Any]],
) -> Tuple[str, int, int, str]:
    """Route to appropriate Gemini service"""
```

---

### 1.4 Gemini Tools (NEW)
**Files**:
- `server/tools/generate_image_by_freepik_gemini_2_5_flash.py`
- `server/tools/generate_image_by_google_gemini_2_5_flash.py`

**Pattern**: Follow `generate_image_by_freepik_seedream_v4.py`

**Schema**:
```python
class GenerateImageByGeminiInputSchema(BaseModel):
    prompt: str = Field(description="Image generation prompt")
    reference_images: Optional[List[str]] = Field(
        default=None,
        description="Optional reference images (base64 or URLs)"
    )
    tool_call_id: Annotated[str, InjectedToolCallId]
```

**Tool Definition**:
```python
@tool(
    "generate_image_by_freepik_gemini_2_5_flash",
    description="Generate images using Gemini 2.5 Flash via Freepik. Supports reference images.",
    args_schema=GenerateImageByGeminiInputSchema,
)
async def generate_image_by_freepik_gemini_2_5_flash(...) -> str:
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='freepik',
        model='freepik-gemini-2-5-flash',
        prompt=prompt,
        aspect_ratio='1:1',  # Default
        input_images=reference_images,
    )
```

---

## Phase 2: Wan v2.2 Video Models

### 2.1 Freepik Wan Service (NEW)
**File**: `server/services/freepik_wan_service.py`

**Pattern**: Follow `freepik_seedream_service.py` structure

**Implementation**:
```python
class FreepikWanService:
    """
    Freepik Wan v2.2 Image-to-Video API service
    
    Endpoints:
    - POST /v1/ai/image-to-video/wan-v2-2-{resolution} - Create task
    - GET /v1/ai/image-to-video/wan-v2-2-{resolution}/{task-id} - Get status
    
    Resolutions: 720p, 580p, 480p
    """
```

**Methods**:
- `create_video_task(image, prompt, duration, aspect_ratio, resolution, seed=None, webhook_url=None)`
- `get_task_status(task_id, resolution)`
- `poll_for_completion(task_id, resolution, max_attempts=150, interval=2.0)`
- `generate_video(image, prompt, duration, aspect_ratio, resolution, seed=None)`
- `is_configured()`

**API Details**:
- Endpoint: `https://api.freepik.com/v1/ai/image-to-video/wan-v2-2-{720p|580p|480p}`
- Headers: `x-freepik-api-key`
- Payload:
  ```json
  {
    "webhook_url": str?,
    "image": str,  // URL or base64
    "prompt": str,
    "duration": "5",  // String: "5" or "10"
    "aspect_ratio": "auto",  // "auto", "16:9", "9:16", "1:1"
    "seed": int?
  }
  ```
- Response: `{"data": {"task_id": str}}`
- Status flow: Same as Seedream

---

### 2.2 Update Freepik Video Provider
**File**: `server/tools/video_providers/freepik_provider.py`

**Add Method**:
```python
async def _generate_wan_v2_2(
    self,
    prompt: str,
    input_image: str,
    duration: int,
    aspect_ratio: str,
    resolution: str,  # '720p', '580p', '480p'
    seed: Optional[int] = None,
) -> str:
    """Generate video using Wan v2.2 model"""
```

**Update `generate()` method**:
```python
async def generate(self, ...):
    if 'wan' in model.lower():
        return await self._generate_wan_v2_2(...)
    elif 'kling' in model.lower():
        return await self._generate_kling(...)
    # ... existing logic
```

---

### 2.3 Wan Video Tools (NEW)
**Files**:
- `server/tools/generate_video_by_freepik_wan_v2_2_720p.py`
- `server/tools/generate_video_by_freepik_wan_v2_2_580p.py`
- `server/tools/generate_video_by_freepik_wan_v2_2_480p.py`

**Pattern**: Follow `generate_video_by_freepik_minimax_hailuo_1080p.py`

**Schema**:
```python
class GenerateVideoByWanInputSchema(BaseModel):
    prompt: str = Field(description="Video motion/camera prompt")
    input_image: str = Field(description="Required. Input image URL or file_id")
    duration: int = Field(default=5, description="Duration: 5 or 10 seconds")
    aspect_ratio: str = Field(default="auto", description="auto, 16:9, 9:16, 1:1")
    seed: Optional[int] = Field(default=None, description="Random seed")
    tool_call_id: Annotated[str, InjectedToolCallId]
```

**Tool Definition**:
```python
@tool(
    "generate_video_by_freepik_wan_v2_2_720p",
    description="Generate 720p videos from images using Wan v2.2. Image-to-video with motion control.",
    args_schema=GenerateVideoByWanInputSchema,
)
async def generate_video_by_freepik_wan_v2_2_720p(...) -> str:
    return await generate_video_with_provider(
        prompt=prompt,
        resolution="720p",
        duration=duration,
        aspect_ratio=aspect_ratio,
        model="freepik-wan-v2-2-720p",
        tool_call_id=tool_call_id,
        config=config,
        input_images=[input_image],
        camera_fixed=False,
        seed=seed,
    )
```

---

## Phase 3: New Text Models

### 3.1 Update Config Service
**File**: `server/services/config_service.py`

**Add to `DEFAULT_PROVIDERS_CONFIG`**:
```python
'creativeforge': {
    'models': {
        # ... existing models ...
        'gpt-5-2025-08-07': {'type': 'text'},
        'gpt-4.1': {'type': 'text'},
        'anthropic/claude-sonnet-4.5': {'type': 'text'},
    },
    # ... rest of config
},
'openai': {
    'models': {
        # ... existing models ...
        'gpt-5-2025-08-07': {'type': 'text'},
        'gpt-4.1': {'type': 'text'},
    },
    # ... rest of config
},
'anthropic': {
    'models': {
        # ... existing models ...
        'claude-sonnet-4.5': {'type': 'text'},
    },
    # ... rest of config
},
```

**Notes**:
- No tool files needed for text models
- These models are used by the LangGraph agent directly
- Frontend will automatically detect them via `/list_models` endpoint

---

## Phase 4: Registration and Configuration

### 4.1 Register New Image Tools
**File**: `server/services/tool_service.py`

**Add to `TOOL_MAPPING`**:
```python
TOOL_MAPPING: Dict[str, ToolInfo] = {
    # ... existing tools ...
    
    # Gemini 2.5 Flash
    "generate_image_by_freepik_gemini_2_5_flash": {
        "display_name": "Gemini 2.5 Flash (Freepik)",
        "type": "image",
        "provider": "freepik",
        "tool_function": generate_image_by_freepik_gemini_2_5_flash,
    },
    "generate_image_by_google_gemini_2_5_flash": {
        "display_name": "Gemini 2.5 Flash (Google)",
        "type": "image",
        "provider": "google",
        "tool_function": generate_image_by_google_gemini_2_5_flash,
    },
}
```

### 4.2 Register New Video Tools
**Add to `TOOL_MAPPING`**:
```python
    # Wan v2.2
    "generate_video_by_freepik_wan_v2_2_720p": {
        "display_name": "Wan v2.2 720p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_wan_v2_2_720p,
    },
    "generate_video_by_freepik_wan_v2_2_580p": {
        "display_name": "Wan v2.2 580p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_wan_v2_2_580p,
    },
    "generate_video_by_freepik_wan_v2_2_480p": {
        "display_name": "Wan v2.2 480p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_wan_v2_2_480p,
    },
```

### 4.3 Update Imports
**Add to top of `tool_service.py`**:
```python
from tools.generate_image_by_freepik_gemini_2_5_flash import generate_image_by_freepik_gemini_2_5_flash
from tools.generate_image_by_google_gemini_2_5_flash import generate_image_by_google_gemini_2_5_flash
from tools.generate_video_by_freepik_wan_v2_2_720p import generate_video_by_freepik_wan_v2_2_720p
from tools.generate_video_by_freepik_wan_v2_2_580p import generate_video_by_freepik_wan_v2_2_580p
from tools.generate_video_by_freepik_wan_v2_2_480p import generate_video_by_freepik_wan_v2_2_480p
```

### 4.4 Update Image Generation Core
**File**: `server/tools/utils/image_generation_core.py`

**Add to `IMAGE_PROVIDERS`** (if not already present):
```python
IMAGE_PROVIDERS: dict[str, ImageProviderBase] = {
    # ... existing ...
    "gemini": GeminiImageProvider(),  # Should already exist, ensure it's updated
}
```

---

## Phase 5: Testing Plan

### 5.1 Service Layer Tests

#### Test Freepik Gemini Service
```bash
# Test script: test_scripts/test_freepik_gemini.py
python test_scripts/test_freepik_gemini.py
```

**Test cases**:
1. Test `create_task()` - Verify task_id returned
2. Test `get_task_status()` - Verify status parsing
3. Test `poll_for_completion()` - Verify polling logic
4. Test `generate_image()` - Full workflow
5. Test with `reference_images` parameter

#### Test Freepik Wan Service
```bash
python test_scripts/test_freepik_wan.py
```

**Test cases**:
1. Test all 3 resolutions (720p, 580p, 480p)
2. Test with image URL input
3. Test with different durations (5s, 10s)
4. Test aspect ratios (auto, 16:9, 9:16, 1:1)
5. Test with seed parameter

#### Test Google Gemini Service
```bash
python test_scripts/test_google_gemini.py
```

**Test cases**:
1. Test basic text-to-image
2. Test with reference images
3. Test error handling
4. Compare output with Freepik version

### 5.2 Tool Layer Tests

#### Test Image Tools
```bash
# Via API endpoint
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Generate a sunset using Gemini 2.5 Flash via Freepik"}],
    "model": "gpt-4o",
    "tools": ["generate_image_by_freepik_gemini_2_5_flash"]
  }'
```

**Test cases**:
1. Gemini via Freepik (with and without reference images)
2. Gemini via Google (with and without reference images)
3. Verify images saved to canvas
4. Verify metadata stored correctly

#### Test Video Tools
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Animate this image with Wan v2.2 720p"}],
    "model": "gpt-4o",
    "tools": ["generate_video_by_freepik_wan_v2_2_720p"]
  }'
```

**Test cases**:
1. All 3 Wan resolutions (720p, 580p, 480p)
2. Test with canvas image as input
3. Test with different prompts (camera, motion)
4. Verify video saved and playable

### 5.3 Text Model Tests

**Test via Frontend**:
1. Open Creative Forge
2. Check Models dropdown - verify new models appear
3. Select each new model:
   - gpt-5-2025-08-07
   - gpt-4.1
   - claude-sonnet-4.5
4. Send test prompts
5. Verify responses stream correctly

**Test via API**:
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Hello"}],
    "model": "gpt-5-2025-08-07"
  }'
```

### 5.4 Integration Tests

**End-to-End Workflow**:
1. Create new canvas
2. Select Gemini tool (Freepik or Google)
3. Generate image with prompt
4. Use generated image as input for Wan v2.2
5. Generate video
6. Verify both assets in canvas
7. Verify template generation works

---

## Phase 6: Documentation

### 6.1 Update API Documentation
**File**: `docs/api-endpoints.md`

Add sections for:
- Gemini 2.5 Flash Image (Freepik)
- Gemini 2.5 Flash Image (Google)
- Wan v2.2 Video (all resolutions)

### 6.2 Update Model Documentation
**File**: `docs/supported-models.md`

Add:
- Text Models section with new GPT/Claude models
- Image Models section with Gemini
- Video Models section with Wan v2.2

### 6.3 Update README
Add quick start examples for new models

---

## Phase 7: Deployment Checklist

### Pre-deployment
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] Code review completed
- [ ] Documentation updated
- [ ] Environment variables documented

### Configuration Required
```env
# Freepik API (for Gemini + Wan)
FREEPIK_API_KEY=fpk_xxxxx

# Google API (for Gemini native)
GOOGLE_API_KEY=AIzaSyXXXXX

# OpenAI (for new GPT models)
OPENAI_API_KEY=sk-xxxxx

# Anthropic (for Claude 4.5)
ANTHROPIC_API_KEY=sk-ant-xxxxx
```

### Deployment Steps
1. Deploy backend changes
2. Run database migrations (if any)
3. Restart services
4. Verify `/list_models` endpoint
5. Verify `/list_tools` endpoint
6. Test one workflow for each new model
7. Monitor logs for errors

---

## Implementation Order

### Week 1: Core Services
1. Day 1-2: Implement `FreepikGeminiService`
2. Day 2-3: Implement `FreepikWanService`
3. Day 3-4: Extend `GoogleService` for Gemini
4. Day 4-5: Write service layer tests

### Week 2: Tools and Providers
1. Day 1-2: Implement Gemini image tools (Freepik + Google)
2. Day 2-3: Implement Wan video tools (all 3 resolutions)
3. Day 3-4: Update providers and core modules
4. Day 4-5: Write tool layer tests

### Week 3: Configuration and Testing
1. Day 1: Add text models to config
2. Day 2: Register all tools in `tool_service.py`
3. Day 3-4: Integration testing
4. Day 5: Bug fixes and refinement

### Week 4: Documentation and Deployment
1. Day 1-2: Write documentation
2. Day 3: Staging deployment
3. Day 4: Production deployment
4. Day 5: Monitoring and hotfixes

---

## Success Criteria

### Gemini 2.5 Flash
- ✅ Can generate images via Freepik API
- ✅ Can generate images via Google API
- ✅ Reference images work correctly
- ✅ Images saved to canvas with metadata
- ✅ Tool appears in frontend selector

### Wan v2.2
- ✅ All 3 resolutions (720p, 580p, 480p) work
- ✅ Image-to-video workflow functional
- ✅ Aspect ratios handled correctly
- ✅ Videos playable in canvas
- ✅ Tools appear in frontend selector

### Text Models
- ✅ All 3 models appear in Models dropdown
- ✅ Streaming works for all models
- ✅ Responses are correct and coherent
- ✅ No regression for existing models

### Overall
- ✅ No breaking changes to existing features
- ✅ All tests passing
- ✅ Documentation complete
- ✅ Performance acceptable (no significant slowdown)
- ✅ Error handling robust

---

## Risk Mitigation

### API Rate Limits
- Implement exponential backoff
- Add retry logic with jitter
- Monitor usage and implement queueing if needed

### API Changes
- Version all API endpoints
- Implement feature flags for new models
- Easy rollback mechanism

### Performance
- Cache API responses where appropriate
- Implement request debouncing
- Monitor latency metrics

### Error Handling
- Comprehensive error messages
- Fallback mechanisms
- Detailed logging for debugging

---

## Notes

- All services follow the same pattern: `create_task` → `poll_for_completion` → `return results`
- All tools use `@tool` decorator with proper schemas
- All providers inherit from base classes
- All models registered in `config_service.py` and `tool_service.py`
- Frontend requires no changes (auto-detects via API)

