import { useState } from 'react'
import { supabase } from '@/lib/supabase'
import { Mail, Lock, AlertCircle, Loader2, User } from 'lucide-react'

interface SignupDialogProps {
    onClose: () => void
    onSwitchToLogin: () => void
}

export function SignupDialog({ onClose, onSwitchToLogin }: SignupDialogProps) {
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [confirmPassword, setConfirmPassword] = useState('')
    const [error, setError] = useState<string | null>(null)
    const [loading, setLoading] = useState(false)
    const [showEmailForm, setShowEmailForm] = useState(false)

    const handleGoogleSignup = async () => {
        try {
            setLoading(true)
            setError(null)
            const { error: signUpError } = await supabase.auth.signInWithOAuth({
                provider: 'google',
                options: {
                    redirectTo: `${window.location.origin}/auth/callback`
                }
            })
            if (signUpError) throw signUpError
        } catch (err: any) {
            setError(err.message || 'Failed to sign up with Google')
            setLoading(false)
        }
    }

    const handleEmailSignup = async (e: React.FormEvent) => {
        e.preventDefault()

        if (!email || !password || !confirmPassword) {
            setError('Please fill in all fields')
            return
        }

        if (password !== confirmPassword) {
            setError('Passwords do not match')
            return
        }

        if (password.length < 6) {
            setError('Password must be at least 6 characters')
            return
        }

        try {
            setLoading(true)
            setError(null)
            const { error: signUpError } = await supabase.auth.signUp({
                email,
                password
            })
            if (signUpError) throw signUpError

            setError('Check your email for the confirmation link!')
            setTimeout(() => {
                onClose()
            }, 3000)
        } catch (err: any) {
            setError(err.message || 'Failed to sign up')
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md overflow-hidden relative">
                {/* Close button */}
                <button
                    onClick={onClose}
                    className="absolute top-4 right-4 text-gray-400 hover:text-gray-600 transition-colors z-10"
                    aria-label="Close"
                >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                </button>

                <div className="p-8">
                    {/* User Icon */}
                    <div className="flex justify-center mb-6">
                        <div className="bg-gray-900 rounded-2xl p-4">
                            <User className="w-8 h-8 text-white" />
                        </div>
                    </div>

                    {/* Heading */}
                    <h2 className="text-2xl font-bold text-center text-gray-900 mb-2">
                        Create Your Account
                    </h2>
                    <p className="text-center text-gray-600 mb-8">
                        Join Creative Forge and start designing with AI
                    </p>

                    {/* Error/Success Message */}
                    {error && (
                        <div className={`mb-6 p-4 ${error.includes('Check your email') ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'} border rounded-lg flex items-start gap-3`}>
                            <AlertCircle className={`w-5 h-5 ${error.includes('Check your email') ? 'text-green-600' : 'text-red-600'} flex-shrink-0 mt-0.5`} />
                            <p className={`text-sm ${error.includes('Check your email') ? 'text-green-800' : 'text-red-800'}`}>{error}</p>
                        </div>
                    )}

                    {!showEmailForm ? (
                        <>
                            {/* Google Sign Up Button */}
                            <button
                                onClick={handleGoogleSignup}
                                disabled={loading}
                                className="w-full flex items-center justify-center gap-3 px-6 py-3.5 bg-white border-2 border-gray-300 hover:border-gray-400 rounded-lg font-medium text-gray-700 transition-all duration-200 hover:shadow-md disabled:opacity-50 disabled:cursor-not-allowed mb-4"
                            >
                                {loading ? (
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                ) : (
                                    <>
                                        <svg className="w-5 h-5" viewBox="0 0 24 24">
                                            <path
                                                fill="#4285F4"
                                                d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                                            />
                                            <path
                                                fill="#34A853"
                                                d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                                            />
                                            <path
                                                fill="#FBBC05"
                                                d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                                            />
                                            <path
                                                fill="#EA4335"
                                                d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                                            />
                                        </svg>
                                        Continue with Google
                                    </>
                                )}
                            </button>

                            {/* Divider */}
                            <div className="relative my-6">
                                <div className="absolute inset-0 flex items-center">
                                    <div className="w-full border-t border-gray-300"></div>
                                </div>
                                <div className="relative flex justify-center text-sm">
                                    <span className="px-4 bg-white text-gray-500">OR</span>
                                </div>
                            </div>

                            {/* Email Sign Up Button */}
                            <button
                                onClick={() => setShowEmailForm(true)}
                                className="w-full flex items-center justify-center gap-3 px-6 py-3.5 bg-white border-2 border-gray-300 hover:border-gray-400 rounded-lg font-medium text-gray-700 transition-all duration-200 hover:shadow-md"
                            >
                                <Mail className="w-5 h-5" />
                                Continue with Email
                            </button>
                        </>
                    ) : (
                        <form onSubmit={handleEmailSignup} className="space-y-4">
                            <div>
                                <label htmlFor="email" className="block text-sm font-medium text-gray-700 mb-2">
                                    Email Address
                                </label>
                                <input
                                    id="email"
                                    type="email"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    placeholder="you@example.com"
                                    className="w-full px-4 py-3 border-2 border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all"
                                    required
                                    disabled={loading}
                                />
                            </div>

                            <div>
                                <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-2">
                                    Password
                                </label>
                                <input
                                    id="password"
                                    type="password"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    placeholder="••••••••"
                                    className="w-full px-4 py-3 border-2 border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all"
                                    required
                                    disabled={loading}
                                    minLength={6}
                                />
                                <p className="mt-1 text-xs text-gray-500">At least 6 characters</p>
                            </div>

                            <div>
                                <label htmlFor="confirmPassword" className="block text-sm font-medium text-gray-700 mb-2">
                                    Confirm Password
                                </label>
                                <input
                                    id="confirmPassword"
                                    type="password"
                                    value={confirmPassword}
                                    onChange={(e) => setConfirmPassword(e.target.value)}
                                    placeholder="••••••••"
                                    className="w-full px-4 py-3 border-2 border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all"
                                    required
                                    disabled={loading}
                                />
                            </div>

                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full py-3.5 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                            >
                                {loading ? (
                                    <>
                                        <Loader2 className="w-5 h-5 animate-spin" />
                                        Creating account...
                                    </>
                                ) : (
                                    'Create Account'
                                )}
                            </button>

                            <button
                                type="button"
                                onClick={() => setShowEmailForm(false)}
                                className="w-full py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors"
                            >
                                ← Back to options
                            </button>
                        </form>
                    )}

                    {/* Login Link */}
                    <div className="mt-6 text-center">
                        <p className="text-sm text-gray-600">
                            Already have an account?{' '}
                            <button
                                onClick={onSwitchToLogin}
                                className="font-medium text-blue-600 hover:text-blue-700 transition-colors"
                            >
                                Sign in
                            </button>
                        </p>
                    </div>

                    {/* Secure Indicator */}
                    <div className="mt-6 flex items-center justify-center gap-2 text-sm text-gray-500">
                        <Lock className="w-4 h-4" />
                        <span>Secure Registration</span>
                    </div>
                </div>
            </div>
        </div>
    )
}
