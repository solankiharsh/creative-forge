# Architecture Diagram: New Models Integration

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                 │
│  ┌──────────────────┐  ┌──────────────────┐  ┌───────────────┐ │
│  │  Models Dropdown │  │  Tools Selector  │  │  Chat Input   │ │
│  └────────┬─────────┘  └────────┬─────────┘  └───────┬───────┘ │
│           │                     │                     │          │
│           └─────────────────────┼─────────────────────┘          │
└───────────────────────────────┼────────────────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    API Gateway          │
                    │  /api/v1/chat           │
                    │  /api/v1/list_models    │
                    │  /api/v1/list_tools     │
                    └────────────┬────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
┌───────▼──────────┐    ┌───────▼──────────┐    ┌───────▼──────────┐
│  LangGraph Agent │    │  Model Service   │    │   Tool Service   │
│  (Text Models)   │    │  (List Models)   │    │  (List Tools)    │
└───────┬──────────┘    └──────────────────┘    └───────┬──────────┘
        │                                                │
        │ Uses text models                              │ Registers tools
        │                                                │
┌───────▼────────────────────────────────────────────────▼──────────┐
│                    TOOL SERVICE                                    │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │                     TOOL_MAPPING                              │ │
│  │  ┌─────────────────────────────────────────────────────────┐ │ │
│  │  │ "generate_image_by_freepik_gemini_2_5_flash"           │ │ │
│  │  │ "generate_image_by_google_gemini_2_5_flash"            │ │ │
│  │  │ "generate_video_by_freepik_wan_v2_2_720p"              │ │ │
│  │  │ "generate_video_by_freepik_wan_v2_2_580p"              │ │ │
│  │  │ "generate_video_by_freepik_wan_v2_2_480p"              │ │ │
│  │  └─────────────────────────────────────────────────────────┘ │ │
│  └──────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬───────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
┌───────▼──────────┐    ┌───────▼──────────┐    ┌───────▼──────────┐
│  IMAGE TOOLS     │    │  VIDEO TOOLS     │    │  TEXT MODELS     │
│                  │    │                  │    │  (in config)     │
│  • gemini_2_5    │    │  • wan_720p      │    │                  │
│    (freepik)     │    │  • wan_580p      │    │  • gpt-5-2025    │
│  • gemini_2_5    │    │  • wan_480p      │    │  • gpt-4.1       │
│    (google)      │    │                  │    │  • claude-4.5    │
└───────┬──────────┘    └───────┬──────────┘    └──────────────────┘
        │                        │
        │                        │
┌───────▼────────────────────────▼──────────┐
│         GENERATION CORE                    │
│  ┌────────────────┐  ┌─────────────────┐  │
│  │ Image Core     │  │  Video Core     │  │
│  │ - Routes to    │  │  - Routes to    │  │
│  │   providers    │  │    providers    │  │
│  └───────┬────────┘  └────────┬────────┘  │
└──────────┼─────────────────────┼───────────┘
           │                     │
┌──────────▼─────────────────────▼──────────┐
│            PROVIDERS                       │
│  ┌────────────────┐  ┌─────────────────┐  │
│  │ Gemini         │  │  Freepik        │  │
│  │ Provider       │  │  Video Provider │  │
│  │ - Freepik      │  │  - Wan v2.2     │  │
│  │ - Google       │  │  - Kling        │  │
│  └───────┬────────┘  │  - Minimax      │  │
│          │           └────────┬────────┘  │
└──────────┼────────────────────┼───────────┘
           │                    │
┌──────────▼────────────────────▼───────────┐
│              SERVICES                      │
│  ┌────────────────┐  ┌─────────────────┐  │
│  │ Freepik        │  │  Google         │  │
│  │ Gemini Service │  │  Service        │  │
│  │ - create_task  │  │  - generate_img │  │
│  │ - poll_status  │  │  - generate_vid │  │
│  │ - get_result   │  │                 │  │
│  └───────┬────────┘  └────────┬────────┘  │
│          │                    │            │
│  ┌───────▼────────┐           │            │
│  │ Freepik        │           │            │
│  │ Wan Service    │           │            │
│  │ - create_task  │           │            │
│  │ - poll_status  │           │            │
│  │ - get_result   │           │            │
│  └───────┬────────┘           │            │
└──────────┼────────────────────┼───────────┘
           │                    │
