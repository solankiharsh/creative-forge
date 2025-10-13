# Freepik Video Generation - Quick Start Guide

Get started with Freepik video generation in 5 minutes.

---

## ⚡ 1-Minute Setup

### Step 1: Add API Key

Add to `.env`:
```bash
FREEPIK_API_KEY=your_api_key_here
```

### Step 2: Restart Server

```bash
cd server
python main.py
```

### Step 3: Generate Your First Video

Open the chat interface and try:

```
Generate a video showing clouds moving across a blue sky using Freepik Minimax
```

Done! 🎉

---

## 🎬 Choose Your Model

### Kling v2.5 Pro - Animate Images

**Use when:** You have an image and want to add motion

**Example:**
```
Generate a video from this image with slow camera zoom using Freepik Kling
```

**Attach:** Your image file

**Result:** 5-second video with motion

---

### Minimax Hailuo 768p - Fast & Good

**Use when:** You want quick results or social media content

**Example:**
```
Create a 768p video of a serene mountain landscape at sunset using Freepik Minimax
```

**Result:** 6-second 768p video

---

### Minimax Hailuo 1080p - Best Quality

**Use when:** You need professional, high-quality output

**Example:**
```
Generate a 1080p video of a product showcase with professional lighting using Freepik Minimax 1080p
```

**Result:** 6-second Full HD video

---

## 💡 Quick Examples

### Example 1: Product Demo (Kling)

**Prompt:**
```
Generate a video from this product image showing 360-degree rotation with soft lighting
```

**Attach:** product.jpg

**Tool:** Kling v2.5 Pro

---

### Example 2: Nature Scene (Minimax Text-to-Video)

**Prompt:**
```
Create a video of a peaceful forest with sunlight filtering through trees and birds flying
```

**No image needed**

**Tool:** Minimax Hailuo 02 768p or 1080p

---

### Example 3: Transition Between Scenes (Minimax Keyframes)

**Prompt:**
```
Generate a smooth transition video from the first image to the second image
```

**Attach:** start.jpg, end.jpg

**Tool:** Minimax Hailuo 02 1080p

---

## 🔧 Common Settings

### For Kling v2.5 Pro:

```python
duration: 5 seconds (fixed)
cfg_scale: 0.5 (recommended)
camera_fixed: True (stable) or False (dynamic)
negative_prompt: "blur, distortion" (optional)
```

### For Minimax Hailuo:

```python
duration: 6 seconds (fixed)
resolution: "768p" or "1080p"
prompt_optimizer: True (recommended)
input_images: 0, 1, or 2 images
```

---

## ⏱️ Generation Time

- **Kling v2.5 Pro:** ~5-8 minutes
- **Minimax 768p:** ~5-8 minutes  
- **Minimax 1080p:** ~8-12 minutes

*Be patient! Quality video generation takes time.*

---

## ✅ Quick Checklist

- [ ] Added `FREEPIK_API_KEY` to `.env`
- [ ] Restarted server
- [ ] Tested with simple prompt
- [ ] Got video result
- [ ] Downloaded video

---

## 🐛 Quick Troubleshooting

**Problem:** "API key not configured"
**Fix:** Add `FREEPIK_API_KEY` to `.env` and restart

**Problem:** "Kling requires input image"
**Fix:** Use Minimax instead, or attach an image

**Problem:** "Taking too long"
**Fix:** Normal! Videos take 5-12 minutes to generate

---

## 📖 Need More?

- **Full Guide:** `/docs/FREEPIK_VIDEO_INTEGRATION.md`
- **Test Scripts:** `/test_scripts/test_freepik_video_*.py`
- **API Docs:** [api.freepik.com/docs](https://api.freepik.com/docs)

---

**Happy Video Generating!** 🎬✨

