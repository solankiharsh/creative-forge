import { LLMConfig } from '@/types/types'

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
