import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useCanvas } from '@/contexts/canvas'
import { cn } from '@/lib/utils'
import { Minus, Plus, Share2, Download, Scissors, Maximize } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams } from '@tanstack/react-router'
import CanvasExport from '../CanvasExport'
import ShareCanvasDialog from '../ShareCanvasDialog'
import { logger } from '@/lib/logger'
import { useImageInteraction } from '@/contexts/ImageInteractionContext'
import { eventBus } from '@/lib/event'

const CanvasViewMenu = () => {
  const { t } = useTranslation()
  const { excalidrawAPI } = useCanvas()
  const { id: canvasId } = useParams({ from: '/canvas/$id' })
  const { selectedImage, clearSelectedImage } = useImageInteraction()

  const [currentZoom, setCurrentZoom] = useState<number>(100)
  const [showShareDialog, setShowShareDialog] = useState(false)
  const [canvasName, setCanvasName] = useState('Untitled Canvas')

  const handleZoomChange = (zoom: number) => {
    excalidrawAPI?.updateScene({
      appState: {
        zoom: {
          // @ts-ignore
          value: zoom / 100,
        },
      },
    })
  }

  const handleZoomFit = () => {
    excalidrawAPI?.scrollToContent(undefined, {
      fitToContent: true,
      animate: true,
    })
  }

  const handleImageManipulation = (type: 'remove-bg' | 'upscale' | 'expand') => {
    if (!selectedImage) return

    console.log(`Image manipulation: ${type}`, selectedImage)
    // TODO: Implement image manipulation logic
    logger.logUserInteraction('image_manipulation', { type, imageUrl: selectedImage.url })
  }

  const handleAddToChat = () => {
    if (!selectedImage) return

    console.log('Adding image to chat:', selectedImage)

    // Emit the Canvas::AddImagesToChat event
    eventBus.emit('Canvas::AddImagesToChat', [
      {
        fileId: selectedImage.fileId || selectedImage.elementId || '',
        base64: selectedImage.url,
        width: selectedImage.width || 0,
        height: selectedImage.height || 0,
      }
    ])

    logger.logUserInteraction('add_image_to_chat', { imageUrl: selectedImage.url })
  }

  excalidrawAPI?.onChange((_elements, appState, _files) => {
    const zoom = (appState.zoom.value * 100).toFixed(0)
    setCurrentZoom(Number(zoom))
  })

  return (
    <>
      <div
        className={cn(
          'absolute bottom-16 right-3 flex items-center gap-1 rounded-lg p-1 z-20 transition-all duration-300 select-none text-primary/70',
          'bg-primary-foreground/55 backdrop-blur-lg',
          'hover:bg-primary-foreground/75 hover:text-primary'
        )}
      >
        {/* Image manipulation controls - only show when image is selected */}
        {selectedImage && (
          <>
            <Button
              className="size-8"
              variant="ghost"
              size="icon"
              onClick={() => handleImageManipulation('remove-bg')}
              title="Remove Background"
            >
              <Scissors className="h-4 w-4" />
            </Button>
            <Button
              className="size-8"
              variant="ghost"
              size="icon"
              onClick={() => handleImageManipulation('upscale')}
              title="Upscale"
            >
              <Maximize className="h-4 w-4" />
            </Button>
            <Button
              className="size-8"
              variant="ghost"
              size="icon"
              onClick={() => handleImageManipulation('expand')}
              title="Expand"
            >
              <Download className="h-4 w-4" />
            </Button>
            <Button
              className="size-8"
              variant="ghost"
              size="icon"
              onClick={handleAddToChat}
              title="Add to Chat"
            >
              <span className="text-xs">💬</span>
            </Button>
          </>
        )}

        {/* Share and Export buttons */}
        <Button
          className="size-8"
          variant="ghost"
          size="icon"
          onClick={() => {
            logger.logCanvasShare(canvasId, 'link')
            setShowShareDialog(true)
          }}
          title="Share"
        >
          <Share2 className="h-4 w-4" />
        </Button>
        <CanvasExport />

        {/* Zoom controls on the right */}
        <Button
          className="size-8"
          variant="ghost"
          size="icon"
          onClick={() => handleZoomChange(currentZoom - 10)}
        >
          <Minus />
        </Button>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <span className="text-sm w-10 text-center">{currentZoom}%</span>
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            {[10, 50, 100, 150, 200].map((zoom) => (
              <DropdownMenuItem key={zoom} onClick={() => handleZoomChange(zoom)}>
                {zoom}%
              </DropdownMenuItem>
            ))}
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleZoomFit}>
              {t('canvas:tool.zoomFit')}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
        <Button
          className="size-8"
          variant="ghost"
          size="icon"
          onClick={() => handleZoomChange(currentZoom + 10)}
        >
          <Plus />
        </Button>
      </div>

      {/* Share Dialog */}
      <ShareCanvasDialog
        open={showShareDialog}
        onOpenChange={setShowShareDialog}
        canvasId={canvasId}
        canvasName={canvasName}
      />
    </>
  )
}

export default CanvasViewMenu
