import { Button } from '@/components/ui/button'
import { Hotkey } from '@/components/ui/hotkey'
import { useCanvas } from '@/contexts/canvas'
import { eventBus, TCanvasAddImagesToChatEvent } from '@/lib/event'
import { useKeyPress } from 'ahooks'
import { memo, useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { ToolInfo } from '@/api/model'

type CanvasPopbarProps = {
  selectedImages: TCanvasAddImagesToChatEvent
  position: { x: number; y: number } // Position below the image
}

const CanvasPopbar = ({ selectedImages, position }: CanvasPopbarProps) => {
  const { t } = useTranslation()
  const { excalidrawAPI } = useCanvas()
  const [showPromptBox, setShowPromptBox] = useState(false)

  const handleAddToChat = () => {
    // If only one image, show the prompt box
    if (selectedImages.length === 1) {
      setShowPromptBox(true)
    } else {
      // Multiple images: just add to chat
      eventBus.emit('Canvas::AddImagesToChat', selectedImages)
      excalidrawAPI?.updateScene({
        appState: { selectedElementIds: {} },
      })
    }
  }

  const handleGenerate = (prompt: string, selectedTool: ToolInfo | null) => {
    // Add image to chat first (already done in ImageEditPromptBox)
    // Then trigger message sending with the prompt
    if (prompt.trim()) {
      // Emit event to trigger message sending from ChatTextarea
      eventBus.emit('Canvas::ImageEditPrompt', {
        prompt,
        selectedTool,
        image: selectedImages[0],
      })
    }

    excalidrawAPI?.updateScene({
      appState: { selectedElementIds: {} },
    })
    setShowPromptBox(false)
  }

  useKeyPress(['meta.enter', 'ctrl.enter'], handleAddToChat)

  // Emit event to show prompt box at canvas level
  useEffect(() => {
    if (showPromptBox && selectedImages.length === 1) {
      const onCloseHandler = () => {
        setShowPromptBox(false)
        excalidrawAPI?.updateScene({
          appState: { selectedElementIds: {} },
        })
      }

      eventBus.emit('Canvas::ShowImageEditPrompt', {
        image: selectedImages[0],
        position,
        onClose: onCloseHandler,
        onGenerate: handleGenerate,
      })
    } else {
      eventBus.emit('Canvas::HideImageEditPrompt', {})
    }
  }, [showPromptBox, selectedImages, position, excalidrawAPI])

  return (
    <Button variant="ghost" size="sm" onClick={handleAddToChat}>
      {selectedImages.length === 1
        ? t('canvas:popbar.editImage', 'Edit Image')
        : t('canvas:popbar.addToChat')}{' '}
      <Hotkey keys={['⌘', '↩︎']} />
    </Button>
  )
}

export default memo(CanvasPopbar)
