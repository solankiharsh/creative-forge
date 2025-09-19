import { useState, useCallback } from 'react'

interface ComplianceResult {
  level: string
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
  required_disclaimers: string[]
  timestamp: string
  content_id: string
  content_type: string
}

interface ComplianceCheckOptions {
  content_type?: string
  content_id?: string
  user_id?: string
}

export function useComplianceCheck() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const checkCompliance = useCallback(async (
    content: string,
    options: ComplianceCheckOptions = {}
  ): Promise<ComplianceResult | null> => {
    if (!content.trim()) {
      setError('Content cannot be empty')
      return null
    }

    setLoading(true)
    setError(null)

    try {
      const response = await fetch('/api/compliance/check', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          content,
          content_type: options.content_type || 'general',
          content_id: options.content_id,
          user_id: options.user_id,
        }),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result = await response.json()
      return result
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error occurred'
      setError(errorMessage)
      console.error('Compliance check error:', err)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  const validateHeadlines = useCallback(async (headlines: string[]): Promise<Record<string, ComplianceResult> | null> => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch('/api/compliance/validate/headlines', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(headlines),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      return data.results
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error occurred'
      setError(errorMessage)
      console.error('Headlines validation error:', err)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  const validateSocialAds = useCallback(async (ads: any[]): Promise<Record<string, ComplianceResult> | null> => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch('/api/compliance/validate/social-ads', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(ads),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      return data.results
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error occurred'
      setError(errorMessage)
      console.error('Social ads validation error:', err)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  const validateBigIdeas = useCallback(async (ideas: any[]): Promise<Record<string, ComplianceResult> | null> => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch('/api/compliance/validate/big-ideas', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(ideas),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      return data.results
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error occurred'
      setError(errorMessage)
      console.error('Big ideas validation error:', err)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  return {
    checkCompliance,
    validateHeadlines,
    validateSocialAds,
    validateBigIdeas,
    loading,
    error,
  }
}
