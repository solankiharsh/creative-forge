import { ReactNode, useEffect, useState } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { useAuth } from '../../contexts/AuthContext'
import Spinner from '../ui/Spinner'
import { LoginDialog } from './LoginDialog'
import { SignupDialog } from './SignupDialog'

interface AuthGuardProps {
    children: ReactNode
    requireAuth?: boolean
    redirectTo?: string
}

function AuthGuard({ children, requireAuth = true, redirectTo = '/' }: AuthGuardProps) {
    const { user, loading, session } = useAuth()
    const navigate = useNavigate()
    const [showLogin, setShowLogin] = useState(false)
    const [showSignup, setShowSignup] = useState(false)
    const [loadingTimeout, setLoadingTimeout] = useState(false)

    // Add timeout for loading state - reduced from 15s to 3s for faster LCP
    useEffect(() => {
        if (loading) {
            const timeout = setTimeout(() => {
                setLoadingTimeout(true)
            }, 3000) // 3 second timeout for better LCP

            return () => clearTimeout(timeout)
        } else {
            setLoadingTimeout(false)
        }
    }, [loading])

    // Removed console.logs for better performance

    // Show loading spinner while checking authentication (with timeout fallback)
    // Reduced timeout from 15s to 3s for faster LCP
    if (loading && !loadingTimeout) {
        return (
            <div className="flex h-screen w-full items-center justify-center">
                <Spinner />
            </div>
        )
    }

    // If authentication is required but user is not logged in (or loading timeout)
    if (requireAuth && !user) {
        return (
            <div className="min-h-screen bg-white flex items-center justify-center">
                <div className="max-w-md w-full space-y-8">
                    <div className="text-center">
                        <div className="mx-auto h-12 w-12 bg-gray-900 rounded-lg flex items-center justify-center mb-4">
                            <span className="text-white font-bold text-lg">CF</span>
                        </div>
                        <h2 className="text-3xl font-bold text-gray-900">Welcome to Creative Forge</h2>
                        <p className="mt-2 text-sm text-gray-600">Please sign in to continue using AI Design Assistant</p>
                    </div>

                    {/* Show login dialog directly */}
                    <LoginDialog
                        onClose={() => { }} // Don't allow closing - user must authenticate
                        onSwitchToSignup={() => {
                            setShowLogin(false)
                            setShowSignup(true)
                        }}
                    />

                    {/* Show signup dialog if needed */}
                    {showSignup && (
                        <SignupDialog
                            onClose={() => setShowSignup(false)}
                            onSwitchToLogin={() => {
                                setShowSignup(false)
                                setShowLogin(true)
                            }}
                        />
                    )}
                </div>
            </div>
        )
    }

    // If user is authenticated, render the protected content
    return <>{children}</>
}

export default AuthGuard