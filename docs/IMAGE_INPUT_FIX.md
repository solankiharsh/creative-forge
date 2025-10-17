# Image Input Fix for Emo Noir Template

## Issue Summary
The "Emo Noir" template (and other templates with `supports_input_images: true`) was not using uploaded reference images correctly.

## Root Cause
The frontend was sending base64-encoded data URLs directly:
```javascript
input_images: inputImages  // Array of base64 data URLs like "data:image/png;base64,..."
```

But the backend's `process_input_image()` function was expecting file paths and trying to load them from disk:
```python
full_path = os.path.join(FILES_DIR, input_image)  # ❌ Tried to open "data:image/..." as a file!
```

## The Fix

### 1. Fixed `process_input_image()` to Handle Data URLs
**File**: `server/tools/utils/image_utils.py`

Added a check at the beginning to detect and pass through data URLs:
```python
# If it's already a data URL, return it as-is
if input_image.startswith('data:image/'):
    logger.info("Input image is already a data URL, using as-is")
    return input_image
```

### 2. Removed Long Base64 Logging
**File**: `server/tools/image_providers/gemini_provider.py`

Changed line 97 from:
```python
logger.info(f"📊 Input images preview: {[img[:50] + '...' if len(img) > 50 else img for img in input_images]}")
```

To:
```python
# Log image types without showing full base64 data
logger.info(f"📊 Input images: {[('data URL' if img.startswith('data:') else f'file: {img[:30]}...') for img in input_images]}")
```

This prevents the long base64 strings from cluttering the logs.

## Model Information

### Emo Noir Template Configuration
- **Model**: `gemini-2.5-flash-image-preview` (Gemini 2.5 Flash Image, "Nano Banana")
- **Image Support**: ✅ YES (supports up to 3 reference images)
- **Provider**: `gemini`

### How It Works Now
1. User uploads image(s) on template page → stored as base64 data URL in React state
2. User enters prompt → sent to backend as `{prompt: "...", input_images: ["data:image/..."]}`
3. Backend detects data URLs and passes them directly to Gemini provider
4. Gemini receives both the text prompt AND the reference image(s)
5. Generated image uses the reference image for facial features/style

## Testing

To verify the fix:

1. Go to the "Emo Noir" template page
2. Click the plus (+) button to upload a portrait photo
3. Enter a prompt like "confident gaze" or leave blank
4. Click generate

Expected result: The generated image should use the uploaded photo's facial features in a black-and-white emo noir style.

## Technical Notes

- The Gemini 2.5 Flash Image model expects images in this format:
  ```python
  {
      "mime_type": "image/jpeg",
      "data": "<base64_string>"
  }
  ```
- The prompt template explicitly instructs the model: "use the image with accurate face 100%"
- Maximum 3 reference images are supported (Gemini API limit)

## Files Changed
1. `server/tools/utils/image_utils.py` - Added data URL detection
2. `server/tools/image_providers/gemini_provider.py` - Fixed logging to prevent base64 spam

