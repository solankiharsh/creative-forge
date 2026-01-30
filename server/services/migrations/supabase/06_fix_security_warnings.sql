-- ============================================================================
-- Migration: Fix Remaining Security Warnings
-- ============================================================================
-- This migration addresses:
-- 1. function_search_path_mutable: Fix update_updated_at_column function
-- 2. rls_policy_always_true: Remove overly permissive service_role policies
--    (service_role bypasses RLS anyway, so explicit policies are unnecessary)
--
-- Note: auth_leaked_password_protection must be enabled in Supabase Dashboard
-- ============================================================================

-- ============================================================================
-- Step 1: Fix function search_path vulnerability
-- ============================================================================
-- The update_updated_at_column function needs a fixed search_path to prevent
-- potential search_path injection attacks.

-- Drop existing triggers first (they reference the function)
DROP TRIGGER IF EXISTS update_canvases_updated_at ON public.canvases;
DROP TRIGGER IF EXISTS update_chat_sessions_updated_at ON public.chat_sessions;
DROP TRIGGER IF EXISTS update_chat_messages_updated_at ON public.chat_messages;
DROP TRIGGER IF EXISTS update_comfy_workflows_updated_at ON public.comfy_workflows;
DROP TRIGGER IF EXISTS update_user_templates_updated_at ON public.user_templates;
DROP TRIGGER IF EXISTS update_template_assets_updated_at ON public.template_assets;
DROP TRIGGER IF EXISTS update_custom_gpts_updated_at ON public.custom_gpts;
DROP TRIGGER IF EXISTS update_ad_generations_updated_at ON public.ad_generations;

-- Drop and recreate the function with secure search_path
DROP FUNCTION IF EXISTS public.update_updated_at_column();

CREATE OR REPLACE FUNCTION public.update_updated_at_column()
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

-- Recreate triggers
CREATE TRIGGER update_canvases_updated_at
    BEFORE UPDATE ON public.canvases
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_chat_sessions_updated_at
    BEFORE UPDATE ON public.chat_sessions
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_chat_messages_updated_at
    BEFORE UPDATE ON public.chat_messages
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_comfy_workflows_updated_at
    BEFORE UPDATE ON public.comfy_workflows
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_user_templates_updated_at
    BEFORE UPDATE ON public.user_templates
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_template_assets_updated_at
    BEFORE UPDATE ON public.template_assets
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

-- ============================================================================
-- Step 2: Remove overly permissive "always true" RLS policies
-- ============================================================================
-- The service_role bypasses RLS by design, so we don't need explicit policies.
-- We'll keep only the necessary policies for anon (public) access.

-- Drop all "Service role full access" policies (they trigger rls_policy_always_true warning)
DROP POLICY IF EXISTS "Service role full access to db_version" ON public.db_version;
DROP POLICY IF EXISTS "Service role full access to canvases" ON public.canvases;
DROP POLICY IF EXISTS "Service role full access to chat_sessions" ON public.chat_sessions;
DROP POLICY IF EXISTS "Service role full access to chat_messages" ON public.chat_messages;
DROP POLICY IF EXISTS "Service role full access to comfy_workflows" ON public.comfy_workflows;
DROP POLICY IF EXISTS "Service role full access to user_templates" ON public.user_templates;
DROP POLICY IF EXISTS "Service role full access to template_assets" ON public.template_assets;

-- ============================================================================
-- Step 3: Ensure proper policies exist for public access features
-- ============================================================================
-- These SELECT-only policies for anon are acceptable (linter excludes SELECT with true)

-- Public read access to shared canvases (for share feature)
DROP POLICY IF EXISTS "Public read access to shared canvases" ON public.canvases;
CREATE POLICY "Public read access to shared canvases"
ON public.canvases
FOR SELECT
TO anon
USING (is_public = true AND share_id IS NOT NULL);

-- Public read access to public templates (for template gallery)
DROP POLICY IF EXISTS "Public read access to public templates" ON public.user_templates;
CREATE POLICY "Public read access to public templates"
ON public.user_templates
FOR SELECT
TO anon
USING (is_public = true);

-- ============================================================================
-- Step 4: Update database version
-- ============================================================================

INSERT INTO db_version (version) VALUES (11)
ON CONFLICT (version) DO NOTHING;

-- ============================================================================
-- Verification Queries
-- ============================================================================

-- Check function has correct search_path:
SELECT 
    proname as function_name,
    proconfig as config
FROM pg_proc 
WHERE proname = 'update_updated_at_column';
-- Expected: config should include "search_path=public"

-- Check RLS policies (should only show SELECT policies for anon):
SELECT 
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual
FROM pg_policies
WHERE schemaname = 'public'
ORDER BY tablename, policyname;

-- ============================================================================
-- IMPORTANT: Manual Step Required
-- ============================================================================
-- 
-- To fix "auth_leaked_password_protection" warning:
-- 
-- 1. Go to Supabase Dashboard
-- 2. Navigate to: Authentication → Providers → Email
-- 3. Enable "Leaked password protection"
-- 
-- This setting cannot be configured via SQL and must be done in the dashboard.
--
-- ============================================================================

-- ============================================================================
-- Security Model Summary
-- ============================================================================
--
-- After this migration:
--
-- 1. SERVICE ROLE (backend):
--    - Bypasses RLS entirely (by design)
--    - Full access to all tables
--    - No explicit policies needed
--
-- 2. ANON (frontend with anon key):
--    - Can only SELECT from canvases WHERE is_public=true AND share_id IS NOT NULL
--    - Can only SELECT from user_templates WHERE is_public=true
--    - NO access to: db_version, chat_sessions, chat_messages, 
--      comfy_workflows, template_assets
--
-- 3. AUTHENTICATED (if you add auth later):
--    - Currently no policies (blocked by default)
--    - Add user_id column and auth.uid() policies when needed
--
-- ============================================================================

