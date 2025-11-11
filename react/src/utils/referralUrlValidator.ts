/**
 * Frontend referral URL validator
 * Mirrors backend validation logic for instant user feedback
 * 
 * Security: Only allows Deriv partner links (partners.deriv.com/rx?sidc=... or sidi=...)
 * Defense in depth: Backend ALWAYS validates again - never trust client
 */

interface ValidationResult {
    isValid: boolean
    errorMessage: string
}

export function validateReferralUrl(url: string): ValidationResult {
    // Check if empty
    if (!url || !url.trim()) {
        return {
            isValid: false,
            errorMessage: 'Referral URL is required'
        }
    }

    // Normalize URL (trim and decode)
    url = url.trim()
    try {
        url = decodeURIComponent(url)
    } catch {
        // If decoding fails, continue with original
    }

    // Check for parser ambiguities (security check)
    if (url.includes('@')) {
        return {
            isValid: false,
            errorMessage: 'Invalid URL format: @ symbol not allowed'
        }
    }

    if (url.includes('\\')) {
        return {
            isValid: false,
            errorMessage: 'Invalid URL format: backslashes not allowed'
        }
    }

    // Check for multiple slashes after protocol
    if (url.match(/https?:\/\/\/+/)) {
        return {
            isValid: false,
            errorMessage: 'Invalid URL format: multiple slashes detected'
        }
    }

    try {
        const parsed = new URL(url)

        // Validate scheme (must be HTTPS)
        if (parsed.protocol !== 'https:') {
            return {
                isValid: false,
                errorMessage: 'Only HTTPS URLs are allowed for security'
            }
        }

        // Validate domain (whitelist approach)
        let domain = parsed.hostname.toLowerCase()

        // Check for IP addresses (not allowed)
        if (/^\d+\.\d+\.\d+\.\d+$/.test(domain)) {
            return {
                isValid: false,
                errorMessage: 'IP addresses not allowed. Use domain name'
            }
        }

        // Check against whitelist
        if (domain !== 'partners.deriv.com') {
            return {
                isValid: false,
                errorMessage: 'Only Deriv partner links (partners.deriv.com) are allowed'
            }
        }

        // Validate path
        if (parsed.pathname !== '/rx') {
            return {
                isValid: false,
                errorMessage: 'Invalid path. Expected: /rx'
            }
        }

        // Validate query parameters (must contain sidc or sidi)
        const params = new URLSearchParams(parsed.search)
        const hasRequiredParam = params.has('sidc') || params.has('sidi')

        if (!hasRequiredParam) {
            return {
                isValid: false,
                errorMessage: 'Missing required parameter: sidc or sidi'
            }
        }

        // Validate no URL fragments
        if (parsed.hash) {
            return {
                isValid: false,
                errorMessage: 'URL fragments (#) are not allowed'
            }
        }

        // All checks passed
        return {
            isValid: true,
            errorMessage: ''
        }

    } catch (error) {
        return {
            isValid: false,
            errorMessage: 'Invalid URL format'
        }
    }
}

