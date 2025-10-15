-- Migration: Add missing columns to template_assets table
-- Date: 2025-10-16
-- Description: Add columns for canvas_id, session_id, thumbnail_path, prompts, model info, and dimensions

-- Add new columns to template_assets
ALTER TABLE template_assets 
ADD COLUMN IF NOT EXISTS canvas_id TEXT,
ADD COLUMN IF NOT EXISTS session_id TEXT,
ADD COLUMN IF NOT EXISTS thumbnail_path TEXT,
ADD COLUMN IF NOT EXISTS original_prompt TEXT,
ADD COLUMN IF NOT EXISTS final_prompt TEXT,
ADD COLUMN IF NOT EXISTS model TEXT,
ADD COLUMN IF NOT EXISTS provider TEXT,
ADD COLUMN IF NOT EXISTS width INTEGER,
ADD COLUMN IF NOT EXISTS height INTEGER;

-- Add indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_template_assets_canvas_id 
    ON template_assets(canvas_id);
CREATE INDEX IF NOT EXISTS idx_template_assets_session_id 
    ON template_assets(session_id);

-- Update db_version
INSERT INTO db_version (version, description, applied_at)
VALUES (3, 'Add columns to template_assets table', NOW())
ON CONFLICT (version) DO NOTHING;