┌──────────▼────────────────────▼───────────┐
│         EXTERNAL APIs                      │
│  ┌────────────────┐  ┌─────────────────┐  │
│  │ Freepik API    │  │  Google API     │  │
│  │ api.freepik.   │  │  googleapis.    │  │
│  │ com/v1/ai/     │  │  com/v1beta/    │  │
│  │                │  │                 │  │
│  │ • gemini-2-5   │  │  • gemini-2-5   │  │
│  │ • wan-v2-2     │  │  • veo-3.0      │  │
│  └────────────────┘  └─────────────────┘  │
└────────────────────────────────────────────┘
```

---

## 🔄 Data Flow: Gemini Image Generation (Freepik)

```
User Request
    │
    ▼
Frontend: "Generate sunset with Gemini"
    │
    ▼
API: POST /api/v1/chat
    │
    ▼
LangGraph Agent
    │
    ├─> Selects: generate_image_by_freepik_gemini_2_5_flash
    │
    ▼
Tool Service
    │
    ├─> Retrieves tool function from TOOL_MAPPING
    │
    ▼
Image Tool: generate_image_by_freepik_gemini_2_5_flash()
    │
    ├─> Calls: generate_image_with_provider()
    │
    ▼
Image Generation Core
    │
    ├─> Routes to: GeminiImageProvider
    │
    ▼
Gemini Provider
    │
    ├─> Calls: FreepikGeminiService.generate_image()
    │
    ▼
Freepik Gemini Service
    │
    ├─> Step 1: create_task()
    │   └─> POST /v1/ai/gemini-2-5-flash-image-preview
    │   └─> Returns: task_id
    │
    ├─> Step 2: poll_for_completion(task_id)
    │   └─> GET /v1/ai/gemini-2-5-flash-image-preview/{task_id}
    │   └─> Loop until: status == "COMPLETED"
    │
    ├─> Step 3: Extract result_urls
    │
    ▼
Download & Save Image
    │
    ├─> Save to: FILES_DIR/{image_id}.png
    │   Save to DB: Canvas assets
    │
    ▼
Return to User
    │
    └─> Frontend displays image in canvas
```

---

## 🎬 Data Flow: Wan Video Generation

```
User Request: "Animate this image with camera zoom"
    │
    ▼
Frontend: Selects image + sends prompt
    │
    ▼
API: POST /api/v1/chat
    │
    ▼
LangGraph Agent
    │
    ├─> Selects: generate_video_by_freepik_wan_v2_2_720p
    │
    ▼
Tool Service
    │
    ├─> Retrieves tool function
    │
    ▼
Video Tool: generate_video_by_freepik_wan_v2_2_720p()
    │
    ├─> Calls: generate_video_with_provider()
    │
    ▼
Video Generation Core
    │
    ├─> Routes to: FreepikVideoProvider
    │
    ▼
Freepik Video Provider
    │
    ├─> Calls: FreepikWanService.generate_video()
    │
    ▼
Freepik Wan Service
    │
    ├─> Step 1: create_video_task()
    │   └─> POST /v1/ai/image-to-video/wan-v2-2-720p
    │   └─> Payload: {image, prompt, duration, aspect_ratio}
    │   └─> Returns: task_id
    │
    ├─> Step 2: poll_for_completion(task_id, "720p")
    │   └─> GET /v1/ai/image-to-video/wan-v2-2-720p/{task_id}
    │   └─> Loop until: status == "COMPLETED"
    │
    ├─> Step 3: Extract video_url
    │
    ▼
Download & Save Video
    │
    ├─> Save to: FILES_DIR/{video_id}.mp4
    │   Save to DB: Canvas assets
    │
    ▼
Return to User
    │
    └─> Frontend plays video in canvas
