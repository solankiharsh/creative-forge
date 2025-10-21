import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { User, Session } from '@supabase/supabase-js'
import { supabase, isSupabaseConfigured } from '../lib/supabase'
import { getUser, getSession } from '../api/auth'
import { logger } from '../lib/logger'

interface AuthContextType {
    user: User | null
    session: Session | null
    loading: boolean
    signOut: () => Promise<void>
    refreshAuth: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [session, setSession] = useState<Session | null>(null)
    const [loading, setLoading] = useState(true)

    const refreshAuth = async () => {
        try {
            setLoading(true)
            console.log('🔄 AuthContext: Starting auth refresh...')

            const { user: currentUser } = await getUser()
            const { session: currentSession } = await getSession()

            console.log('🔄 AuthContext: Auth refresh completed', {
                user: currentUser ? { id: currentUser.id, email: currentUser.email } : null,
                session: currentSession ? 'present' : 'null'
            })

            setUser(currentUser)
            setSession(currentSession)

            // Update logger with user info
            if (currentUser) {
                logger.setUser(currentUser.id)
                logger.logSessionStart()
            }
        } catch (error) {
            console.error('❌ AuthContext: Error refreshing auth:', error)
            setUser(null)
            setSession(null)
            logger.setUser(null)
        } finally {
            console.log('🔄 AuthContext: Setting loading to false')
            setLoading(false)
        }
    }

    const handleSignOut = async () => {
        console.log('🔴 [1] Attempting to sign out...')
        console.log('🔴 [2] Supabase configured:', isSupabaseConfigured)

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

        // Only initialize auth if Supabase is configured
        if (!isSupabaseConfigured) {
            console.warn('⚠️ Supabase not configured - skipping auth initialization')
            setLoading(false)
            setUser(null)
            setSession(null)
            return
        }

        // Add timeout to prevent infinite loading
        const timeoutId = setTimeout(() => {
            console.warn('⚠️ AuthContext: Auth initialization timeout - forcing loading to false')
            setLoading(false)
        }, 10000) // 10 second timeout

        // Check active session on mount
        refreshAuth().finally(() => {
            clearTimeout(timeoutId)
        })

        // Listen for auth state changes
        const { data: authListener } = supabase.auth.onAuthStateChange(
            async (event, currentSession) => {
                console.log('🔄 AuthContext: Auth state changed:', event)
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

        return () => {
            clearTimeout(timeoutId)
            authListener?.subscription.unsubscribe()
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
