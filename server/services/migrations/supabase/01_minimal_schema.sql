-- Minimal PostgreSQL Schema for Creative Forge
-- Only includes tables that are actually used in the application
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

INSERT INTO db_version (version) VALUES (9)
ON CONFLICT (version) DO NOTHING;

-- ============================================================================
-- Core Tables: Canvases and Chat
-- ============================================================================

-- Canvases table (main canvas storage)
CREATE TABLE IF NOT EXISTS canvases (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    thumbnail TEXT,
    data TEXT, -- Canvas state (Excalidraw data)
    is_public BOOLEAN DEFAULT FALSE,
    share_id TEXT UNIQUE,
    cover_image TEXT,
    share_settings JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_canvases_updated_at ON canvases(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_canvases_share_id ON canvases(share_id) WHERE share_id IS NOT NULL;

-- Chat sessions (associated with canvases)
CREATE TABLE IF NOT EXISTS chat_sessions (
    id TEXT PRIMARY KEY,
    canvas_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    title TEXT,
    model TEXT,
    provider TEXT,
    FOREIGN KEY (canvas_id) REFERENCES canvases(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_updated_at 
    ON chat_sessions(updated_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_canvas_id 
    ON chat_sessions(canvas_id);

-- Chat messages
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
-- ComfyUI Workflows
-- ============================================================================

CREATE TABLE IF NOT EXISTS comfy_workflows (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    api_json TEXT NOT NULL,
    inputs JSONB DEFAULT '{}',
    outputs JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================================
-- Templates System
-- ============================================================================

-- Template assets (files generated from templates)
CREATE TABLE IF NOT EXISTS template_assets (
    id TEXT PRIMARY KEY,
    template_id TEXT NOT NULL,
    template_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_type TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_template_assets_template_id 
    ON template_assets(template_id);
CREATE INDEX IF NOT EXISTS idx_template_assets_created_at 
    ON template_assets(created_at DESC);

-- User templates (saved by users)
CREATE TABLE IF NOT EXISTS user_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    thumbnail TEXT,
    canvas_id TEXT,
    session_id TEXT,
    messages TEXT, -- Chat messages associated with template
    canvas_data TEXT, -- Template configuration and workflow data (JSON)
    category TEXT,
    tags JSONB DEFAULT '[]',
    is_public BOOLEAN DEFAULT FALSE,
    usage_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_templates_created_at 
    ON user_templates(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_user_templates_category 
    ON user_templates(category);

-- ============================================================================
-- Triggers for updated_at
-- ============================================================================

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

CREATE TRIGGER update_canvases_updated_at 
    BEFORE UPDATE ON canvases 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_chat_sessions_updated_at 
    BEFORE UPDATE ON chat_sessions 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_chat_messages_updated_at 
    BEFORE UPDATE ON chat_messages 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_comfy_workflows_updated_at 
    BEFORE UPDATE ON comfy_workflows 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_templates_updated_at 
    BEFORE UPDATE ON user_templates 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- Row Level Security (REQUIRED for security)
-- ============================================================================
-- RLS protects data from unauthorized access via the anon key.
-- The backend uses service_role key which bypasses RLS.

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
-- Summary
-- ============================================================================

-- Tables Created:
-- 1. db_version - Version tracking
-- 2. canvases - Main canvas storage
-- 3. chat_sessions - Chat sessions
-- 4. chat_messages - Chat messages
-- 5. comfy_workflows - ComfyUI workflows
-- 6. template_assets - Template-generated assets
-- 7. user_templates - User-created templates

-- Total: 7 tables (minimal, only what's actually used!)
