import { supabase } from '../lib/supabase'
import { User, Session, AuthError } from '@supabase/supabase-js'

export interface AuthResponse {
    user: User | null
    session: Session | null
    error: AuthError | null
}

export interface SignUpData {
    email: string
    password: string
    username?: string
}

export interface SignInData {
    email: string
    password: string
}

/**
 * Sign up a new user with email and password
 */
export async function signUp({ email, password, username }: SignUpData): Promise<AuthResponse> {
    const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
            data: {
                username: username || email.split('@')[0],
            },
        },
    })

    return {
        user: data.user,
        session: data.session,
        error,
    }
}

/**
 * Sign in an existing user with email and password
 */
export async function signIn({ email, password }: SignInData): Promise<AuthResponse> {
    const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
    })

    return {
        user: data.user,
        session: data.session,
        error,
    }
}

/**
 * Sign out the current user
 */
export async function signOut(): Promise<{ error: AuthError | null }> {
    const { error } = await supabase.auth.signOut()
    return { error }
}

/**
 * Get the current user session
 */
export async function getSession(): Promise<{ session: Session | null; error: AuthError | null }> {
    const { data, error } = await supabase.auth.getSession()
    return { session: data.session, error }
}

/**
 * Get the current user
 */
export async function getUser(): Promise<{ user: User | null; error: AuthError | null }> {
    const { data, error } = await supabase.auth.getUser()
    return { user: data.user, error }
}

/**
 * Reset password for a user
 */
export async function resetPassword(email: string): Promise<{ error: AuthError | null }> {
    const { error } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/reset-password`,
    })
    return { error }
}

/**
 * Update user password
 */
export async function updatePassword(newPassword: string): Promise<{ error: AuthError | null }> {
    const { error } = await supabase.auth.updateUser({
        password: newPassword,
    })
    return { error }
}

/**
 * Sign in with OAuth provider (Google, GitHub, etc.)
 */
export async function signInWithOAuth(provider: 'google' | 'github' | 'gitlab'): Promise<{ error: AuthError | null }> {
    const { error } = await supabase.auth.signInWithOAuth({
        provider,
        options: {
            redirectTo: window.location.origin,
        },
    })
    return { error }
}

/**
 * NOTE: Okta SSO is handled via the /auth/sso route when coming from Aditude.
 * Users don't need to click an Okta button - they're automatically authenticated
 * when they click "Creative Forge" in Aditude's sidebar.
 * 
 * The SSO flow:
 * 1. User is authenticated in Aditude (via Okta)
 * 2. User clicks "Creative Forge" in Aditude sidebar
 * 3. Aditude redirects to /auth/sso with user info
 * 4. Creative Forge creates a local session (no Supabase auth needed)
 */
