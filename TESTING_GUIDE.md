# 🧪 Supabase Storage Testing Guide

## Complete End-to-End Test via Canvas

Follow these steps to verify images are being uploaded to Supabase Storage and retrieved from there.

---

## ✅ Pre-Test Checklist

1. **Server is running with NEW code** (restart if needed)
2. **Environment variables are set** in `.env`:
   - `VITE_SUPABASE_URL=https://skrdgouyngibtwxbpsmd.supabase.co`
   - `VITE_SUPABASE_ANON_KEY=eyJhbGc...` (your anon key)
3. **Supabase bucket exists**: `images` (public bucket)

---

## 🎯 Test 1: Server Initialization Check

### Open server terminal and restart:
```bash
cd /Users/harshsolanki/Developer/creative-forge-new/server
python main.py
```

### ✅ Look for this in server logs:
```
✅ Supabase Storage Service initialized: bucket=images
```

### ❌ If you see errors:

**Error: "VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY must be set"**
- Add to `.env` file

**Error: "Bucket 'images' not found"**
- Create bucket in Supabase Dashboard → Storage

**Error: Import error for storage_service**
- The new code isn't loaded, restart server

---

## 🎯 Test 2: Upload via Canvas AI Chat

### Step 1: Open your app
```
http://localhost:8080
```

### Step 2: Create/Open a canvas

### Step 3: Open chat and upload an image
- Click the image upload button (📎 or 🖼️)
- Or drag & drop an image into chat
- Select any image file

### Step 4: Check server logs immediately

**✅ Success looks like:**
```
INFO | routers.image_router | 🦄upload_image file: test.png
INFO | storage_service | ✅ Uploaded to Supabase Storage: https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/images/abc123.png
```

**⚠️ Fallback (Supabase failed):**
```
WARNING | routers.image_router | ⚠️ Supabase Storage upload failed (fallback to local): [error message]
```

**❌ Old code (no Supabase attempt):**
```
INFO | routers.image_router | 🦄upload_image file: test.png
# No Supabase Storage logs at all
```

---

## 🎯 Test 3: Verify Image URL

### In Browser DevTools:

1. **Open DevTools** (F12 or Cmd+Option+I)
2. **Go to Network tab**
3. **Upload an image** in chat
4. **Look for the upload response**

**✅ Supabase Storage working:**
```json
{
  "file_id": "abc123.png",
  "url": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/images/abc123.png",
  "storage_url": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/...",
  "local_url": "http://localhost:8080/api/file/abc123.png",
  "width": 1024,
  "height": 768
}
```

**❌ Only local storage:**
```json
{
  "file_id": "abc123.png",
  "url": "http://localhost:8080/api/file/abc123.png",
  "width": 1024,
  "height": 768
}
```

---

## 🎯 Test 4: Verify Image Display

### After uploading:

1. **Image should appear in chat preview**
2. **Right-click image → Open in new tab**
3. **Check the URL in address bar**

**✅ Supabase Storage:**
```
https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/images/abc123.png
```

**❌ Local storage only:**
```
http://localhost:8080/api/file/abc123.png
```

---

## 🎯 Test 5: Check Supabase Dashboard

### Verify file uploaded:

