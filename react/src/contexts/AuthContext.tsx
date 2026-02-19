import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { User, Session } from '@supabase/supabase-js'
import { supabase, isSupabaseConfigured } from '../lib/supabase'
import { getUser, getSession } from '../api/auth'
import { logger } from '../lib/logger'

// SSO Session types and helpers (shared with auth.sso.tsx)
const SSO_SESSION_KEY = 'creative_forge_sso_session'

interface SSOSession {
    email: string
    name: string
    source: 'aditude'
    createdAt: number
    expiresAt: number
}

function getSSOSession(): SSOSession | null {
    try {
        const stored = localStorage.getItem(SSO_SESSION_KEY)
        if (!stored) return null

        const session: SSOSession = JSON.parse(stored)

        // Check if session is expired
        if (Date.now() > session.expiresAt) {
            localStorage.removeItem(SSO_SESSION_KEY)
            return null
        }

        return session
    } catch {
        return null
    }
}

function clearSSOSession(): void {
    localStorage.removeItem(SSO_SESSION_KEY)
}

/**
 * Create a mock Supabase User from SSO session
 */
function createUserFromSSO(ssoSession: SSOSession): User {
    return {
        id: `sso_${ssoSession.email}`,
        email: ssoSession.email,
        app_metadata: {},
        user_metadata: {
            full_name: ssoSession.name,
            sso_source: ssoSession.source,
        },
        aud: 'authenticated',
        created_at: new Date(ssoSession.createdAt).toISOString(),
    } as User
}

interface AuthContextType {
    user: User | null
    session: Session | null
    loading: boolean
    signOut: () => Promise<void>
    refreshAuth: () => Promise<void>
    isSSO: boolean // Flag to indicate if user is authenticated via SSO
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [session, setSession] = useState<Session | null>(null)
    const [loading, setLoading] = useState(true)
    const [isSSO, setIsSSO] = useState(false)

