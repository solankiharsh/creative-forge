import { createFileRoute, useNavigate, useSearch, Outlet, useMatch } from '@tanstack/react-router'
import { SignInPage } from '@/components/ui/sign-in-flow-1'
import { useAuth } from '@/contexts/AuthContext'
import { useEffect } from 'react'

export const Route = createFileRoute('/auth')({
  component: AuthPage,
  validateSearch: (search: Record<string, unknown>) => {
    return {
      mode: (search.mode as 'signin' | 'signup') || 'signin',
    }
  },
})

function AuthPage() {
  const { user, loading } = useAuth()
  const navigate = useNavigate()
  const { mode } = useSearch({ from: '/auth' })

  // Check if we're on a child route (like /auth/sso)
  const ssoMatch = useMatch({ from: '/auth/sso', shouldThrow: false })
  const isChildRoute = !!ssoMatch

  // If on a child route, render the Outlet (child component)
  if (isChildRoute) {
    return <Outlet />
  }

  useEffect(() => {
    // If user is already authenticated, redirect to home
    if (!loading && user) {
      navigate({ to: '/' })
    }
  }, [user, loading, navigate])

  // Show loading state while checking auth
  if (loading) {
    return (
      <div className="min-h-screen bg-black flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-white/30 border-t-white rounded-full animate-spin" />
      </div>
    )
  }

  // If user is authenticated, don't render (will redirect)
  if (user) {
    return null
  }

  return <SignInPage />
}
