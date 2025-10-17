# 🧪 Test Supabase Storage for Generated Images

## ✅ What Changed

Generated images now **automatically upload to Supabase Storage** after creation!

### Before:
- ❌ Images saved locally only
- ❌ Lost on server restart
- ❌ Not accessible from cloud

### After:
- ✅ Images auto-upload to Supabase
- ✅ Persist across deployments
- ✅ CDN-backed URLs
- ✅ Local backup still maintained

---

## 🚀 How to Test

### Step 1: Generate a New Image

1. **Go to Templates**: http://localhost:5174/templates
2. **Click "Plush Doll"** (or any template)
3. **Enter a prompt**: "person wearing red hoodie"
4. **Click "Generate"**
5. **Wait for generation** (~10 seconds)

### Step 2: Watch the Server Logs

You should see these logs in sequence:

```
✅ Image saved locally: R3lSJbr1W4.png (1024x1024)
✅ Uploaded to Supabase Storage: https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/images/canvases/R3lSJbr1W4.png
```

✅ **If you see BOTH lines** → Supabase Storage is working!

⚠️ **If you only see first line** → Using local storage (fallback)

### Step 3: Check the Image URL

1. **Right-click on the generated image**
2. **Select "Copy Image Address"**
3. **Check the URL**

**SUCCESS (Supabase):**
```
https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/images/canvases/R3lSJbr1W4.png
```

**FALLBACK (Local):**
```
http://localhost:57988/api/file/R3lSJbr1W4.png
```

### Step 4: Verify in Supabase Dashboard

1. **Go to**: https://supabase.com/dashboard
2. **Select your project**
3. **Click "Storage"** in sidebar
4. **Click "images" bucket**
5. **Open "canvases/" folder**
6. **You should see your generated image!**

---

## 🎯 Quick Test Script

Run this to generate an image via API:

```bash
# Generate test image
curl -X POST http://localhost:57988/api/templates/plush_doll/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "cute cartoon character"}' | jq '.'
```

**Check the response:**
```json
{
  "status": "success",
  "url": "https://...supabase.co/storage/.../canvases/abc123.png",
  "storage_url": "https://...supabase.co/storage/.../canvases/abc123.png",
  "local_url": "/api/file/abc123.png",
  "filename": "abc123.png"
}
```

✅ If `storage_url` contains `supabase.co` → **SUCCESS!**

---

## 🔍 Troubleshooting

### Issue: Still Using Local URLs

**Symptoms:**
- Server logs show: `⚠️ Supabase Storage upload failed (using local)`
- Image URLs are: `http://localhost:...`

**Solutions:**

#### 1. Check Supabase Credentials
```bash
# In your .env file, verify:
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbG...your-key
SUPABASE_STORAGE_BUCKET=images
```

#### 2. Check Bucket Exists
- Go to Supabase Dashboard → Storage
- Create bucket named `images`
- Make it **public**
- Create folder: `canvases/`

#### 3. Restart Server
```bash
# Kill old processes
pkill -f "uvicorn"

# Start fresh (use your normal start command)
npm run dev
```

#### 4. Test Connection
```bash
# Run diagnostic
bash check_supabase.sh
```

---

## 📊 Expected Behavior

| Action | Local Storage | Supabase Storage |
|--------|---------------|------------------|
| **Generate Image** | ✅ Saved | ✅ Auto-uploaded |
| **Image URL** | localhost:57988 | supabase.co CDN |
| **After Restart** | ✅ Persists | ✅ Persists |
| **In Gallery** | /api/file/ URL | Supabase URL |
| **Speed** | Local speed | CDN (fast) |

---

## ✅ Success Checklist

- [ ] Generated a new image via template
- [ ] Saw "Uploaded to Supabase Storage" in logs
- [ ] Image URL contains `supabase.co`
- [ ] Image visible in Supabase Dashboard
- [ ] Image loads fast from CDN
- [ ] Gallery shows Supabase URL

---

## 🎉 What This Means

**For You:**
- ✅ All new images automatically backed up to cloud
- ✅ Images persist across deployments
- ✅ Fast CDN delivery
- ✅ No manual upload needed

**For Users:**
- ✅ Faster image loading
- ✅ Images never disappear
- ✅ Works in production

---

## 🔧 Manual Test Commands

### Test Supabase Connection:
```bash
curl https://your-project.supabase.co/storage/v1/healthcheck
```

### Check Image Upload:
```bash
# Should return your image
curl https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/images/canvases/R3lSJbr1W4.png
```

### List Files in Bucket:
```bash
curl -H "apikey: YOUR_ANON_KEY" \
  -H "Authorization: Bearer YOUR_ANON_KEY" \
  https://your-project.supabase.co/storage/v1/object/list/images/canvases
```

---

## 📝 Next Steps

1. **Test with different templates** (3D Generator, Pixel Art, etc.)
2. **Check gallery** - all images should have Supabase URLs
3. **Deploy to production** - images will persist!

**All systems are ready! Generate an image and watch it auto-upload to Supabase! 🚀**

