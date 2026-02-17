import { LLMConfig } from '@/types/types'

/**
 * Get the API base URL for backend requests
 * In development, this is typically the same origin
 * In production, it could be a different URL
 */
export function getApiBaseUrl(): string {
  // Check for explicit API URL in environment
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL
  }
  // Default to same origin (relative URLs)
  return ''
}

/**
 * Resolve a relative /api/file/ URL to the backend base URL so that in dev
 * (frontend on :5174, backend on another port) the request hits the API server.
 * Leaves other URLs unchanged.
 */
export function resolveFileUrl(url: string | undefined): string {
  if (!url) return ''
  const base = getApiBaseUrl()
  if (base && url.startsWith('/api/')) {
    return base.replace(/\/$/, '') + url
  }
  return url
}

export async function getConfigExists(): Promise<{ exists: boolean }> {
  const response = await fetch('/api/config/exists')
  return await response.json()
}

export async function getConfig(): Promise<{ [key: string]: LLMConfig }> {
  const response = await fetch('/api/config')
  return await response.json()
}

export async function updateConfig(config: {
  [key: string]: LLMConfig
}): Promise<{ status: string; message: string }> {
  const response = await fetch('/api/config', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  })
  return await response.json()
}

// Update creativeforge provider api_key after login
export async function updateCreativeForgeApiKey(token: string): Promise<void> {
  try {
    const config = await getConfig()

    if (config.creativeforge) {
      config.creativeforge.api_key = token
    }

    await updateConfig(config)
    console.log('Successfully updated creativeforge provider api_key')
  } catch (error) {
    console.error('Error updating creativeforge provider api_key:', error)
  }
}

// Clear creativeforge provider api_key after logout
export async function clearCreativeForgeApiKey(): Promise<void> {
  try {
    const config = await getConfig()

    if (config.creativeforge) {
      config.creativeforge.api_key = ''
      await updateConfig(config)
      console.log('Successfully cleared creativeforge provider api_key')
    }
  } catch (error) {
    console.error('Error clearing creativeforge provider api_key:', error)
  }
}

// Ad Generation Configuration
export interface AdGenerationConfig {
  enabled: boolean
  default_target_audience: string
  default_campaign_goal: string
  max_headlines_per_generation: number
  max_social_ads_per_generation: number
  max_big_ideas_per_generation: number
  strict_compliance_mode: boolean
  auto_compliance_check: boolean
  compliance_score_threshold: number
  max_context_memory_items: number
  context_memory_retention_days: number
  max_ab_test_variants: number
  default_test_duration_days: number
}

export interface ComplianceConfig {
  prohibited_phrases: string[]
  required_disclaimers: string[]
  compliance_safe_phrases: string[]
  scoring_thresholds: {
    green: number
    yellow: number
    red: number
  }
}

export interface DocumentProcessingConfig {
  max_file_size_mb: number
  supported_formats: string[]
  extract_key_topics: boolean
  extract_target_audience: boolean
  generate_summary: boolean
  max_summary_length: number
}

export async function getAdGenerationConfig(): Promise<AdGenerationConfig> {
  const response = await fetch('/api/ad-generation/config')
  return await response.json()
}

export async function updateAdGenerationConfig(config: Partial<AdGenerationConfig>): Promise<{ status: string; message: string }> {
  const response = await fetch('/api/ad-generation/config', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  })
  return await response.json()
}

export async function getComplianceConfig(): Promise<ComplianceConfig> {
  const response = await fetch('/api/ad-generation/compliance/config')
  return await response.json()
}

export async function updateComplianceConfig(config: Partial<ComplianceConfig>): Promise<{ status: string; message: string }> {
  const response = await fetch('/api/ad-generation/compliance/config', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  })
  return await response.json()
}

export async function getDocumentProcessingConfig(): Promise<DocumentProcessingConfig> {
  const response = await fetch('/api/ad-generation/document/config')
  return await response.json()
}

export async function updateDocumentProcessingConfig(config: Partial<DocumentProcessingConfig>): Promise<{ status: string; message: string }> {
  const response = await fetch('/api/ad-generation/document/config', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  })
  return await response.json()
}
