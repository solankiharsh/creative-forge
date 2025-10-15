import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'https://skrdgouyngibtwxbpsmd.supabase.co'
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InNrcmRnb3V5bmdpYnR3eGJwc21kIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjA1MzU4MjUsImV4cCI6MjA3NjExMTgyNX0.Y-KvpOpOdd7ct2-RwtuwV2WkFl4Jfb7OvNKpG38koZc'

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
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
})

