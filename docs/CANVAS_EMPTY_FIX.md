# Canvas Empty Data Fix

## Problem

After Supabase integration, canvases were loading empty because:

1. New canvases were created without initializing the `data` column
2. The `data` column was being set to `NULL` in the database
3. When retrieved, the API returned `{ data: {} }` (empty object) instead of proper Excalidraw structure
4. Excalidraw requires `{ elements: [], appState: {}, files: {} }` structure to render properly

## Console Logs Showing Issue

```
👇initialData {}
[[Prototype]]: Object
```

This showed that `initialData` was an empty object instead of having the required Excalidraw structure.

## Root Cause

In `db_service_supabase.py` and `db_service_sqlite.py`:

1. **`create_canvas` method**: Was not setting the `data` column when creating new canvases
   ```python
   # OLD - missing data column
   INSERT INTO canvases (id, name, is_public, share_id, cover_image, share_settings, metadata)
   VALUES ($1, $2, FALSE, NULL, '', '{}', $3::jsonb)
   ```

2. **`get_canvas_data` method**: Was returning `{}` for NULL data instead of proper structure
   ```python
   # OLD - returns empty object
   return {
       'data': data or {},  # This becomes {} when data is NULL
       ...
   }
   ```

## Solution

### 1. Fixed `create_canvas` Method

Both database services now initialize new canvases with proper Excalidraw data:

```python
# Initialize with empty Excalidraw data structure
initial_data = json.dumps({
    "elements": [],
    "appState": {},
    "files": {}
})

# Include data in INSERT
INSERT INTO canvases (id, name, data, is_public, share_id, cover_image, share_settings, metadata)
VALUES ($1, $2, $3::jsonb, FALSE, NULL, '', '{}', $4::jsonb)
```

### 2. Fixed `get_canvas_data` Method

Now ensures proper structure even for existing canvases with NULL data:

```python
# Ensure proper Excalidraw data structure
if not data or not isinstance(data, dict):
    data = {
        "elements": [],
        "appState": {},
        "files": {}
    }
else:
    # Ensure all required fields exist
    if "elements" not in data:
        data["elements"] = []
    if "appState" not in data:
        data["appState"] = {}
    if "files" not in data:
        data["files"] = {}
```

### 3. Fixed `get_shared_canvas` Method

Applied same fix to shared canvas retrieval.

## Files Modified

1. `server/services/db_service_supabase.py`
   - `create_canvas()` - Initialize with proper data structure
   - `get_canvas_data()` - Ensure proper structure on retrieval
   - `get_shared_canvas()` - Ensure proper structure for shared canvases

2. `server/services/db_service_sqlite.py`
   - `create_canvas()` - Initialize with proper data structure
   - `get_canvas_data()` - Ensure proper structure on retrieval

3. Created `server/scripts/fix_empty_canvas_data.py` - Utility to fix existing canvases

## How to Apply Fix

### For New Deployments

Just deploy the updated code. All new canvases will be created with proper data structure.

### For Existing Databases

The `get_canvas_data` fix will handle existing canvases automatically when they're loaded. However, to permanently fix the database, run the migration script:

```bash
cd /Users/harshsolanki/Developer/creative-forge-new/server
python scripts/fix_empty_canvas_data.py
```

This script will:
- Find all canvases with NULL or empty data
- Update them with proper Excalidraw structure
- Report how many canvases were fixed

## Testing

1. **Test new canvas creation**: Create a new canvas and verify it loads properly
2. **Test existing canvas**: Open an existing canvas and verify it shows the canvas editor
3. **Check console**: Should now see proper data structure instead of empty object:
   ```
   👇initialData { elements: [], appState: {}, files: {} }
   ```

## Impact

- ✅ New canvases will work immediately
- ✅ Existing canvases will work when loaded (get_canvas_data handles it)
- ✅ No data loss - just adds missing structure
- ✅ Backward compatible - doesn't break existing data
- ✅ Both SQLite and Supabase are fixed

## Notes

- The fix is defensive and ensures proper structure at both write and read time
- Existing canvas content (elements, files) is preserved
- Empty canvases will now have the correct empty structure instead of NULL

