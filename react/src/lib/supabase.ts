import { createClient } from '@supabase/supabase-js'

// Supabase configuration - MUST be set via environment variables
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

// Check if Supabase is properly configured
export const isSupabaseConfigured = Boolean(supabaseUrl && supabaseAnonKey)

// Validate environment variables are set
if (!isSupabaseConfigured) {
    console.warn(
        '⚠️ Supabase not configured. Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in .env file.\n' +
        'Authentication features will not work until configured.'
    )
}

export const supabase = createClient(
    supabaseUrl || 'https://placeholder.supabase.co',
    supabaseAnonKey || 'placeholder-key',
    {
        auth: {
            autoRefreshToken: true,
            persistSession: true,
            detectSessionInUrl: true,
            storage: {
                getItem: (key: string) => localStorage.getItem(key),
                setItem: (key: string, value: string) => localStorage.setItem(key, value),
                removeItem: (key: string) => localStorage.removeItem(key),
            },
        },
    }
)