1. Go to: [Supabase Dashboard](https://supabase.com/dashboard/project/skrdgouyngibtwxbpsmd)
2. Click **Storage** in sidebar
3. Click **images** bucket
4. **Should see your uploaded file!**

**File details to check:**
- ✅ Filename matches the file_id (e.g., `abc123.png`)
- ✅ Size shows file size
- ✅ Created date is recent
- ✅ Can preview image in dashboard

---

## 🎯 Test 6: Image Retrieval & Caching

### Check browser caching:

1. **Upload an image and wait for it to display**
2. **Open DevTools → Network tab → Clear**
3. **Refresh the page** (F5)
4. **Find the image request in Network tab**

**✅ Proper caching:**
```
Status: 200 OK (from cache)
or
Status: 304 Not Modified

Cache-Control: public, max-age=86400, immutable
```

---

## 🎯 Test 7: Chat Message with Image

### Test the base64 fix:

1. **Upload image in chat**
2. **Send a message to AI** (e.g., "Describe this image")
3. **Check server logs**

**✅ Success - No base64 in storage:**
```
💾 Stored message without base64 (efficient storage)
🤖 Prepared N messages for AI with base64 images
```

4. **Check database** (optional):
```sql
SELECT length(message) as size_bytes 
FROM chat_messages 
ORDER BY created_at DESC 
LIMIT 5;

-- Should see small sizes (< 1KB per message)
```

---

## 🎯 Test 8: Generate Image with AI

### Test AI-generated images:

1. **In chat, ask AI to generate an image**
   - "Generate an image of a sunset"
2. **Wait for AI to generate**
3. **Check server logs for Supabase upload**
4. **Verify image appears on canvas**
5. **Check Supabase Dashboard** → Should see new file

---

## 📊 Quick Verification Checklist

After all tests, verify:

- [ ] Server logs show "✅ Uploaded to Supabase Storage"
- [ ] Image URLs start with `https://...supabase.co/storage/...`
- [ ] Images visible in Supabase Dashboard → Storage → images
- [ ] Images display correctly in canvas
- [ ] Images load from cache on refresh (304 status)
- [ ] Chat messages are small (no base64)
- [ ] AI can see and process uploaded images

---

## 🐛 Troubleshooting

### Problem: Server logs show "Supabase Storage upload failed"

**Check:**
1. Bucket exists: Supabase Dashboard → Storage → "images"
2. Bucket is public
3. Bucket policies allow uploads

**Fix - Add policies:**
```sql
-- In Supabase SQL Editor
CREATE POLICY "Public read access"
ON storage.objects FOR SELECT
USING (bucket_id = 'images');

CREATE POLICY "Anonymous uploads"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'images');
```

### Problem: No Supabase logs at all

**Cause:** Server running old code

**Fix:** 
1. Stop server (Ctrl+C)
2. Restart: `cd server && python main.py`
3. Check logs for "Supabase Storage Service initialized"

### Problem: Images not showing in Supabase Dashboard

**Possible causes:**
1. Uploads failing (check server logs)
2. Wrong bucket name (should be "images")
3. Looking at wrong project

**Verify:**
- Project URL matches: `skrdgouyngibtwxbpsmd`
- Bucket name is exactly: `images`
- Check "Storage" tab, not "Database"

### Problem: CORS errors in browser

**Cause:** Supabase bucket not configured for public access

**Fix:**
1. Supabase Dashboard → Storage → images bucket
2. Click **Settings** (gear icon)
3. Ensure "Public bucket" is **enabled**

---

## 📸 Expected Results

### Successful Flow:

```
1. User uploads image
   ↓
2. Server saves to local: /server/user_data/files/abc123.png
   ↓
3. Server uploads to Supabase Storage
   ↓
4. Returns Supabase URL: https://...supabase.co/storage/.../abc123.png
   ↓
5. Frontend uses Supabase URL (CDN-delivered)
   ↓
6. Image cached by browser for 24 hours
   ↓
7. Chat message stores only URL (not base64)
```

### Performance Metrics:

**Before (base64 in DB):**
- Message size: 5MB per image
- Chat load: 5-10 seconds

**After (Supabase Storage):**
- Message size: ~50 bytes per image
- Chat load: 100-200ms
- Images cached 24 hours

---

## 🎉 Success Indicators

You'll know everything is working when:

1. ✅ Server logs show Supabase uploads
2. ✅ Image URLs contain "supabase.co"
3. ✅ Files visible in Supabase Dashboard
4. ✅ Images load fast (cached)
5. ✅ Chat history loads fast
6. ✅ Database size is small

---

## 🔗 Useful Links

- **Supabase Dashboard**: https://supabase.com/dashboard/project/skrdgouyngibtwxbpsmd
- **Storage Bucket**: https://supabase.com/dashboard/project/skrdgouyngibtwxbpsmd/storage/buckets/images
- **Local App**: http://localhost:8080

---

**Happy Testing! 🚀**

If you encounter any issues, check the server logs first - they'll tell you exactly what's happening!

