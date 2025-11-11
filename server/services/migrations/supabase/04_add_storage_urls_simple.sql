-- Migration to add Supabase Storage URL fields to existing tables
-- This ensures media files persist across deployments

-- Add storage_url field to template_assets table
ALTER TABLE template_assets 
ADD COLUMN IF NOT EXISTS storage_url TEXT,
ADD COLUMN IF NOT EXISTS storage_bucket TEXT DEFAULT 'images',
ADD COLUMN IF NOT EXISTS storage_path TEXT;

-- Create index for efficient storage URL lookups
CREATE INDEX IF NOT EXISTS idx_template_assets_storage_url 
    ON template_assets(storage_url) WHERE storage_url IS NOT NULL;

-- Show current state
SELECT 
    COUNT(*) as total_records,
    COUNT(storage_url) as records_with_storage_url,
    COUNT(*) - COUNT(storage_url) as records_needing_migration
FROM template_assets;
