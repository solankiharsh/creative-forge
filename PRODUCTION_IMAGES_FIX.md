# Production Images and Chat Fix

## Issues Reported

### 1. Template Images Not Loading (404 Errors)
All template thumbnails and gallery images returning 404 errors from `/api/file/` endpoints in production.

### 2. Chat Messages Not Displaying
Chat interface not showing previous messages when sessions are loaded.

### 3. Chat Streaming Not Working
Real-time streaming of chat responses not functioning properly.

## Root Cause Analysis

### Image 404 Errors
**Problem**: Old images were generated before Supabase Storage migration and only exist as filenames in the database. These files:
- Don't exist in Supabase Storage (generated pre-migration)
- Don't exist on production server (ephemeral Docker storage was lost when EFS was reverted)
- Backend was falling back to `/api/file/` URLs, which don't work in production

**Impact**: Templates page showing broken image icons, gallery images not loading.

### Chat Issues
**Potential Causes**:
1. **Session Management**: Sessions may not be properly created/associated with canvas
2. **Message Parsing**: Messages stored in database might not be properly formatted
3. **Streaming**: WebSocket connection issues or StreamProcessor not working correctly

## Fixes Applied

### 1. Template URL Generation (`template_router.py`)

#### `list_templates` endpoint
**Before**:
```python
try:
    thumbnail_url = await storage_service.get_public_url(filename, directory='canvases')
except:
    # Fallback to local URL
    thumbnail_url = f'/api/file/{filename}'
```

**After**:
```python
try:
    thumbnail_url = await storage_service.get_public_url(filename, directory='canvases')
    template['thumbnail'] = thumbnail_url
except Exception as e:
    print(f"⚠️  Could not get Supabase URL for '{template['name']}': {e}")
    # Leave thumbnail as None if not in Supabase Storage
```

**Result**: Templates without Supabase Storage images will show no thumbnail instead of broken 404 links.

#### `get_template_gallery` endpoint
**Before**:
```python
try:
    supabase_url = await storage_service.get_public_url(filename, directory='canvases')
    asset['url'] = supabase_url
except:
    # Fallback to local /api/file/ endpoint
    asset['url'] = f'/api/file/{filename}'
```

**After**:
```python
try:
    supabase_url = await storage_service.get_public_url(filename, directory='canvases')
    asset['url'] = supabase_url
    asset['storage_url'] = supabase_url
except Exception as e:
    # If not in Supabase Storage, set to None
    print(f"⚠️  File not in Supabase Storage: {filename}")
    asset['url'] = None
    asset['storage_url'] = None
```

**Result**: Gallery items without Supabase Storage images will show as unavailable instead of broken 404 links.

### 2. Image Upload Verification

Confirmed that new images ARE being uploaded to Supabase Storage:
- ✅ `gemini_provider.py` uploads to Supabase after generation (line 273)
- ✅ `image_router.py` uploads user images to Supabase (Supabase Storage integration)

## Expected Behavior After Fix

### Templates Page
- Templates with Supabase Storage images: ✅ Display correctly
- Templates without Supabase Storage images: ⚠️ Show placeholder/no image
- New templates generated: ✅ Will have images stored in Supabase Storage

### Gallery Page
- Assets in Supabase Storage: ✅ Display correctly
- Old assets (pre-migration): ⚠️ Will not display (need to be regenerated)

### Chat
- New chats: ✅ Should work with streaming
- Existing chats: Need investigation if messages still don't appear

## Testing Instructions

### 1. Test Template Images
```bash
# Check if templates load (should show 9 templates, some may have no image)
curl https://creative-forge-dev.deriv.ai/api/templates/list_templates
```

### 2. Generate New Template Image
1. Go to a template page (e.g., "3D Generator")
2. Enter a prompt and click Generate
3. Check that the image appears immediately
4. Verify the image URL starts with Supabase Storage URL

### 3. Test Chat
1. Open a canvas
2. Start a new chat session
3. Send a message
4. Verify:
   - Message appears in chat
   - Response streams back
   - Messages persist on page reload

## Migration Path for Old Images

### Option 1: Regenerate (Recommended)
Let users regenerate their favorite templates. Old gallery items will naturally be replaced over time.

### Option 2: Migration Script
Create a script to:
1. Fetch all template_assets from database
2. Check if file exists in Supabase Storage
3. If not, mark as "unavailable" or delete record

### Option 3: Display Notice
Show a notice in the gallery: "Some older images may not be available. Generate new ones to replace them!"

## Files Changed
1. `server/routers/template_router.py` - Fixed URL generation for templates and gallery
2. Verified: `server/tools/image_providers/gemini_provider.py` - Already uploads to Supabase
3. Verified: `server/routers/image_router.py` - Already uploads to Supabase

## Next Steps

1. **Deploy these changes** to production
2. **Monitor logs** for Supabase Storage errors
3. **Test chat functionality** - if still broken, investigate:
   - Session creation in `chat_service.py`
   - Message storage in `db_service_supabase.py`
   - Streaming in `StreamProcessor.py`
4. **Consider cleanup script** to remove database records for images that don't exist in Supabase Storage

## Environment Variables to Verify

Make sure these are set in production:
```bash
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
SUPABASE_STORAGE_BUCKET=images
```

## Supabase Storage Structure
```
images/
├── canvases/          # Generated images from templates
│   ├── abc123.png
│   ├── def456.jpg
│   └── ...
├── templates/         # Template cover images
├── uploads/           # User-uploaded reference images
└── temp/             # Temporary files
```

