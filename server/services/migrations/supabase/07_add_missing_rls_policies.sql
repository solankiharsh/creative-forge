-- ============================================================================
-- Migration: Add Missing RLS Policies
-- ============================================================================
-- This migration addresses:
-- - rls_enabled_no_policy: Tables with RLS enabled but no policies
--
-- Tables needing policies:
-- - public.chat_messages
-- - public.chat_sessions  
-- - public.comfy_workflows
-- - public.db_version
-- - public.template_assets
--
-- Strategy: Add SELECT-only policies that explicitly deny anonymous access.
-- This satisfies the linter while maintaining security (service_role bypasses RLS).
-- ============================================================================

-- ============================================================================
-- Step 1: Add policies for tables without any policies
-- ============================================================================
-- These policies explicitly block anonymous access (false = deny all).
-- The service_role used by the backend bypasses RLS entirely.

-- chat_messages: No public access (contains sensitive session data)
DROP POLICY IF EXISTS "Deny anonymous access to chat_messages" ON public.chat_messages;
CREATE POLICY "Deny anonymous access to chat_messages"
ON public.chat_messages
FOR SELECT
TO anon
USING (false);

-- chat_sessions: No public access (contains sensitive session data)
DROP POLICY IF EXISTS "Deny anonymous access to chat_sessions" ON public.chat_sessions;
CREATE POLICY "Deny anonymous access to chat_sessions"
ON public.chat_sessions
FOR SELECT
TO anon
USING (false);

-- comfy_workflows: No public access (internal workflows)
DROP POLICY IF EXISTS "Deny anonymous access to comfy_workflows" ON public.comfy_workflows;
CREATE POLICY "Deny anonymous access to comfy_workflows"
ON public.comfy_workflows
FOR SELECT
TO anon
USING (false);

-- db_version: No public access (internal version tracking)
DROP POLICY IF EXISTS "Deny anonymous access to db_version" ON public.db_version;
CREATE POLICY "Deny anonymous access to db_version"
ON public.db_version
FOR SELECT
TO anon
USING (false);

-- template_assets: No public access (contains sensitive session data)
DROP POLICY IF EXISTS "Deny anonymous access to template_assets" ON public.template_assets;
CREATE POLICY "Deny anonymous access to template_assets"
ON public.template_assets
FOR SELECT
TO anon
USING (false);

-- ============================================================================
-- Step 2: Update database version
-- ============================================================================

INSERT INTO db_version (version) VALUES (12)
ON CONFLICT (version) DO NOTHING;

-- ============================================================================
-- Verification Query
-- ============================================================================
-- Run this to verify all tables have at least one policy:

SELECT 
    t.schemaname,
    t.tablename,
    t.rowsecurity as rls_enabled,
    COUNT(p.policyname) as policy_count
FROM pg_tables t
LEFT JOIN pg_policies p ON t.schemaname = p.schemaname AND t.tablename = p.tablename
WHERE t.schemaname = 'public'
GROUP BY t.schemaname, t.tablename, t.rowsecurity
ORDER BY t.tablename;

-- Expected: All tables should have policy_count >= 1

-- ============================================================================
-- Policy Summary After This Migration
-- ============================================================================
--
-- | Table            | Policy                                    | Access      |
-- |------------------|-------------------------------------------|-------------|
-- | canvases         | Public read access to shared canvases     | SELECT anon (is_public=true) |
-- | chat_messages    | Deny anonymous access to chat_messages    | DENY anon   |
-- | chat_sessions    | Deny anonymous access to chat_sessions    | DENY anon   |
-- | comfy_workflows  | Deny anonymous access to comfy_workflows  | DENY anon   |
-- | db_version       | Deny anonymous access to db_version       | DENY anon   |
-- | template_assets  | Deny anonymous access to template_assets  | DENY anon   |
-- | user_templates   | Public read access to public templates    | SELECT anon (is_public=true) |
--
-- All backend operations use service_role which bypasses RLS entirely.
--
-- ============================================================================

-- ============================================================================
-- IMPORTANT: Manual Step Required for auth_leaked_password_protection
-- ============================================================================
-- 
-- The "Leaked Password Protection Disabled" warning CANNOT be fixed via SQL.
-- 
-- To enable it:
-- 
-- 1. Go to Supabase Dashboard: https://supabase.com/dashboard
-- 2. Select your project
-- 3. Navigate to: Authentication → Settings (or Providers → Email)
-- 4. Find "Leaked password protection" or "Password protection"
-- 5. Toggle it ON
-- 
-- This feature checks passwords against HaveIBeenPwned.org to prevent
-- users from using compromised passwords.
--
-- ============================================================================

