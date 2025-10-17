# Supabase Storage Directory Structure

## 📁 Organized File Storage

To keep files organized and manageable, we use a directory structure in Supabase Storage:

```
images/  (bucket)
├── canvases/        # AI-generated and canvas images
│   ├── abc123.png
│   ├── def456.jpg
│   └── ...
│
├── templates/       # Template cover/thumbnail images
│   ├── marketing_campaign.jpg
│   ├── product_mockup.png
│   └── ...
│
├── avatars/         # User profile pictures
│   ├── user_123.jpg
│   └── ...
│
├── uploads/         # User-uploaded images (for chat, etc)
│   ├── upload_789.png
│   └── ...
│
└── temp/            # Temporary files (auto-cleanup after 24h)
    ├── temp_001.png
    └── ...
```

---

## 🎯 Directory Purposes

### **canvases/**
- **Purpose**: AI-generated images and canvas drawings
- **Used by**: Image generation tools, canvas exports
- **Retention**: Permanent
- **Public**: Yes
- **Cache**: 24 hours

### **templates/**
- **Purpose**: Template cover images and thumbnails
- **Used by**: Template system, marketplace
- **Retention**: Permanent
- **Public**: Yes
- **Cache**: 7 days (rarely change)

### **avatars/**
- **Purpose**: User profile pictures
- **Used by**: User accounts, comments, sharing
- **Retention**: Until user deletes account
- **Public**: Yes
- **Cache**: 24 hours

### **uploads/**
- **Purpose**: User-uploaded images for chat, annotations
- **Used by**: Chat system, reference images
- **Retention**: Permanent
- **Public**: Yes
- **Cache**: 24 hours

### **temp/**
- **Purpose**: Temporary processing files
- **Used by**: Image transformations, previews
- **Retention**: 24 hours (auto-cleanup)
- **Public**: No (private)
- **Cache**: 1 hour

---

## 💻 Usage in Code

### Uploading with Directory

```python
from services.storage_service import storage_service

# Upload to canvases directory
url = await storage_service.upload_file(
    file_path="abc123.png",
    file_data=image_bytes,
    content_type="image/png",
    directory="canvases"  # Automatically prefixes with "canvases/"
)
# Result: https://...supabase.co/storage/v1/object/public/images/canvases/abc123.png

# Upload template cover
url = await storage_service.upload_file(
    file_path="marketing_campaign.jpg",
    file_data=cover_bytes,
    content_type="image/jpeg",
    directory="templates"
)
# Result: https://...supabase.co/storage/v1/object/public/images/templates/marketing_campaign.jpg

# Manual path (full control)
url = await storage_service.upload_file(
    file_path="custom/path/file.png",
    file_data=data,
    content_type="image/png"
)
```

### Getting Full Path

```python
# Get full path with directory prefix
full_path = storage_service.get_full_path("abc123.png", "canvases")
# Returns: "canvases/abc123.png"

# Get public URL
url = storage_service.get_public_url("canvases/abc123.png")
# Returns: https://...supabase.co/storage/v1/object/public/images/canvases/abc123.png
```

---

## 🔧 Supabase Storage Policies

### Required Policies for Directory Structure

```sql
-- Allow public read for canvases
CREATE POLICY "Public read canvases"
ON storage.objects FOR SELECT
USING (bucket_id = 'images' AND (storage.foldername(name))[1] = 'canvases');

-- Allow public read for templates  
CREATE POLICY "Public read templates"
ON storage.objects FOR SELECT
USING (bucket_id = 'images' AND (storage.foldername(name))[1] = 'templates');

-- Allow public read for avatars
CREATE POLICY "Public read avatars"
ON storage.objects FOR SELECT
USING (bucket_id = 'images' AND (storage.foldername(name))[1] = 'avatars');

-- Allow public read for uploads
CREATE POLICY "Public read uploads"
ON storage.objects FOR SELECT
USING (bucket_id = 'images' AND (storage.foldername(name))[1] = 'uploads');

-- Temp files - private
CREATE POLICY "Private read temp"
ON storage.objects FOR SELECT
USING (bucket_id = 'images' AND (storage.foldername(name))[1] = 'temp' AND auth.uid() IS NOT NULL);

-- Allow anonymous uploads to all public directories
CREATE POLICY "Anonymous uploads"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'images' AND (storage.foldername(name))[1] IN ('canvases', 'templates', 'avatars', 'uploads'));

-- Allow authenticated uploads to temp
CREATE POLICY "Authenticated temp uploads"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'images' AND (storage.foldername(name))[1] = 'temp' AND auth.uid() IS NOT NULL);
```

