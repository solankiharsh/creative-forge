# Freepik Video Generation Integration

Complete guide to Freepik video generation APIs integrated into Creative Forge.

---

## 🎬 Overview

Creative Forge now supports **3 Freepik video generation models**:

1. **Kling v2.5 Pro** - Image-to-video with motion control
2. **Minimax Hailuo 02 768p** - Text/image-to-video with keyframes
3. **Minimax Hailuo 02 1080p** - High-quality text/image-to-video

All models use the same `FREEPIK_API_KEY` from your `.env` file.

---

## 📋 Models Comparison

| Feature | Kling v2.5 Pro | Minimax Hailuo 768p | Minimax Hailuo 1080p |
|---------|----------------|---------------------|----------------------|
| **Input** | Requires image | Optional images | Optional images |
| **Mode** | Image-to-video | Text OR Image-to-video | Text OR Image-to-video |
| **Duration** | 5 seconds | 6 seconds | 6 seconds |
| **Resolution** | High quality | 768p | 1080p (Full HD) |
| **Keyframes** | No | Yes (1-2 images) | Yes (1-2 images) |
| **Motion Control** | Prompt-based | Interpolation | Interpolation |
| **CFG Scale** | Yes (0.0-1.0) | No | No |
| **Negative Prompt** | Yes | No | No |
| **Prompt Optimizer** | No | Yes | Yes |
| **Best For** | Product demos, character animation | General video, storytelling | Professional content, marketing |

---

## 🚀 Quick Start

### 1. Configuration

Add your Freepik API key to `.env`:

```bash
FREEPIK_API_KEY=your_api_key_here
```

That's it! No other configuration needed.

### 2. Using via UI/Chat

Simply ask the agent to generate a video:

**Example prompts:**

- "Generate a video of this image with slow camera zoom using Freepik Kling"
- "Create a 6-second video showing clouds moving across the sky using Freepik Minimax"
- "Generate a 1080p video from this start image to this end image using Freepik"

The agent will automatically select the appropriate model based on your request.

---

## 🎨 Kling v2.5 Pro

### Overview

Kling v2.5 Pro animates a **static image** with motion and camera control.

### When to Use

- Product demonstrations
- Character/object animation
- Scene transitions
- Adding motion to still images
- Cinematic camera movements

### Requirements

- **MUST** have at least 1 input image
- Image can be local path or URL

### Parameters

```python
{
    "prompt": "Slow zoom in on the subject",  # Motion description
    "input_images": ["path/to/image.jpg"],     # Required
    "duration": 5,                              # Always 5 seconds
    "negative_prompt": "blur, distortion",     # Optional
    "cfg_scale": 0.5,                          # 0.0-1.0, default 0.5
    "camera_fixed": True                        # Camera movement control
}
```

### Example Use Cases

1. **Product Showcase**
   ```
   Prompt: "360-degree rotation around the product with soft lighting"
   ```

2. **Portrait Animation**
   ```
   Prompt: "Subtle head movement with natural breathing motion"
   ```

3. **Landscape Movement**
   ```
   Prompt: "Slow dolly forward through the scene"
   ```

---

## 🎭 Minimax Hailuo 02

### Overview

Minimax generates videos from **text prompts** or with **keyframe control** using 1-2 input images.

### When to Use

- Text-to-video generation
- Storytelling from scratch
- Keyframe-based animation
- Smooth transitions between scenes
- Marketing videos

### Modes

**Mode 1: Text-to-Video** (No input images)
```python
{
    "prompt": "A serene mountain landscape at sunset",
    "duration": 6,
    "prompt_optimizer": True
}
```

**Mode 2: Image-to-Video** (1 image - first frame)
```python
{
    "prompt": "Animate from this starting point",
    "input_images": ["start.jpg"],
    "duration": 6
}
```

**Mode 3: Keyframe Video** (2 images - start + end)
```python
{
    "prompt": "Smooth transition from start to end",
    "input_images": ["start.jpg", "end.jpg"],
    "duration": 6
}
```

### Resolution Options

**768p** - Good quality, faster generation
- Use for: Iterations, testing, social media
- Generation time: ~5-8 minutes

**1080p** - Full HD, best quality
- Use for: Final output, marketing, presentations
- Generation time: ~8-12 minutes

### Prompt Optimizer

**What it does:**
- Automatically enhances your prompt
- Adds details for better results
- Improves consistency

**Recommendation:** Always set to `True` unless you have a very specific, detailed prompt.

---

## 💻 Programmatic Usage

### Tool Names

```python
# Agent will use these tool IDs
"generate_video_by_freepik_kling_v2_5_pro"
"generate_video_by_freepik_minimax_hailuo_768p"
"generate_video_by_freepik_minimax_hailuo_1080p"
```

### Direct Service Usage

