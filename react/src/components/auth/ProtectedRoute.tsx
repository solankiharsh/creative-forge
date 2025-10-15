import { ReactNode } from 'react'
import { Navigate } from '@tanstack/react-router'
import { useAuth } from '../../contexts/AuthContext'
import Spinner from '../ui/Spinner'

interface ProtectedRouteProps {
    children: ReactNode
    requireAuth?: boolean
}

export function ProtectedRoute({ children, requireAuth = true }: ProtectedRouteProps) {
    const { user, loading } = useAuth()

    if (loading) {
        return (
            <div className="flex h-screen w-full items-center justify-center">
                <Spinner />
            </div>
        )
    }

    if (requireAuth && !user) {
        // Redirect to home page if not authenticated
        return <Navigate to="/" />
    }

    return <>{children}</>
}