    // Dev mode bypass only in development builds - NEVER in production.
    // Must be: DEV=true AND VITE_DEV_MODE=true AND hostname is localhost.
    const isDevelopmentBuild = import.meta.env.DEV === true
    const isLocalhost =
      typeof window !== 'undefined' &&
      (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
    const isDevMode =
      isDevelopmentBuild &&
      import.meta.env.VITE_DEV_MODE === 'true' &&
      isLocalhost

    const refreshAuth = async () => {
        try {
            setLoading(true)
            console.log('🔄 AuthContext: Starting auth refresh...')

            // Development mode bypass - only when explicitly in dev build + VITE_DEV_MODE + no Supabase
            if (isDevMode && !isSupabaseConfigured) {
                console.log('🚀 DEV MODE: Auto-authenticating as dev user')
                const devUser: User = {
                    id: 'dev_user_local',
                    email: 'dev@creativeforge.local',
                    app_metadata: {},
                    user_metadata: {
                        full_name: 'Dev User',
                        dev_mode: true,
                    },
                    aud: 'authenticated',
                    created_at: new Date().toISOString(),
                } as User
                setUser(devUser)
                setSession(null)
                setIsSSO(false)
                logger.setUser(devUser.id)
                logger.logSessionStart()
                setLoading(false)
                return
            }

            // First check for SSO session
            const ssoSession = getSSOSession()
            if (ssoSession) {
                console.log('🔄 AuthContext: Found SSO session for:', ssoSession.email)
                const ssoUser = createUserFromSSO(ssoSession)
                setUser(ssoUser)
                setSession(null) // No Supabase session for SSO
                setIsSSO(true)
                logger.setUser(ssoUser.id)
                logger.logSessionStart()
                setLoading(false)
                return
            }

            // Fall back to Supabase auth
            const { user: currentUser } = await getUser()
            const { session: currentSession } = await getSession()

            console.log('🔄 AuthContext: Auth refresh completed', {
                user: currentUser ? { id: currentUser.id, email: currentUser.email } : null,
                session: currentSession ? 'present' : 'null'
            })

            setUser(currentUser)
            setSession(currentSession)
            setIsSSO(false)

            // Update logger with user info
            if (currentUser) {
                logger.setUser(currentUser.id)
                logger.logSessionStart()
            }
        } catch (error) {
            console.error('❌ AuthContext: Error refreshing auth:', error)
            setUser(null)
            setSession(null)
            setIsSSO(false)
            logger.setUser(null)
        } finally {
            console.log('🔄 AuthContext: Setting loading to false')
            setLoading(false)
        }
    }

    const handleSignOut = async () => {
        console.log('🔴 [1] Attempting to sign out...')
        console.log('🔴 [2] Supabase configured:', isSupabaseConfigured)
        console.log('🔴 [2b] Is SSO session:', isSSO)

        // Clear SSO session if present
        if (isSSO) {
            console.log('🔴 [3] Clearing SSO session...')
            clearSSOSession()
            setUser(null)
            setSession(null)
            setIsSSO(false)
            logger.logLogout()
            logger.setUser(null)
            console.log('✅ SSO session cleared')
            return
        }

        if (!isSupabaseConfigured) {
            console.warn('⚠️ Supabase not configured - cannot sign out')
            // Just clear local state
            setUser(null)
            setSession(null)
            return
        }

        try {
            console.log('🔴 [3] Calling supabase.auth.signOut()...')

            // Add timeout to prevent hanging forever
            const signOutPromise = supabase.auth.signOut()
            const timeoutPromise = new Promise((_, reject) =>
                setTimeout(() => reject(new Error('SignOut timeout')), 5000)
            )

            const result = await Promise.race([signOutPromise, timeoutPromise]) as any
            console.log('🔴 [4] SignOut result:', result)

            if (result?.error) {
                console.error('🔴 [5] Supabase signOut error:', result.error)
                throw result.error
            }

            console.log('✅ [6] Sign out API call successful')
        } catch (error) {
            console.error('❌ [ERROR] Error signing out:', error)
            console.log('🔴 [9] Continuing with manual cleanup...')
        } finally {
            // Always clear state and localStorage, regardless of API success
            console.log('🔴 [7] Clearing user and session state...')
            setUser(null)
            setSession(null)
            setIsSSO(false)

            // Clear SSO session as well
            clearSSOSession()

            // Manually clear localStorage
            console.log('🔴 [11] Clearing localStorage...')
            const storageKey = `sb-${new URL(import.meta.env.VITE_SUPABASE_URL || '').hostname.split('.')[0]}-auth-token`
            localStorage.removeItem(storageKey)
            // Also try common key patterns
            Object.keys(localStorage).forEach(key => {
                if (key.startsWith('sb-') && key.includes('auth')) {
                    localStorage.removeItem(key)
                    console.log(`🔴 [12] Removed: ${key}`)
                }
            })
            console.log('✅ [8] State and storage cleared successfully')

            // Log logout event
            logger.logLogout()
            logger.setUser(null)
        }
    }

    useEffect(() => {
        console.log('🔄 AuthContext: Initializing auth...')
        console.log('🔄 AuthContext: Supabase configured:', isSupabaseConfigured)
        console.log('🔄 AuthContext: Dev mode:', isDevMode)

        // Add timeout to prevent infinite loading
        const timeoutId = setTimeout(() => {
            console.warn('⚠️ AuthContext: Auth initialization timeout - forcing loading to false')
            setLoading(false)
        }, 10000) // 10 second timeout

        // Development mode bypass - auto-authenticate
        if (isDevMode && !isSupabaseConfigured) {
            console.log('🚀 DEV MODE: Auto-authenticating as dev user')
            const devUser: User = {
                id: 'dev_user_local',
                email: 'dev@creativeforge.local',
                app_metadata: {},
                user_metadata: {
                    full_name: 'Dev User',
                    dev_mode: true,
                },
                aud: 'authenticated',
                created_at: new Date().toISOString(),
            } as User
            setUser(devUser)
            setSession(null)
            setIsSSO(false)
            setLoading(false)
            clearTimeout(timeoutId)
            logger.setUser(devUser.id)
            return
        }

        // Check for SSO session first
        const ssoSession = getSSOSession()
        if (ssoSession) {
            console.log('🔄 AuthContext: Found SSO session, using it')
            const ssoUser = createUserFromSSO(ssoSession)
            setUser(ssoUser)
            setSession(null)
            setIsSSO(true)
            setLoading(false)
            clearTimeout(timeoutId)
            logger.setUser(ssoUser.id)
            return
        }

        // Only initialize Supabase auth if configured
        if (!isSupabaseConfigured) {
            console.warn('⚠️ Supabase not configured - skipping Supabase auth initialization')
            setLoading(false)
            setUser(null)
            setSession(null)
            return
        }

        // Check active Supabase session on mount
        refreshAuth().finally(() => {
            clearTimeout(timeoutId)
        })

        // Listen for auth state changes from Supabase
        const { data: authListener } = supabase.auth.onAuthStateChange(
            async (event, currentSession) => {
                console.log('🔄 AuthContext: Auth state changed:', event)

                // Don't override SSO session with Supabase events
                if (isSSO) {
                    console.log('🔄 AuthContext: Ignoring Supabase event, SSO session active')
                    return
                }

                setSession(currentSession)
                setUser(currentSession?.user ?? null)
                setLoading(false)

                // Log authentication events
                if (event === 'SIGNED_IN') {
                    logger.logLogin('email') // Default to email, could be enhanced to detect OAuth
                    logger.setUser(currentSession?.user?.id || null)
                } else if (event === 'SIGNED_OUT') {
                    logger.logLogout()
                    logger.setUser(null)
                }

                // Refresh user data when session changes
                if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') {
                    const { user: currentUser } = await getUser()
                    setUser(currentUser)
                    if (currentUser) {
                        logger.setUser(currentUser.id)
                    }
                }
            }
        )

        // Listen for SSO session changes (from auth.sso.tsx)
        const handleSSOChange = (event: CustomEvent<SSOSession | null>) => {
            console.log('🔄 AuthContext: SSO session changed:', event.detail)
            if (event.detail) {
                const ssoUser = createUserFromSSO(event.detail)
                setUser(ssoUser)
                setSession(null)
                setIsSSO(true)
                logger.setUser(ssoUser.id)
            } else {
                // SSO session cleared, check for Supabase session
                setIsSSO(false)
                refreshAuth()
            }
        }

        window.addEventListener('sso-session-changed', handleSSOChange as EventListener)

        return () => {
            clearTimeout(timeoutId)
            authListener?.subscription.unsubscribe()
            window.removeEventListener('sso-session-changed', handleSSOChange as EventListener)
        }
    }, [])

    return (
        <AuthContext.Provider
            value={{
                user,
                session,
                loading,
                signOut: handleSignOut,
                refreshAuth,
                isSSO,
            }}
        >
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const context = useContext(AuthContext)
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider')
    }
    return context
}
