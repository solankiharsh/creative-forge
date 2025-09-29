import AddProviderDialog from '@/components/settings/AddProviderDialog'
import ComfyuiSetting from '@/components/settings/ComfyuiSetting'
import CommonSetting from '@/components/settings/CommonSetting'
import CreativeForgeSetting from '@/components/settings/CreativeForgeSetting'
import { Button } from '@/components/ui/button'
import useConfigsStore from '@/stores/configs'
import { LLMConfig } from '@/types/types'
import { getConfig, updateConfig } from '@/api/config'
import { useRefreshModels } from '@/contexts/configs'
import { useEnvConfig } from '@/hooks/use-env-config'
import { Plus, Save, RefreshCw, Settings } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'

const SettingProviders = () => {
  const { t } = useTranslation()
  const { providers, setProviders } = useConfigsStore()
  const refreshModels = useRefreshModels()
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')
  const [isAddProviderDialogOpen, setIsAddProviderDialogOpen] = useState(false)

  // Environment configuration auto-fill
  const {
    envConfig,
    isAutoFillEnabled,
    setIsAutoFillEnabled,
    getAutoFillSummary,
    mergeWithDefaults,
    refetch: refetchEnvConfig
  } = useEnvConfig()

  useEffect(() => {
    const loadConfig = async () => {
      try {
        const config: { [key: string]: LLMConfig } = await getConfig()

        // Merge with environment defaults if auto-fill is enabled
        const finalConfig = isAutoFillEnabled ? mergeWithDefaults(config) : config

        setProviders(finalConfig)
      } catch (error) {
        console.error('Error loading configuration:', error)
        setErrorMessage(t('settings:messages.failedToLoad'))
      } finally {
        setIsLoading(false)
      }
    }

    loadConfig()
  }, [isAutoFillEnabled, mergeWithDefaults])

  const handleConfigChange = (key: string, newConfig: LLMConfig) => {
    setProviders({
      ...providers,
      [key]: newConfig,
    })
  }

  const handleAddProvider = (providerKey: string, newConfig: LLMConfig) => {
    setProviders({
      ...providers,
      [providerKey]: newConfig,
    })
  }

  const handleDeleteProvider = (providerKey: string) => {
    delete providers[providerKey]
    setProviders({
      ...providers,
    })
  }

  const handleSave = async () => {
    try {
      setErrorMessage('')

      const result = await updateConfig(providers)

      if (result.status === 'success') {
        toast.success(result.message)
        // Refresh models list after successful config update
        refreshModels()
      } else {
        throw new Error(result.message || 'Failed to save configuration')
      }
    } catch (error) {
      console.error('Error saving settings:', error)
      setErrorMessage(t('settings:messages.failedToSave'))
    }
  }

  const autoFillSummary = getAutoFillSummary()

  return (
    <div className="flex flex-col items-center justify-center p-4 w-full sm:pb-0 pb-10 relative">
      {/* Auto-fill Status Banner */}
      {envConfig && (
        <div className="w-full mb-4 p-3 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800 rounded-lg">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-blue-600 dark:text-blue-400" />
              <span className="text-sm font-medium text-blue-900 dark:text-blue-100">
                Environment Auto-fill: {autoFillSummary.totalValues} values available for {autoFillSummary.totalProviders} providers
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => refetchEnvConfig()}
                className="h-8 px-2 text-blue-600 hover:text-blue-700 dark:text-blue-400"
              >
                <RefreshCw className="h-3 w-3" />
              </Button>
              <Button
                variant={isAutoFillEnabled ? "default" : "outline"}
                size="sm"
                onClick={() => setIsAutoFillEnabled(!isAutoFillEnabled)}
                className="h-8 px-3 text-xs"
              >
                {isAutoFillEnabled ? 'Enabled' : 'Disabled'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {isLoading && (
        <div className="flex justify-center items-center h-32">
          <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-zinc-500"></div>
        </div>
      )}

      {!isLoading &&
        Object.keys(providers).map((key, index) => (
          <div key={key} className="w-full">
            {key === 'creativeforge' ? (
              <CreativeForgeSetting
                config={providers[key]}
                onConfigChange={handleConfigChange}
              />
            ) : key === 'comfyui' ? (
              <ComfyuiSetting
                config={providers[key]}
                onConfigChange={handleConfigChange}
              />
            ) : (
              <CommonSetting
                providerKey={key}
                config={providers[key]}
                onConfigChange={handleConfigChange}
                onDeleteProvider={handleDeleteProvider}
              />
            )}

            {index !== Object.keys(providers).length - 1 && (
              <div className="my-6 border-t bg-border" />
            )}
          </div>
        ))}

      <div className="flex fixed bottom-0 left-[calc(var(--sidebar-width))] gap-1 right-0 px-1">
        <Button onClick={handleSave} className="w-1/2" size="lg">
          <Save className="mr-2 h-6 w-6" /> {t('settings:saveSettings')}
        </Button>

        <Button
          variant="outline"
          onClick={() => setIsAddProviderDialogOpen(true)}
          className="w-1/2"
          size="lg"
        >
          <Plus className="h-6 w-6" />
          {t('settings:provider.addProvider')}
        </Button>
      </div>

      {errorMessage && (
        <div className="text-red-500 text-center mb-4">{errorMessage}</div>
      )}

      <AddProviderDialog
        open={isAddProviderDialogOpen}
        onOpenChange={setIsAddProviderDialogOpen}
        onSave={handleAddProvider}
      />
    </div>
  )
}

export default SettingProviders
