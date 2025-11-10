import { eventBus } from '@/lib/event'

import { TEvents } from '@/lib/event'
import { useEffect, useMemo, useState } from 'react'

import Spinner from '@/components/ui/Spinner'

export default function ToolcallProgressUpdate({
  sessionId,
}: {
  sessionId: string
}) {
  const [progress, setProgress] = useState('')
  const [imageProgress, setImageProgress] =
    useState<TEvents['Socket::Session::ImageGenerationProgress']['data'] | null>(
      null
    )

  useEffect(() => {
    const handleToolCallProgress = (
      data: TEvents['Socket::Session::ToolCallProgress']
    ) => {
      if (data.session_id === sessionId) {
        setProgress(data.update)
      }
    }

    eventBus.on('Socket::Session::ToolCallProgress', handleToolCallProgress)
    return () => {
      eventBus.off('Socket::Session::ToolCallProgress', handleToolCallProgress)
    }
  }, [sessionId])

  useEffect(() => {
    const handleImageGenerationProgress = (
      data: TEvents['Socket::Session::ImageGenerationProgress']
    ) => {
      if (data.session_id !== sessionId) return

      const payload = data.data ?? {}
      if (
        payload.status === 'completed' ||
        payload.progress === 100 ||
        payload.status === 'error'
      ) {
        setImageProgress(null)
        return
      }

      setImageProgress(payload)
    }

    eventBus.on(
      'Socket::Session::ImageGenerationProgress',
      handleImageGenerationProgress
    )
    return () => {
      eventBus.off(
        'Socket::Session::ImageGenerationProgress',
        handleImageGenerationProgress
      )
    }
  }, [sessionId])

  const hasUpdates = progress || imageProgress
  const secondaryLine = useMemo(() => {
    if (!imageProgress) return null
    const details: string[] = []
    if (imageProgress.status) details.push(imageProgress.status)
    if (
      typeof imageProgress.progress === 'number' &&
      !Number.isNaN(imageProgress.progress)
    ) {
      details.push(`${Math.round(imageProgress.progress)}%`)
    }
    if (imageProgress.model) {
      details.push(imageProgress.model)
    } else if (imageProgress.provider) {
      details.push(imageProgress.provider)
    }
    if (imageProgress.aspect_ratio) {
      details.push(imageProgress.aspect_ratio)
    }
    return details.length > 0 ? details.join(' · ') : null
  }, [imageProgress])

  if (!hasUpdates) return null

  return (
    <div className="flex flex-col gap-2">
      {imageProgress && (
        <div className="flex items-start gap-3 rounded-xl bg-purple-100 dark:bg-purple-500/40 px-4 py-3 text-sm text-purple-900 dark:text-purple-50">
          <Spinner size={4} />
          <div className="flex flex-col">
            <span className="font-medium">
              {imageProgress.prompt || 'Generating image…'}
            </span>
            {secondaryLine && (
              <span className="text-xs text-purple-700 dark:text-purple-100/80">
                {secondaryLine}
              </span>
            )}
          </div>
        </div>
      )}

      {progress && (
        <div className="flex items-center gap-2 bg-purple-200 dark:bg-purple-500 rounded-full px-3 py-2 text-sm text-purple-900 dark:text-purple-50">
          <Spinner size={4} />
          {progress}
        </div>
      )}
    </div>
  )
}
