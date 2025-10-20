# Quick Implementation Checklist

## 🎯 Goal
Add 14 new models: Gemini 2.5 Flash Image (2 APIs), Wan v2.2 Video (3 resolutions), and 3 text models

---

## ✅ Phase 1: Gemini 2.5 Flash Image (Freepik + Google)

### Services (2 files)
- [ ] `server/services/freepik_gemini_service.py` - NEW
  - Pattern: Copy `freepik_seedream_service.py`
  - Endpoint: `/v1/ai/gemini-2-5-flash-image-preview`
  - Methods: `create_task()`, `poll_for_completion()`, `generate_image()`
  
- [ ] `server/services/google_service.py` - EXTEND
  - Add method: `generate_image_gemini()`
  - Endpoint: `gemini-2.5-flash-image-preview:predict`

### Providers (1 file)
- [ ] `server/tools/image_providers/gemini_provider.py` - UPDATE
  - Add routing logic for Freepik vs Google
  - Import new services

### Tools (2 files)
- [ ] `server/tools/generate_image_by_freepik_gemini_2_5_flash.py` - NEW
- [ ] `server/tools/generate_image_by_google_gemini_2_5_flash.py` - NEW
  - Pattern: Copy `generate_image_by_freepik_seedream_v4.py`
  - Add `reference_images` parameter

### Registration
- [ ] `server/services/tool_service.py`
  - Import 2 new tools
  - Add 2 entries to `TOOL_MAPPING`

### Config
- [ ] `server/services/config_service.py`
  - Add `'gemini-2-5-flash-image-preview': {'type': 'image'}` to gemini provider

---

## ✅ Phase 2: Wan v2.2 Video (720p, 580p, 480p)

### Services (1 file)
- [ ] `server/services/freepik_wan_service.py` - NEW
  - Pattern: Copy `freepik_seedream_service.py`
  - Endpoint: `/v1/ai/image-to-video/wan-v2-2-{resolution}`
  - Methods: `create_video_task()`, `poll_for_completion()`, `generate_video()`
  - Handle 3 resolutions: 720p, 580p, 480p

### Providers (1 file)
- [ ] `server/tools/video_providers/freepik_provider.py` - EXTEND
  - Add method: `_generate_wan_v2_2()`
  - Update `generate()` to route Wan models

### Tools (3 files)
- [ ] `server/tools/generate_video_by_freepik_wan_v2_2_720p.py` - NEW
- [ ] `server/tools/generate_video_by_freepik_wan_v2_2_580p.py` - NEW
- [ ] `server/tools/generate_video_by_freepik_wan_v2_2_480p.py` - NEW
  - Pattern: Copy `generate_video_by_freepik_minimax_hailuo_1080p.py`
  - Add `input_image` parameter (required)
  - Add `seed` parameter (optional)

### Registration
- [ ] `server/services/tool_service.py`
  - Import 3 new tools
  - Add 3 entries to `TOOL_MAPPING`

### Config
- [ ] `server/services/config_service.py`
  - Add to freepik provider:
    - `'freepik-wan-v2-2-720p': {'type': 'video'}`
    - `'freepik-wan-v2-2-580p': {'type': 'video'}`
    - `'freepik-wan-v2-2-480p': {'type': 'video'}`

---

## ✅ Phase 3: Text Models (GPT-5, GPT-4.1, Claude 4.5)

### Config Only (1 file)
- [ ] `server/services/config_service.py`
  - Add to `creativeforge` provider:
    - `'gpt-5-2025-08-07': {'type': 'text'}`
    - `'gpt-4.1': {'type': 'text'}`
    - `'anthropic/claude-sonnet-4.5': {'type': 'text'}`
  - Add to `openai` provider:
    - `'gpt-5-2025-08-07': {'type': 'text'}`
    - `'gpt-4.1': {'type': 'text'}`
  - Add to `anthropic` provider:
    - `'claude-sonnet-4.5': {'type': 'text'}`