```

---

## 📊 File Structure

```
creative-forge-new/
│
├── server/
│   ├── services/
│   │   ├── config_service.py          [UPDATE] Add model configs
│   │   ├── tool_service.py            [UPDATE] Register tools
│   │   ├── freepik_gemini_service.py  [NEW]    Gemini API client
│   │   ├── freepik_wan_service.py     [NEW]    Wan API client
│   │   ├── google_service.py          [EXTEND] Add Gemini method
│   │   └── ...
│   │
│   └── tools/
│       ├── image_providers/
│       │   ├── gemini_provider.py     [UPDATE] Route to services
│       │   └── ...
│       │
│       ├── video_providers/
│       │   ├── freepik_provider.py    [EXTEND] Add Wan support
│       │   └── ...
│       │
│       ├── utils/
│       │   ├── image_generation_core.py
│       │   └── ...
│       │
│       ├── video_generation/
│       │   ├── video_generation_core.py
│       │   └── ...
│       │
│       ├── generate_image_by_freepik_gemini_2_5_flash.py  [NEW]
│       ├── generate_image_by_google_gemini_2_5_flash.py   [NEW]
│       ├── generate_video_by_freepik_wan_v2_2_720p.py     [NEW]
│       ├── generate_video_by_freepik_wan_v2_2_580p.py     [NEW]
│       ├── generate_video_by_freepik_wan_v2_2_480p.py     [NEW]
│       └── ...
│
├── test_scripts/
│   ├── test_freepik_gemini.py         [NEW]
│   ├── test_freepik_wan.py            [NEW]
│   ├── test_google_gemini.py          [NEW]
│   └── ...
│
├── IMPLEMENTATION_PLAN_NEW_MODELS.md  [NEW]
├── QUICK_IMPLEMENTATION_CHECKLIST.md  [NEW]
└── ARCHITECTURE_DIAGRAM.md            [NEW] (this file)
```

---

## 🔌 API Endpoints Map

### Freepik API
```
Base URL: https://api.freepik.com

IMAGE GENERATION (Gemini 2.5 Flash)
├─ POST   /v1/ai/gemini-2-5-flash-image-preview
│         Create generation task
│         Body: {prompt, reference_images?, webhook_url?}
│         Returns: {data: {task_id}}
│
├─ GET    /v1/ai/gemini-2-5-flash-image-preview
│         List all tasks (optional)
│
└─ GET    /v1/ai/gemini-2-5-flash-image-preview/{task-id}
          Get task status
          Returns: {data: {status, generated: [urls]}}

VIDEO GENERATION (Wan v2.2)
├─ POST   /v1/ai/image-to-video/wan-v2-2-720p
│         Create 720p video task
│         Body: {image, prompt, duration, aspect_ratio, seed?}
│
├─ POST   /v1/ai/image-to-video/wan-v2-2-580p
│         Create 580p video task
│
├─ POST   /v1/ai/image-to-video/wan-v2-2-480p
│         Create 480p video task
│
└─ GET    /v1/ai/image-to-video/wan-v2-2-{resolution}/{task-id}
          Get task status for any resolution
          Returns: {data: {status, video_url}}
```

### Google API
```
Base URL: https://generativelanguage.googleapis.com/v1beta

IMAGE GENERATION (Gemini 2.5 Flash)
└─ POST   /models/gemini-2.5-flash-image-preview:predict?key={api_key}
          Generate image directly (no polling)
          Body: {instances: [{prompt, reference_images?}], parameters: {}}
          Returns: {predictions: [{image_url}]}
```

---

## 🔑 Configuration Flow

```
Environment Variables (.env)
    │
    ├─ FREEPIK_API_KEY
    ├─ GOOGLE_API_KEY
    ├─ OPENAI_API_KEY
    └─ ANTHROPIC_API_KEY
    │
    ▼
Config Service (config_service.py)
    │
    ├─> Loads into: app_config
    │
    ▼
DEFAULT_PROVIDERS_CONFIG
    │
    ├─ 'freepik': {
    │     'models': {
    │        'freepik-gemini-2-5-flash': {'type': 'image'},
    │        'freepik-wan-v2-2-720p': {'type': 'video'},
    │        'freepik-wan-v2-2-580p': {'type': 'video'},
    │        'freepik-wan-v2-2-480p': {'type': 'video'},
    │     },
    │     'url': 'https://api.freepik.com',
    │     'api_key': env.FREEPIK_API_KEY
    │   }
    │
    ├─ 'google': {
    │     'models': {
    │        'gemini-2.5-flash-image-preview': {'type': 'image'},
    │     },
    │     'url': 'https://generativelanguage.googleapis.com/v1beta',
    │     'api_key': env.GOOGLE_API_KEY
    │   }
    │
    ├─ 'openai': {
    │     'models': {
    │        'gpt-5-2025-08-07': {'type': 'text'},
    │        'gpt-4.1': {'type': 'text'},
    │     }
    │   }
    │
    └─ 'anthropic': {
          'models': {
             'claude-sonnet-4.5': {'type': 'text'},
          }
       }
    │
    ▼