```python
from services.freepik_video_service import FreepikVideoService

service = FreepikVideoService()

# Kling v2.5 Pro
result = await service.generate_video_kling(
    image="path/to/image.jpg",
    prompt="Slowly zoom in with smooth motion",
    duration=5,
    cfg_scale=0.5
)

# Minimax Hailuo 02
result = await service.generate_video_minimax(
    prompt="A beautiful sunset over mountains",
    resolution="1080p",
    duration=6,
    prompt_optimizer=True
)
```

### Provider Usage

```python
from tools.video_providers.freepik_provider import FreepikVideoProvider

provider = FreepikVideoProvider()

# Generate video
video_path = await provider.generate(
    prompt="Your video description",
    model="freepik-minimax-hailuo-02-1080p",
    resolution="1080p",
    duration=6,
    input_images=None  # Or provide images
)
```

---

## 📊 API Details

### Endpoints

**Kling v2.5 Pro:**
```
POST /v1/ai/image-to-video/kling-v2-5-pro
GET  /v1/ai/image-to-video/kling-v2-5-pro/{task-id}
```

**Minimax Hailuo 02 768p:**
```
POST /v1/ai/image-to-video/minimax-hailuo-02-768p
GET  /v1/ai/image-to-video/minimax-hailuo-02-768p/{task-id}
```

**Minimax Hailuo 02 1080p:**
```
POST /v1/ai/image-to-video/minimax-hailuo-02-1080p
GET  /v1/ai/image-to-video/minimax-hailuo-02-1080p/{task-id}
```

### Task Flow

1. **Create Task** → Returns `task_id`
2. **Poll Status** → Check every 5 seconds
3. **Status Updates:**
   - `CREATED` → Task queued
   - `IN_PROGRESS` → Generating video
   - `COMPLETED` → Video ready (returns URLs)
   - `FAILED` → Error occurred

4. **Download Video** → Automatically downloaded to local storage

### Timeout

Default: **600 seconds** (10 minutes)

Most videos complete in 5-10 minutes. Adjust timeout if needed:

```python
result = await service.generate_video_minimax(
    prompt="...",
    timeout=900  # 15 minutes
)
```

---

## 🎯 Best Practices

### Prompt Writing

**Good Prompts:**
- Describe motion and action clearly
- Specify camera movement if desired
- Include lighting/atmosphere details
- Be specific about duration of actions

**Examples:**
```
✅ "Slow camera dolly through a forest with sunlight filtering through trees, peaceful atmosphere"
✅ "Product rotating 360 degrees on white background with soft shadows"
✅ "Character walking forward with confident stride, cinematic lighting"

❌ "Make a video"
❌ "Animate this"
❌ "Cool effects"
```

### Image Quality

- **Higher input quality = Better output**
- Recommended: 1024x1024 or larger
- Clear, well-lit images work best
- Avoid blurry or low-resolution inputs

### Model Selection

**Use Kling when:**
- You have a specific image to animate
- You want precise motion control
- You need negative prompts

**Use Minimax 768p when:**
- Iterating quickly
- Testing concepts
- Social media content
- Budget-conscious

**Use Minimax 1080p when:**
- Creating final output
- Professional presentations
- Marketing materials
- Highest quality needed

---

## 🐛 Troubleshooting

### "API key not configured"

**Solution:** Add `FREEPIK_API_KEY` to your `.env` file and restart the server.

### "Kling requires input image"

**Solution:** Kling v2.5 Pro cannot generate from text alone. Use Minimax instead or provide an input image.

### "Timeout after 600s"

**Solution:** Video generation can be slow. Either:
1. Increase timeout parameter
2. Wait longer for complex videos
3. Try 768p instead of 1080p

### "Invalid image format"

**Solution:** Ensure images are:
- Valid URLs or local file paths
- Common formats (JPG, PNG)
- Accessible and not corrupted

---

## 📈 Performance

### Generation Times (Approximate)

| Model | Typical Time | Max Time |
|-------|--------------|----------|
| Kling v2.5 Pro | 5-8 minutes | 12 minutes |
| Minimax 768p | 5-8 minutes | 10 minutes |
| Minimax 1080p | 8-12 minutes | 15 minutes |

*Times vary based on complexity and API load*

### Rate Limits

Check your Freepik API plan for rate limits. The integration includes:
- Automatic polling (doesn't count against limits)
- Single task per generation call
- Proper error handling for rate limit errors

---

## 🔐 Security

- API key loaded from environment variables (`.env`)
- Never commit API keys to git
- Keys stored in memory only
- No logging of API keys
- HTTPS for all API calls

---

## 📚 Additional Resources

- [Freepik API Documentation](https://api.freepik.com/docs)
- [Kling v2.5 Pro Docs](https://api.freepik.com/docs/kling)
- [Minimax Hailuo Docs](https://api.freepik.com/docs/minimax-hailuo)
- Test Scripts: `/test_scripts/test_freepik_video_*.py`

---

## 🆘 Support

If you encounter issues:

1. Check this documentation
2. Run test scripts to verify configuration
3. Check server logs for error details
4. Verify API key is valid and has credits
5. Check Freepik API status

---

**Last Updated:** Phase 3 Integration (December 2024)

