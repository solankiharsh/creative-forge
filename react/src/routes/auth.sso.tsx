import { createFileRoute, useNavigate, useSearch } from '@tanstack/react-router'
import { useEffect, useState } from 'react'
import { getApiBaseUrl } from '@/api/config'

/**
 * SSO Route - Handles Single Sign-On from Aditude (ad-generator)
 * 
 * This route receives user info from Aditude and creates a local session.
 * No Supabase auth is used - we trust the Aditude authentication.
 * 
 * Flow:
 * 1. User clicks "Creative Forge" in Aditude sidebar
 * 2. Aditude passes the user info (email, name) via URL params
 * 3. This route stores the session in localStorage
 * 4. User is redirected to the requested page (or home)
 */

interface SSOSearchParams {
    token?: string
    email?: string
    name?: string
    redirect?: string
}

// SSO Session storage key
const SSO_SESSION_KEY = 'creative_forge_sso_session'

export interface SSOSession {
    email: string
    name: string
    source: 'aditude'
    createdAt: number
    expiresAt: number
}

/**
 * Store SSO session in localStorage
 */
export function setSSOSession(session: SSOSession): void {
    localStorage.setItem(SSO_SESSION_KEY, JSON.stringify(session))
    // Dispatch event so AuthContext can pick it up
    window.dispatchEvent(new CustomEvent('sso-session-changed', { detail: session }))
}

/**
 * Get SSO session from localStorage
 */
export function getSSOSession(): SSOSession | null {
    try {
        const stored = localStorage.getItem(SSO_SESSION_KEY)
        if (!stored) return null

        const session: SSOSession = JSON.parse(stored)

        // Check if session is expired (24 hours)
        if (Date.now() > session.expiresAt) {
            localStorage.removeItem(SSO_SESSION_KEY)
            return null
        }

        return session
    } catch {
        return null
    }
}

/**
 * Clear SSO session
 */
export function clearSSOSession(): void {
    localStorage.removeItem(SSO_SESSION_KEY)
    window.dispatchEvent(new CustomEvent('sso-session-changed', { detail: null }))
}

export const Route = createFileRoute('/auth/sso')({
    component: SSOPage,
    validateSearch: (search: Record<string, unknown>): SSOSearchParams => {
        return {
            token: search.token as string | undefined,
            email: search.email as string | undefined,
            name: search.name as string | undefined,
            redirect: (search.redirect as string) || '/',
        }
    },
})

function SSOPage() {
    const navigate = useNavigate()
    const { token, email, name, redirect } = useSearch({ from: '/auth/sso' })
    const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading')
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        async function handleSSO() {
            // Check if already has valid SSO session
            const existingSession = getSSOSession()
            if (existingSession) {
                console.log('✅ SSO: Existing session found, redirecting...')
                navigate({ to: redirect || '/' })
                return
            }

            // If no email provided, redirect to regular auth
            if (!email) {
                console.warn('⚠️ SSO: No email provided, redirecting to auth...')
                navigate({ to: '/auth', search: { mode: 'signin' } })
                return
            }

            try {
                console.log('🔐 SSO: Creating session for user:', email)

                // Optionally validate token with backend (if token provided)
                if (token) {
                    try {
                        const baseUrl = getApiBaseUrl()
                        const validateResponse = await fetch(`${baseUrl}/api/auth/sso/validate`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ token, email }),
                        })

                        if (validateResponse.ok) {
                            const validation = await validateResponse.json()
                            if (!validation.valid) {
                                console.warn('⚠️ SSO: Token validation failed:', validation.error)
                            } else {
                                console.log('✅ SSO: Token validated by backend')
                            }
                        }
                    } catch (validateError) {
                        console.warn('⚠️ SSO: Backend validation unavailable, continuing...')
                    }
                }

                // Create SSO session (24 hour expiry)
                const session: SSOSession = {
                    email: email,
                    name: name || email.split('@')[0],
                    source: 'aditude',
                    createdAt: Date.now(),
                    expiresAt: Date.now() + (24 * 60 * 60 * 1000), // 24 hours
                }

                setSSOSession(session)
                console.log('✅ SSO: Session created successfully')

                setStatus('success')

                // Redirect after brief delay
                setTimeout(() => {
                    navigate({ to: redirect || '/' })
                }, 500)

            } catch (err: any) {
                console.error('❌ SSO: Authentication failed:', err)
                setStatus('error')
                setError(err.message || 'Failed to authenticate. Please try signing in manually.')
            }
        }

        handleSSO()
    }, [token, email, name, redirect, navigate])

    // Loading state
    if (status === 'loading') {
        return (
            <div className="min-h-screen bg-black flex flex-col items-center justify-center">
                <div className="text-center space-y-4">
                    <div className="w-12 h-12 border-2 border-white/30 border-t-white rounded-full animate-spin mx-auto" />
                    <h1 className="text-xl font-semibold text-white">Signing you in...</h1>
                    <p className="text-white/60 text-sm">
                        Authenticating with your Aditude account
                    </p>
                </div>
            </div>
        )
    }

    // Error state
    if (status === 'error') {
        return (
            <div className="min-h-screen bg-black flex flex-col items-center justify-center">
                <div className="text-center space-y-4 max-w-md px-4">
                    <div className="w-12 h-12 rounded-full bg-red-500/20 flex items-center justify-center mx-auto">
                        <svg className="w-6 h-6 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </div>
                    <h1 className="text-xl font-semibold text-white">Authentication Failed</h1>
                    <p className="text-white/60 text-sm">{error}</p>
                    <button
                        onClick={() => navigate({ to: '/auth', search: { mode: 'signin' } })}
                        className="mt-4 px-6 py-2 bg-white text-black rounded-full font-medium hover:bg-white/90 transition-colors"
                    >
                        Sign in manually
                    </button>
                </div>
            </div>
        )
    }

    // Success state (brief, before redirect)
    return (
        <div className="min-h-screen bg-black flex flex-col items-center justify-center">
            <div className="text-center space-y-4">
                <div className="w-12 h-12 rounded-full bg-green-500/20 flex items-center justify-center mx-auto">
                    <svg className="w-6 h-6 text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                </div>
                <h1 className="text-xl font-semibold text-white">Welcome!</h1>
                <p className="text-white/60 text-sm">Redirecting to Creative Forge...</p>
            </div>
        </div>
    )
}