**Note**: No tool files needed for text models!

---

## 📊 Summary

### Files to Create (9 NEW files)
1. ✅ `server/services/freepik_gemini_service.py`
2. ✅ `server/services/freepik_wan_service.py`
3. ✅ `server/tools/generate_image_by_freepik_gemini_2_5_flash.py`
4. ✅ `server/tools/generate_image_by_google_gemini_2_5_flash.py`
5. ✅ `server/tools/generate_video_by_freepik_wan_v2_2_720p.py`
6. ✅ `server/tools/generate_video_by_freepik_wan_v2_2_580p.py`
7. ✅ `server/tools/generate_video_by_freepik_wan_v2_2_480p.py`
8. ✅ `test_scripts/test_freepik_gemini.py`
9. ✅ `test_scripts/test_freepik_wan.py`

### Files to Update (4 EXTEND files)
1. ✅ `server/services/google_service.py` - Add `generate_image_gemini()`
2. ✅ `server/services/config_service.py` - Add model configs
3. ✅ `server/services/tool_service.py` - Register tools
4. ✅ `server/tools/video_providers/freepik_provider.py` - Add Wan support

### Files to Check (1 UPDATE file)
1. ✅ `server/tools/image_providers/gemini_provider.py` - Verify routing

---

## 🧪 Testing Checklist

### Gemini Image Tests
- [ ] Freepik API: Text-to-image
- [ ] Freepik API: With reference images
- [ ] Google API: Text-to-image
- [ ] Google API: With reference images
- [ ] Verify images saved to canvas
- [ ] Verify metadata correct

### Wan Video Tests
- [ ] 720p: Image-to-video
- [ ] 580p: Image-to-video
- [ ] 480p: Image-to-video
- [ ] Test duration: 5s and 10s
- [ ] Test aspect ratios: auto, 16:9, 9:16, 1:1
- [ ] Verify videos playable
- [ ] Verify metadata correct

### Text Model Tests
- [ ] gpt-5-2025-08-07 appears in dropdown
- [ ] gpt-4.1 appears in dropdown
- [ ] claude-sonnet-4.5 appears in dropdown
- [ ] All models stream correctly
- [ ] All models generate valid responses

---

## 🚀 Quick Start Commands

### Start Development Server
```bash
cd /Users/harshsolanki/Developer/creative-forge-new
make dev  # or: uvicorn server.main:app --reload
```

### Test Individual Service
```bash
# Test Freepik Gemini
python test_scripts/test_freepik_gemini.py

# Test Freepik Wan
python test_scripts/test_freepik_wan.py

# Test Google Gemini
python test_scripts/test_google_gemini.py
```

### Check Models Available
```bash
curl http://localhost:8000/api/v1/list_models | jq
```

### Check Tools Available
```bash
curl http://localhost:8000/api/v1/list_tools | jq
```

### Test via Chat API
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Generate a sunset"}],
    "model": "gpt-4o",
    "tools": ["generate_image_by_freepik_gemini_2_5_flash"]
  }'
```

---

## ⚠️ Common Pitfalls

1. **Forget to import tools** in `tool_service.py`
   - ❌ Tool won't appear in frontend
   - ✅ Always add import + TOOL_MAPPING entry

2. **Wrong endpoint format** in services
   - ❌ `/v1/ai/gemini-2-5-flash-image-preview/{task-id}` (missing model segment)
   - ✅ Check Freepik API docs for exact paths

3. **Missing provider in config**
   - ❌ Tool registered but provider not in config
   - ✅ Add provider to `config_service.py`

4. **Wrong model detection** in providers
   - ❌ Model name doesn't match routing logic
   - ✅ Ensure model names contain identifying keywords

5. **Forgot to restart server** after changes
   - ❌ Changes not reflected
   - ✅ Always restart: `Ctrl+C` then `make dev`

---

## 📝 Environment Variables Needed

```env
# Required for all Freepik models (Gemini + Wan)
FREEPIK_API_KEY=fpk_xxxxxxxxxxxxx