---

## 🎨 Template Images

### Current Template Thumbnails

All templates should have proper cover images:

```python
DEMO_TEMPLATES = [
    {
        "id": "3d_generator",
        "thumbnail": "/api/file/3d_icon.png",  # Local fallback
        # Future: "thumbnail": storage_service.get_public_url("templates/3d_generator.jpg")
    },
    {
        "id": "marketing_campaign",
        "thumbnail": "/api/file/campaign-banner.png",  # Local fallback
        # Future: storage_service.get_public_url("templates/marketing_campaign.jpg")
    },
    # ... more templates
]
```

### Creating Template Covers

1. **Generate/Create Cover Image** (1200x675px recommended, 16:9 aspect ratio)
2. **Upload to Supabase Storage**:
   ```python
   url = await storage_service.upload_file(
       "marketing_campaign.jpg",
       cover_image_bytes,
       "image/jpeg",
       directory="templates"
   )
   ```
3. **Update Template Definition**:
   ```python
   "thumbnail": url  # Use Supabase URL
   ```

---

## 📊 Benefits of Directory Structure

### Organization
- ✅ Easy to find files by type
- ✅ Clear separation of concerns
- ✅ Better file management

### Performance
- ✅ Different cache policies per directory
- ✅ Faster cleanup of temp files
- ✅ Optimized CDN delivery

### Security
- ✅ Fine-grained access control
- ✅ Private temp files
- ✅ Public/private separation

### Scalability
- ✅ Better for large number of files
- ✅ Easier backup/restore by type
- ✅ Simpler analytics and monitoring

---

## 🔄 Migration Plan

### Phase 1: New Uploads (Immediate)
- ✅ All new uploads use directory structure
- ✅ Existing code updated to use `directory` parameter
- ✅ Old files continue to work (backward compatible)

### Phase 2: Template Images (Week 1)
- Create/generate template cover images
- Upload to `templates/` directory
- Update DEMO_TEMPLATES with new URLs

### Phase 3: Existing Files (Optional, Week 2+)
- Script to move existing files to appropriate directories
- Update database references
- Verify all URLs work

---

## 🧪 Testing

### Test Directory Structure

```bash
# Check if directories exist in Supabase Dashboard
# Go to: Storage → images bucket → Should see folders

# Test upload with directory
curl -X POST http://localhost:8080/api/upload_image \
  -F "file=@test.png"

# Check result URL - should include directory:
# https://...supabase.co/storage/v1/object/public/images/canvases/abc123.png
```

### Verify Organization

1. **Go to Supabase Dashboard** → Storage → images bucket
2. **Should see directories**: canvases/, templates/, avatars/, uploads/
3. **Click into each** → Files should be organized by type

---

## 📝 Code Changes Required

### Image Router (image_router.py)

```python
# Before
storage_url = await storage_service.upload_file(
    storage_file_path,
    file_data,
    content_type=mime_type
)

# After
storage_url = await storage_service.upload_file(
    file_id_with_extension,  # Just filename
    file_data,
    content_type=mime_type,
    directory="canvases"  # Add directory
)
```

### Template System

```python
# When saving template covers
cover_url = await storage_service.upload_file(
    f"{template_id}_cover.jpg",
    cover_image_data,
    "image/jpeg",
    directory="templates"
)
```

---

## 🎯 Best Practices

1. **Always specify directory** when uploading
2. **Use consistent naming**: `{id}.{ext}` for files
3. **Template covers**: Use template ID as filename
4. **User avatars**: Use user ID as filename
5. **Generated images**: Use nanoid for filename
6. **Cleanup temp files**: Run daily cleanup job

---

## 🔗 Related Files

- `server/services/storage_service.py` - Storage service with directory support
- `server/routers/image_router.py` - Image upload endpoint
- `server/routers/template_router.py` - Template management
- `docs/SUPABASE_STORAGE_MIGRATION_COMPLETE.md` - Main storage guide

---

*Last updated: October 17, 2025*

