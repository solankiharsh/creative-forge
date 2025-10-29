import { useState } from 'react'
import { User, LogOut, Settings } from 'lucide-react'
import { useAuth } from '../../contexts/AuthContext'
import { Button } from '../ui/button'
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from '../ui/dropdown-menu'
import { Avatar } from '../ui/avatar'
import { LoginDialog } from './LoginDialog'
import { SignupDialog } from './SignupDialog'
import { toast } from 'sonner'

export function UserMenu() {
    const { user, signOut, loading } = useAuth()
    const [showLogin, setShowLogin] = useState(false)
    const [showSignup, setShowSignup] = useState(false)

    const handleSignOut = async () => {
        try {
            await signOut()
            // Don't show dialogs after signout
            setShowLogin(false)
            setShowSignup(false)
            toast.success('Signed out successfully')
        } catch (error) {
            console.error('Sign out error:', error)
            toast.error('Failed to sign out')
        }
    }

    if (loading) {
        return (
            <Button variant="ghost" size="icon" disabled>
                <User className="h-5 w-5" />
            </Button>
        )
    }

    if (!user) {
        return (
            <>
                <div className="flex items-center gap-2">
                    <Button variant="ghost" onClick={() => setShowLogin(true)}>
                        Sign In
                    </Button>
                    <Button onClick={() => setShowSignup(true)}>
                        Sign Up
                    </Button>
                </div>

                {showLogin && (
                    <LoginDialog
                        onClose={() => setShowLogin(false)}
                        onSwitchToSignup={() => {
                            setShowLogin(false)
                            setShowSignup(true)
                        }}
                    />
                )}

                {showSignup && (
                    <SignupDialog
                        onClose={() => setShowSignup(false)}
                        onSwitchToLogin={() => {
                            setShowSignup(false)
                            setShowLogin(true)
                        }}
                    />
                )}
            </>
        )
    }

    const userEmail = user.email || 'User'
    const username = user.user_metadata?.username || userEmail.split('@')[0]

    return (
        <DropdownMenu>
            <DropdownMenuTrigger asChild>
                <div className="relative inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 hover:bg-accent hover:text-accent-foreground h-10 w-10 rounded-md">
                    <Avatar className="h-8 w-8">
                        <div className="flex h-full w-full items-center justify-center bg-primary text-primary-foreground">
                            {username.charAt(0).toUpperCase()}
                        </div>
                    </Avatar>
                </div>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
                <DropdownMenuLabel>
                    <div className="flex flex-col space-y-1">
                        <p className="text-sm font-medium leading-none">{username}</p>
                        <p className="text-xs leading-none text-muted-foreground">
                            {userEmail}
                        </p>
                    </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem>
                    <Settings className="mr-2 h-4 w-4" />
                    <span>Settings</span>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleSignOut}>
                    <LogOut className="mr-2 h-4 w-4" />
                    <span>Sign Out</span>
                </DropdownMenuItem>
            </DropdownMenuContent>
        </DropdownMenu>
    )
}

