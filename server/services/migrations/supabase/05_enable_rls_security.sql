-- ============================================================================
-- Migration: Enable Row Level Security (RLS) on All Tables
-- ============================================================================
-- This migration addresses Supabase linter security warnings:
-- - rls_disabled_in_public: Tables exposed without RLS protection
-- - sensitive_columns_exposed: Tables with session_id columns exposed
--
-- Security Model:
-- - All database operations go through the backend (service role key)
-- - Service role bypasses RLS, so backend operations continue to work
-- - Anonymous/public access is blocked to protect data
-- ============================================================================

-- ============================================================================
-- Step 1: Enable RLS on all public tables
-- ============================================================================

-- Core tables
ALTER TABLE public.db_version ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.canvases ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.comfy_workflows ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.template_assets ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- Step 2: Create policies for service role access
-- ============================================================================
-- The service role key bypasses RLS by default, but we create explicit
-- policies to document the intended access patterns and allow for future
-- authentication integration.

-- db_version: Read-only for version tracking
DROP POLICY IF EXISTS "Service role full access to db_version" ON public.db_version;
CREATE POLICY "Service role full access to db_version"
ON public.db_version
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- canvases: Full CRUD for backend operations
DROP POLICY IF EXISTS "Service role full access to canvases" ON public.canvases;
CREATE POLICY "Service role full access to canvases"
ON public.canvases
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- Allow public read access to shared canvases (for share feature)
DROP POLICY IF EXISTS "Public read access to shared canvases" ON public.canvases;
CREATE POLICY "Public read access to shared canvases"
ON public.canvases
FOR SELECT
TO anon
USING (is_public = true AND share_id IS NOT NULL);

-- chat_sessions: Full CRUD for backend operations
DROP POLICY IF EXISTS "Service role full access to chat_sessions" ON public.chat_sessions;
CREATE POLICY "Service role full access to chat_sessions"
ON public.chat_sessions
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- chat_messages: Full CRUD for backend operations (contains sensitive session_id)
DROP POLICY IF EXISTS "Service role full access to chat_messages" ON public.chat_messages;
CREATE POLICY "Service role full access to chat_messages"
ON public.chat_messages
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- comfy_workflows: Full CRUD for backend operations
DROP POLICY IF EXISTS "Service role full access to comfy_workflows" ON public.comfy_workflows;
CREATE POLICY "Service role full access to comfy_workflows"
ON public.comfy_workflows
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- user_templates: Full CRUD for backend operations (contains sensitive session_id)
DROP POLICY IF EXISTS "Service role full access to user_templates" ON public.user_templates;
CREATE POLICY "Service role full access to user_templates"
ON public.user_templates
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- Allow public read access to public templates (for template gallery)
DROP POLICY IF EXISTS "Public read access to public templates" ON public.user_templates;
CREATE POLICY "Public read access to public templates"
ON public.user_templates
FOR SELECT
TO anon
USING (is_public = true);

-- template_assets: Full CRUD for backend operations (contains sensitive session_id)
DROP POLICY IF EXISTS "Service role full access to template_assets" ON public.template_assets;
CREATE POLICY "Service role full access to template_assets"
ON public.template_assets
FOR ALL
TO authenticated, service_role
USING (true)
WITH CHECK (true);

-- ============================================================================
-- Step 3: Update database version
-- ============================================================================

INSERT INTO db_version (version) VALUES (10)
ON CONFLICT (version) DO NOTHING;

-- ============================================================================
-- Verification Query
-- ============================================================================
-- Run this to verify RLS is enabled on all tables:

SELECT 
    schemaname,
    tablename,
    rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;

-- Expected output: All tables should show rowsecurity = true

-- ============================================================================
-- Security Notes
-- ============================================================================
--
-- 1. SERVICE ROLE KEY: The backend uses SUPABASE_SERVICE_ROLE_KEY which
--    bypasses RLS entirely. This is intentional and secure because:
--    - The key is never exposed to the frontend
--    - All operations go through validated backend endpoints
--    - The key is stored in AWS Secrets Manager (production)
--
-- 2. ANON KEY: The frontend anon key can now only:
--    - Read public/shared canvases
--    - Read public templates
--    - Cannot access chat_sessions, chat_messages, or template_assets
--
-- 3. FUTURE AUTH: When adding user authentication:
--    - Add user_id column to tables
--    - Update policies to use auth.uid()
--    - Example: USING (user_id = auth.uid())
--
-- ============================================================================