Tool Service (tool_service.py)
    │
    ├─> Reads: config_service.app_config
    ├─> Filters: Providers with API keys
    └─> Registers: Tools for those providers
    │
    ▼
API Endpoints
    │
    ├─ GET /api/v1/list_models
    │   Returns: All text models from config
    │
    └─ GET /api/v1/list_tools
        Returns: All registered tools
    │
    ▼
Frontend
    │
    ├─> Models Dropdown (auto-populated)
    └─> Tools Selector (auto-populated)
```

---

## 🧪 Testing Strategy

```
Unit Tests
    │
    ├─ Service Layer
    │   ├─ test_freepik_gemini_service.py
    │   │   ├─ test_create_task()
    │   │   ├─ test_get_task_status()
    │   │   ├─ test_poll_for_completion()
    │   │   └─ test_generate_image()
    │   │
    │   ├─ test_freepik_wan_service.py
    │   │   ├─ test_create_video_task()
    │   │   ├─ test_all_resolutions()
    │   │   └─ test_generate_video()
    │   │
    │   └─ test_google_gemini_service.py
    │       ├─ test_generate_image_gemini()
    │       └─ test_with_reference_images()
    │
    ▼
Integration Tests
    │
    ├─ Provider Layer
    │   ├─ test_gemini_provider.py
    │   │   ├─ test_freepik_route()
    │   │   └─ test_google_route()
    │   │
    │   └─ test_freepik_video_provider.py
    │       └─ test_wan_generation()
    │
    ▼
End-to-End Tests
    │
    ├─ Tool Layer
    │   ├─ test_image_tools.py
    │   │   ├─ test_gemini_freepik_tool()
    │   │   └─ test_gemini_google_tool()
    │   │
    │   └─ test_video_tools.py
    │       ├─ test_wan_720p_tool()
    │       ├─ test_wan_580p_tool()
    │       └─ test_wan_480p_tool()
    │
    ▼
API Tests
    │
    └─ Test via Chat API
        ├─ curl POST /api/v1/chat
        ├─ Verify tool selection
        ├─ Verify generation
        └─ Verify canvas update
```

---

## 🎯 Success Metrics

### Developer Experience
```
Before Implementation:
├─ Text Models: 5
├─ Image Tools: 7
├─ Video Tools: 7
└─ Total: 19

After Implementation:
├─ Text Models: 8 (+3)
├─ Image Tools: 9 (+2)
├─ Video Tools: 10 (+3)
└─ Total: 27 (+8)

New Capabilities:
├─ ✅ Gemini image generation (2 API options)
├─ ✅ Image-to-video with Wan v2.2 (3 resolutions)
└─ ✅ Latest GPT and Claude models
```

### User Experience
```
Frontend Updates (Automatic):
├─ Models dropdown: +3 models
├─ Tools selector: +5 tools
└─ No code changes needed!

Workflow Examples:
├─ "Generate with Gemini" → Auto-selects provider
├─ "Animate this image in 720p" → Wan v2.2
└─ "Use Claude 4.5" → Latest Anthropic model
```

---

## 📈 Performance Considerations

### API Call Patterns
```
Synchronous (Google):
Request → API → Response (direct)
⏱️ ~5-30 seconds

Asynchronous (Freepik):
Request → Create Task → Poll Status → Get Result
⏱️ ~10-60 seconds (includes polling)
```

### Optimization Strategies
```
1. Polling Interval
   ├─ Start: 2s
   ├─ Max: 150 attempts
   └─ Total timeout: 5 minutes

2. Concurrent Requests
   ├─ Use asyncio for parallelism
   └─ Multiple tools can run simultaneously

3. Caching
   ├─ Cache model/tool lists
   └─ Cache config between requests

4. Error Recovery
   ├─ Retry with exponential backoff
   └─ Fallback to alternative providers
```

---

## 🔒 Security Considerations

```
API Keys
├─ Stored in: Environment variables
├─ Never logged or exposed
└─ Validated before use

User Input
├─ Sanitized: Prompts, file paths
├─ Validated: File types, sizes
└─ Rate-limited: Per-user quotas

External APIs
├─ HTTPS only
├─ SSL certificate validation
└─ Timeout limits enforced
```

---

This architecture follows the **Separation of Concerns** principle:
- **Services** handle API communication
- **Providers** handle business logic
- **Tools** handle user interaction
- **Core** handles orchestration

All new models integrate seamlessly with existing patterns! 🎉

