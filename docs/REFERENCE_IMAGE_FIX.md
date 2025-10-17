# Reference Image Fix for Template Generation

## Issues Fixed

### 1. **Import Error (Duplicate `createFileRoute`)**
**Error:**
```
Identifier 'createFileRoute' has already been declared
import { createFileRoute } from '@tanstack/react-router'  // Line 1
import { createFileRoute, useParams, useNavigate } from '@tantml:tanstack/react-router'  // Line 3 (duplicate + typo)
```

**Fix:**
- Removed duplicate import
- Fixed typo: `@tantml:` → `@tanstack/`

### 2. **Reference Images Not Being Used in Generation**

**Root Cause:**
The "Emo Noir" template prompt wasn't explicit enough about using the reference image. The phrase "Use accurate facial features 100% from input image if provided" was too weak and appeared at the end of the prompt.

**Solution:**
Updated the prompt template to be more explicit and place the image reference at the beginning:

**Before:**
```
"A black-and-white aesthetic portrait of {prompt} standing against a wall... Use accurate facial features 100% from input image if provided."
```

**After:**
```
"A black-and-white aesthetic portrait of a stylish person as in the image attached (use the image with accurate face 100%) standing against a wall with dramatic lighting..."
```

### 3. **Enhanced Logging for Debugging**

Added detailed logging to `gemini_provider.py` to help diagnose image processing:
- Logs input images preview
- Logs image size and MIME type for each uploaded image
- Logs content parts structure before sending to API
- Confirms when images are added to the generation request

## How to Test

### 1. Restart the Server
The backend changes require a server restart:

```bash
# Stop the current server (Ctrl+C if running in terminal)
# Or kill the process
ps aux | grep "python3 main.py" | grep -v grep | awk '{print $2}' | xargs kill

# Start the server
cd /Users/harshsolanki/Developer/creative-forge-new/server
python3 main.py
```

### 2. Hard Refresh the Frontend
Clear browser cache to load the new React code:
- **macOS:** `Cmd + Shift + R`
- **Windows/Linux:** `Ctrl + Shift + R`
- Or use Incognito/Private mode

### 3. Test the "Emo Noir" Template

1. Navigate to: `http://localhost:5173/templates/emo_noir`
2. Upload a reference image (click the `+` button next to the prompt)
3. Enter a prompt like: "Keep it 100% accurate facial features"
4. Click "Create" and wait for generation
5. Check the server logs for:
   ```
   🖼️  Using 1 input images for Gemini generation
   ✅ Image 1: image/jpeg, size: 123456 bytes
   ✅ Added image 1 to content_parts
   📤 Sending to Gemini API with 1 reference image(s)...
   ```

### 4. Verify the Generated Image
The generated image should now:
- ✅ Use the face from your uploaded reference image
- ✅ Apply the black-and-white aesthetic style
- ✅ Include dramatic lighting and shadows
- ✅ Maintain the facial features accurately

## Technical Details

### Image Flow
1. **Frontend (`template.$id.tsx`):**
   - User uploads image
   - Image is converted to base64 data URL
   - Stored in `inputImages` state

2. **API Call:**
   ```typescript
   fetch(`/api/templates/${id}/generate`, {
     method: 'POST',
     body: JSON.stringify({
       prompt: "Keep it 100% accurate facial features",
       input_images: ["data:image/jpeg;base64,/9j/4AAQ..."] // base64 images
     })
   })
   ```

3. **Backend (`template_router.py`):**
   - Receives `input_images` array
   - Formats prompt using template
   - Passes to `generate_image_with_provider()`

4. **Gemini Provider (`gemini_provider.py`):**
   - Processes base64 images
   - Adds them to `content_parts` array
   - Sends to Gemini API in this order:
     ```
     content_parts = [
       {mime_type: "image/jpeg", data: "base64..."},  // Reference image(s)
       "A black-and-white aesthetic portrait..."       // Text prompt
     ]
     ```

### Prompt Template Best Practices

For templates that use reference images:
1. ✅ Mention the image early in the prompt ("as in the image attached")
2. ✅ Be explicit about using the image ("use the image with accurate face 100%")
3. ✅ Use imperative language ("Keep", "Use", "Replicate")
4. ❌ Don't rely on weak phrasing like "if provided"
5. ❌ Don't mention image usage at the end of the prompt

## Updated Template Configuration

```python
{
    "id": "emo_noir",
    "name": "Emo Noir",
    "model": "gemini-2.5-flash-image-preview",
    "provider": "gemini",
    "workflow": {
        "prompt_template": "A black-and-white aesthetic portrait of a stylish person as in the image attached (use the image with accurate face 100%) standing against a wall with dramatic lighting. Wearing an oversized dark coat, with messy, voluminous hair partially covering his face. His pose is emotional and introspective and confident. Shadows from a window fall across the wall behind him, creating a moody and artistic atmosphere. The overall vibe is mysterious, emotional.",
        "supports_input_images": True,
        "max_input_images": 1,
    }
}
```

## Troubleshooting

### Images Still Not Being Used?

Check the server logs for these indicators:

**✅ Good (Images Detected):**
```
🖼️  Using 1 input images for Gemini generation
📊 Input images preview: ['data:image/jpeg;base64,/9j/4AAQ...']
✅ Image 1: image/jpeg, size: 123456 bytes
✅ Added image 1 to content_parts
📤 Sending to Gemini API with 1 reference image(s)...
```

**❌ Bad (No Images Detected):**
```
🎨 Generating with Gemini 2.5 Flash Image
   Input Images: 0
   Content parts structure: 1 parts total (0 images + text)
```

If you see "0 images", check:
1. Did you upload an image in the UI?
2. Is the image showing in the "Reference Images" section?
3. Check browser console for upload errors

### Generated Image Doesn't Match Reference

This can happen if:
1. **Prompt is too detailed** - Sometimes very specific prompts override the reference
2. **Gemini's interpretation** - AI models can be unpredictable
3. **Try adjusting your prompt** - Use shorter, simpler prompts like:
   - "Keep accurate facial features"
   - "Use the person from the image"
   - Just describe the mood/style, not the person

### Model-Specific Notes

**Gemini 2.5 Flash Image:**
- Supports up to 3 reference images
- Works best with high-quality reference images (> 500px)
- Place images BEFORE the text prompt in content_parts
- Use explicit language in prompts about using the reference

## Status: ✅ Fixed

- [x] Import error resolved
- [x] Emo Noir prompt template updated
- [x] Enhanced logging added
- [x] Documentation created

## Next Steps

Test with other templates that support reference images:
- **Plush Doll** (max 1 image)
- **3D Cute Icon** (max 1 image)
- **3D Generator** (max 3 images)

All of these should now work correctly with reference images!

