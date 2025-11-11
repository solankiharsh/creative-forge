-- Add missing columns to user_templates table
-- Run this AFTER running 01_minimal_schema.sql if you already have the table

-- Add messages and canvas_data columns if they don't exist
ALTER TABLE user_templates 
ADD COLUMN IF NOT EXISTS messages TEXT,
ADD COLUMN IF NOT EXISTS canvas_data TEXT;

-- Add category, tags, is_public, usage_count if they don't exist (for existing deployments)
ALTER TABLE user_templates 
ADD COLUMN IF NOT EXISTS category TEXT,
ADD COLUMN IF NOT EXISTS tags JSONB DEFAULT '[]',
ADD COLUMN IF NOT EXISTS is_public BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS usage_count INTEGER DEFAULT 0;

-- Add comment for documentation
COMMENT ON COLUMN user_templates.messages IS 'Chat messages associated with template (JSON array)';
COMMENT ON COLUMN user_templates.canvas_data IS 'Template configuration, workflow, and metadata (JSON object)';
COMMENT ON COLUMN user_templates.category IS 'Template category for filtering';
COMMENT ON COLUMN user_templates.tags IS 'Template tags for search and filtering';

