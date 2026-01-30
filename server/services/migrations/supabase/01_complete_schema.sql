-- Complete PostgreSQL Schema for Creative Forge
-- This combines all migrations (v1-v9) into a single schema
-- Run this in Supabase SQL Editor

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- Database Version Tracking
-- ============================================================================

CREATE TABLE IF NOT EXISTS db_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Insert current version
INSERT INTO db_version (version) VALUES (9)
ON CONFLICT (version) DO NOTHING;

-- ============================================================================
-- V1: Initial Schema - Chat Sessions and Messages
-- ============================================================================

CREATE TABLE IF NOT EXISTS chat_sessions (
    id TEXT PRIMARY KEY,
    canvas_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    title TEXT,
    model TEXT,
    provider TEXT
);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_updated_at 
    ON chat_sessions(updated_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id_id 
    ON chat_messages(session_id, id);

-- ============================================================================
-- V2: Canvases
-- ============================================================================

CREATE TABLE IF NOT EXISTS canvases (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    data TEXT,
    description TEXT DEFAULT '',
    thumbnail TEXT DEFAULT '',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_canvases_updated_at 
    ON canvases(updated_at DESC, id DESC);

-- Add foreign key to chat_sessions
ALTER TABLE chat_sessions 
    ADD CONSTRAINT fk_chat_sessions_canvas 
    FOREIGN KEY (canvas_id) REFERENCES canvases(id) ON DELETE SET NULL;

-- Create default canvas
INSERT INTO canvases (id, name, description, created_at, updated_at)
VALUES ('default', 'Default Canvas', 'Default workspace', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

-- ============================================================================
-- V3: ComfyUI Workflows
-- ============================================================================

CREATE TABLE IF NOT EXISTS comfy_workflows (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    workflow_data TEXT NOT NULL,
    thumbnail TEXT DEFAULT '',
    description TEXT DEFAULT '',
    category TEXT DEFAULT 'custom',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_comfy_workflows_category 
    ON comfy_workflows(category, updated_at DESC);

-- ============================================================================
-- V4: Canvas Sharing
-- ============================================================================

ALTER TABLE canvases ADD COLUMN IF NOT EXISTS is_public BOOLEAN DEFAULT FALSE;
ALTER TABLE canvases ADD COLUMN IF NOT EXISTS share_id TEXT UNIQUE;
ALTER TABLE canvases ADD COLUMN IF NOT EXISTS cover_image TEXT DEFAULT '';
ALTER TABLE canvases ADD COLUMN IF NOT EXISTS share_settings JSONB DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS idx_canvases_share_id 
    ON canvases(share_id) WHERE share_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_canvases_is_public 
    ON canvases(is_public, updated_at DESC) WHERE is_public = TRUE;

-- ============================================================================
-- V5: Custom GPTs
-- ============================================================================

CREATE TABLE IF NOT EXISTS custom_gpts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    instructions TEXT NOT NULL,
    model TEXT DEFAULT 'gpt-4o',
    provider TEXT DEFAULT 'openai',
    tools JSONB DEFAULT '[]'::jsonb,
    thumbnail TEXT DEFAULT '',
    is_public BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_custom_gpts_is_public 
    ON custom_gpts(is_public, updated_at DESC);

-- ============================================================================
-- V6: Ad Generation
-- ============================================================================

CREATE TABLE IF NOT EXISTS ad_generations (
    id TEXT PRIMARY KEY,
    campaign_name TEXT,
    platform TEXT,
    ad_format TEXT,
    target_audience TEXT,
    generated_content JSONB,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ad_generations_status 
    ON ad_generations(status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ad_generations_platform 
    ON ad_generations(platform, created_at DESC);

-- ============================================================================
-- V7: Template Assets
-- ============================================================================

CREATE TABLE IF NOT EXISTS template_assets (
    id TEXT PRIMARY KEY,
    template_id TEXT NOT NULL,
    template_name TEXT,
    canvas_id TEXT,
    session_id TEXT,
    file_path TEXT NOT NULL,
    file_type TEXT DEFAULT 'image',
    thumbnail_path TEXT,
    original_prompt TEXT,
    final_prompt TEXT,
    model TEXT,
    provider TEXT,
    width INTEGER,
    height INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_template_assets_template_id 
    ON template_assets(template_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_template_assets_canvas_id 
    ON template_assets(canvas_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_template_assets_created_at 
    ON template_assets(created_at DESC);

-- ============================================================================
-- V8: Canvas Metadata
-- ============================================================================

ALTER TABLE canvases ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS idx_canvases_metadata 
    ON canvases USING GIN (metadata);

-- ============================================================================
-- V9: User Templates
-- ============================================================================

CREATE TABLE IF NOT EXISTS user_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    thumbnail TEXT,
    canvas_id TEXT,
    session_id TEXT,
    messages TEXT,
    canvas_data TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_templates_created_at 
    ON user_templates(created_at DESC);

-- ============================================================================
-- Helpful Views (Optional)
-- ============================================================================

-- View for recent activity
CREATE OR REPLACE VIEW recent_activity AS
SELECT 
    'canvas' as type,
    id,
    name as title,
    created_at,
    updated_at
FROM canvases
UNION ALL
SELECT 
    'template' as type,
    id,
    name as title,
    created_at,
    updated_at
FROM user_templates
ORDER BY updated_at DESC
LIMIT 100;

-- ============================================================================
-- Row Level Security (RLS) Setup
-- ============================================================================
-- RLS is REQUIRED for security. The backend uses service_role key which
-- bypasses RLS, while anonymous access is restricted.

-- Enable RLS on all tables
ALTER TABLE db_version ENABLE ROW LEVEL SECURITY;
ALTER TABLE canvases ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE comfy_workflows ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_assets ENABLE ROW LEVEL SECURITY;

-- RLS Policies
-- NOTE: service_role bypasses RLS by design, so no explicit policies needed for backend.
-- We define policies for anon access: allow for public features, deny for private tables.

-- Public read access to shared canvases (for share feature)
CREATE POLICY "Public read access to shared canvases"
ON canvases FOR SELECT TO anon
USING (is_public = true AND share_id IS NOT NULL);

-- Public read access to public templates (for template gallery)
CREATE POLICY "Public read access to public templates"
ON user_templates FOR SELECT TO anon
USING (is_public = true);

-- Deny anonymous access to private tables (satisfies rls_enabled_no_policy linter)
CREATE POLICY "Deny anonymous access to chat_messages"
ON chat_messages FOR SELECT TO anon USING (false);

CREATE POLICY "Deny anonymous access to chat_sessions"
ON chat_sessions FOR SELECT TO anon USING (false);

CREATE POLICY "Deny anonymous access to comfy_workflows"
ON comfy_workflows FOR SELECT TO anon USING (false);

CREATE POLICY "Deny anonymous access to db_version"
ON db_version FOR SELECT TO anon USING (false);

CREATE POLICY "Deny anonymous access to template_assets"
ON template_assets FOR SELECT TO anon USING (false);

-- ============================================================================
-- Triggers for updated_at
-- ============================================================================

-- Create a function to update updated_at timestamp
-- SECURITY: Set search_path to prevent search_path injection attacks
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- Apply trigger to all tables with updated_at
CREATE TRIGGER update_canvases_updated_at
    BEFORE UPDATE ON canvases
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_chat_sessions_updated_at
    BEFORE UPDATE ON chat_sessions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_custom_gpts_updated_at
    BEFORE UPDATE ON custom_gpts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_template_assets_updated_at
    BEFORE UPDATE ON template_assets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_templates_updated_at
    BEFORE UPDATE ON user_templates
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- Verification Query
-- ============================================================================

-- Run this to verify all tables are created
SELECT 
    schemaname,
    tablename,
    tableowner
FROM pg_catalog.pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;

