import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { User, Session } from '@supabase/supabase-js'
import { supabase } from '../lib/supabase'
import { getUser, getSession } from '../api/auth'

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
            const { user: currentUser } = await getUser()
            const { session: currentSession } = await getSession()
            setUser(currentUser)
            setSession(currentSession)
        } catch (error) {
            console.error('Error refreshing auth:', error)
            setUser(null)
            setSession(null)
        } finally {
            setLoading(false)
        }
    }

    const handleSignOut = async () => {
        try {
            const { error } = await supabase.auth.signOut()
            if (error) throw error
            setUser(null)
            setSession(null)
        } catch (error) {
            console.error('Error signing out:', error)
        }
    }

    useEffect(() => {
        // Check active session on mount
        refreshAuth()

        // Listen for auth state changes
        const { data: authListener } = supabase.auth.onAuthStateChange(
            async (event, currentSession) => {
                console.log('Auth state changed:', event)
                setSession(currentSession)
                setUser(currentSession?.user ?? null)
                setLoading(false)

                // Refresh user data when session changes
                if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') {
                    const { user: currentUser } = await getUser()
                    setUser(currentUser)
                }
            }
        )

        return () => {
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
