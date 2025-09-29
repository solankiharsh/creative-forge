/**
 * Hook for managing environment-based configuration defaults
 * 
 * This hook fetches configuration values from environment variables
 * (populated by Terraform/AWS) and provides them for auto-filling
 * the settings UI while allowing user overrides.
 */

import { useQuery } from '@tanstack/react-query'
import { useState, useCallback } from 'react'

interface EnvConfigResponse {
    success: boolean
    env_values: Record<string, string>
    provider_configs: Record<string, Record<string, string>>
    message?: string
    error?: string
}

interface ProviderConfig {
    api_key?: string
    url?: string
    bot_token?: string
    application_id?: string
    channel_id?: string
    guild_id?: string
}

export function useEnvConfig() {
    const [isAutoFillEnabled, setIsAutoFillEnabled] = useState(true)

    // Fetch environment configuration defaults
    const {
        data: envConfig,
        isLoading,
        error,
        refetch
    } = useQuery<EnvConfigResponse>({
        queryKey: ['env-config'],
        queryFn: async () => {
            const response = await fetch('/api/config/env-defaults')
            if (!response.ok) {
                throw new Error('Failed to fetch environment configuration')
            }
            return response.json()
        },
        staleTime: 5 * 60 * 1000, // Cache for 5 minutes
        retry: 2
    })

    // Get auto-fill value for a specific provider and key
    const getAutoFillValue = useCallback((provider: string, key: string): string => {
        if (!isAutoFillEnabled || !envConfig?.success) {
            return ''
        }

        const providerConfig = envConfig.provider_configs[provider]
        return providerConfig?.[key] || ''
    }, [envConfig, isAutoFillEnabled])

    // Get all auto-fill values for a provider
    const getProviderAutoFill = useCallback((provider: string): ProviderConfig => {
        if (!isAutoFillEnabled || !envConfig?.success) {
            return {}
        }

        return envConfig.provider_configs[provider] || {}
    }, [envConfig, isAutoFillEnabled])

    // Check if a provider has any auto-fill values
    const hasAutoFillValues = useCallback((provider: string): boolean => {
        if (!envConfig?.success) {
            return false
        }

        const providerConfig = envConfig.provider_configs[provider]
        return providerConfig && Object.keys(providerConfig).length > 0
    }, [envConfig])

    // Get environment value by key (for non-provider specific configs)
    const getEnvValue = useCallback((key: string): string => {
        if (!isAutoFillEnabled || !envConfig?.success) {
            return ''
        }

        return envConfig.env_values[key] || ''
    }, [envConfig, isAutoFillEnabled])

    // Merge user config with environment defaults
    const mergeWithDefaults = useCallback((userConfig: Record<string, any>): Record<string, any> => {
        if (!envConfig?.success || !isAutoFillEnabled) {
            return userConfig
        }

        const merged = { ...userConfig }

        // For each provider in environment config
        Object.entries(envConfig.provider_configs).forEach(([provider, envProviderConfig]) => {
            if (!merged[provider]) {
                merged[provider] = {}
            }

            // Only use environment values if user hasn't provided them
            Object.entries(envProviderConfig).forEach(([key, value]) => {
                if (!merged[provider][key]) {
                    merged[provider][key] = value
                }
            })
        })

        return merged
    }, [envConfig, isAutoFillEnabled])

    // Get summary of available auto-fill values
    const getAutoFillSummary = useCallback(() => {
        if (!envConfig?.success) {
            return {
                totalProviders: 0,
                totalValues: 0,
                providers: []
            }
        }

        const providers = Object.keys(envConfig.provider_configs)
        const totalValues = Object.values(envConfig.provider_configs)
            .reduce((sum, config) => sum + Object.keys(config).length, 0)

        return {
            totalProviders: providers.length,
            totalValues,
            providers
        }
    }, [envConfig])

    return {
        // Data
        envConfig: envConfig?.success ? envConfig : null,
        isLoading,
        error,

        // Auto-fill control
        isAutoFillEnabled,
        setIsAutoFillEnabled,

        // Helper functions
        getAutoFillValue,
        getProviderAutoFill,
        hasAutoFillValues,
        getEnvValue,
        mergeWithDefaults,
        getAutoFillSummary,

        // Actions
        refetch
    }
} 