# Required for Google Gemini
GOOGLE_API_KEY=AIzaSyXXXXXXXXXXXXXXXX

# Required for new GPT models
OPENAI_API_KEY=sk-xxxxxxxxxxxxx

# Required for Claude 4.5
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx
```

---

## 🎉 Success Indicators

### After Implementation
1. ✅ `/list_models` shows 3 new text models
2. ✅ `/list_tools` shows 5 new tools (2 Gemini + 3 Wan)
3. ✅ Frontend Models dropdown updated
4. ✅ Frontend Tools selector shows new options
5. ✅ Can generate images with both Gemini APIs
6. ✅ Can generate videos with all 3 Wan resolutions
7. ✅ Can chat with new text models
8. ✅ All existing features still work

---

## 📚 Reference Files

### Pattern Examples
- **Service**: `server/services/freepik_seedream_service.py`
- **Image Tool**: `server/tools/generate_image_by_freepik_seedream_v4.py`
- **Video Tool**: `server/tools/generate_video_by_freepik_minimax_hailuo_1080p.py`
- **Provider**: `server/tools/image_providers/freepik_provider.py`
- **Test**: `test_scripts/` (create new ones based on patterns)

### Documentation
- Full plan: `IMPLEMENTATION_PLAN_NEW_MODELS.md`
- API examples: See curl commands in this file
- Codebase patterns: Follow existing tool structure

---

## 💡 Pro Tips

1. **Start with services** - Get API communication working first
2. **Test incrementally** - Don't implement everything at once
3. **Use existing patterns** - Copy similar files and modify
4. **Check logs** - Use `logger.info()` liberally for debugging
5. **Verify configs** - Always ensure API keys are set
6. **Frontend updates** - Should be automatic via `/list_models` and `/list_tools`
7. **Git branches** - Create feature branch: `git checkout -b feat/add-gemini-wan-models`

---

## 🔍 Debugging Commands

```bash
# Check if service is running
curl http://localhost:8000/health

# View all available models
curl http://localhost:8000/api/v1/list_models | jq '.[] | select(.type=="image")'
curl http://localhost:8000/api/v1/list_models | jq '.[] | select(.type=="video")'
curl http://localhost:8000/api/v1/list_models | jq '.[] | select(.type=="text")'

# View all available tools
curl http://localhost:8000/api/v1/list_tools | jq '.[] | select(.type=="image")'
curl http://localhost:8000/api/v1/list_tools | jq '.[] | select(.type=="video")'

# Check logs
tail -f server.log
tail -f server_new.log

# Test specific tool directly
python -c "
from server.tools.generate_image_by_freepik_gemini_2_5_flash import generate_image_by_freepik_gemini_2_5_flash
print(generate_image_by_freepik_gemini_2_5_flash)
"
```

---

## 📊 Progress Tracker

| Task | Status | Files | Testing |
|------|--------|-------|---------|
| Gemini Freepik | ⬜ | 3 files | ⬜ |
| Gemini Google | ⬜ | 2 files | ⬜ |
| Wan 720p | ⬜ | 2 files | ⬜ |
| Wan 580p | ⬜ | 1 file | ⬜ |
| Wan 480p | ⬜ | 1 file | ⬜ |
| Text Models | ⬜ | 1 file | ⬜ |
| Registration | ⬜ | 2 files | ⬜ |
| Integration | ⬜ | - | ⬜ |
| Documentation | ⬜ | - | ⬜ |

Legend: ⬜ Not Started | 🟨 In Progress | ✅ Complete

---

**Estimated Time**: 3-4 weeks (following implementation order in full plan)
**Complexity**: Medium (following established patterns)
**Risk Level**: Low (non-breaking changes, isolated additions)

