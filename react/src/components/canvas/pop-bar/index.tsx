import { useCanvas } from '@/contexts/canvas'
import { TCanvasAddImagesToChatEvent, eventBus } from '@/lib/event'
import {
  ExcalidrawImageElement,
  OrderedExcalidrawElement,
} from '@excalidraw/excalidraw/element/types'
import { AnimatePresence } from 'motion/react'
import { useRef, useState, useEffect } from 'react'
import CanvasPopbarContainer from './CanvasPopbarContainer'
import ImageEditPromptBox from './ImageEditPromptBox'
import { ToolInfo } from '@/api/model'

const CanvasPopbarWrapper = () => {
  const { excalidrawAPI } = useCanvas()

  const [topPos, setTopPos] = useState<{ x: number; y: number } | null>(null)
  const [bottomPos, setBottomPos] = useState<{ x: number; y: number } | null>(null)
  const [showAddToChat, setShowAddToChat] = useState(false)
  const [showMagicGenerate, setShowMagicGenerate] = useState(false)
  const [showImageManipulation, setShowImageManipulation] = useState(false)

  const selectedImagesRef = useRef<TCanvasAddImagesToChatEvent>([])
  const selectedElementsRef = useRef<OrderedExcalidrawElement[]>([])
  const [showEditPrompt, setShowEditPrompt] = useState(false)
  const [editPromptData, setEditPromptData] = useState<{
    image: TCanvasAddImagesToChatEvent[0]
    position: { x: number; y: number }
    onClose: () => void
    onGenerate: (prompt: string, selectedTool: ToolInfo | null) => void
  } | null>(null)
  const editPromptImageIdRef = useRef<string | null>(null) // Track which image is being edited

  excalidrawAPI?.onChange((elements, appState, files) => {
    const selectedIds = appState.selectedElementIds
    if (Object.keys(selectedIds).length === 0) {
      setTopPos(null)
      setBottomPos(null)
      setShowAddToChat(false)
      setShowMagicGenerate(false)
      setShowImageManipulation(false)
      // Hide edit prompt when selection is cleared
      if (showEditPrompt) {
        eventBus.emit('Canvas::HideImageEditPrompt', {})
      }
      return
    }

    const selectedCount = Object.keys(selectedIds).length

    const selectedImages = elements.filter(
      (element) => element.type === 'image' && selectedIds[element.id]
    ) as ExcalidrawImageElement[]

    // Check if the add to chat button should be shown: selected image elements
    const hasSelectedImages = selectedImages.length > 0
    setShowAddToChat(hasSelectedImages)

    // Check if the selected count is greater than 2
    setShowMagicGenerate(selectedCount >= 2)

    // Show image manipulation toolbar for single image selection
    setShowImageManipulation(selectedImages.length === 1 && selectedCount === 1)

    // If there are no selected images and the selected count is less than 2, hide the pop-up
    if (!hasSelectedImages && selectedCount < 2 && !showImageManipulation) {
      setTopPos(null)
      setBottomPos(null)
      return
    }

    // Process the selected image data
    selectedImagesRef.current = selectedImages
      .filter((image) => image.fileId)
      .map((image) => {
        const file = files[image.fileId!]
        const isBase64 = file.dataURL.startsWith('data:')
        const id = isBase64 ? file.id : file.dataURL.split('/').at(-1)!

        // If it's already a data URL, use it directly
        // Otherwise, we'll need to convert the URL to base64 in the handler
        const imageUrl = file.dataURL.startsWith('data:')
          ? file.dataURL
          : file.dataURL.startsWith('http')
            ? file.dataURL
            : `${window.location.origin}${file.dataURL}`

        return {
          fileId: id,
          base64: imageUrl,
          width: image.width,
          height: image.height,
        }
      })

    // Process the selected element data
    selectedElementsRef.current = elements.filter(
      (element) => selectedIds[element.id] && element.index !== null
    ) as OrderedExcalidrawElement[]

    // Calculate positions: top (above image) and bottom (below image)
    let centerX: number
    let topY: number
    let bottomY: number

    if (hasSelectedImages) {
      // Calculate the position based on the selected images
      centerX =
        selectedImages.reduce((acc, image) => acc + image.x + image.width / 2, 0) /
        selectedImages.length

      topY = selectedImages.reduce(
        (acc, image) => Math.min(acc, image.y),
        Number.POSITIVE_INFINITY
      )

      bottomY = selectedImages.reduce(
        (acc, image) => Math.max(acc, image.y + image.height),
        Number.NEGATIVE_INFINITY
      )
    } else {
      // Calculate the position based on all selected elements
      const selectedElements = elements.filter((element) => selectedIds[element.id])

      centerX =
        selectedElements.reduce(
          (acc, element) => acc + element.x + (element.width || 0) / 2,
          0
        ) / selectedElements.length

      topY = selectedElements.reduce(
        (acc, element) => Math.min(acc, element.y),
        Number.POSITIVE_INFINITY
      )

      bottomY = selectedElements.reduce(
        (acc, element) => Math.max(acc, element.y + (element.height || 0)),
        Number.NEGATIVE_INFINITY
      )
    }

    const scrollX = appState.scrollX
    const scrollY = appState.scrollY
    const zoom = appState.zoom.value
    const offsetX = (scrollX + centerX) * zoom
    const topOffsetY = (scrollY + topY) * zoom
    const bottomOffsetY = (scrollY + bottomY) * zoom

    setTopPos(showImageManipulation ? { x: offsetX, y: topOffsetY } : null)
    // Only show bottom button if edit prompt is not automatically shown
    setBottomPos((showAddToChat || showMagicGenerate) && !(selectedImages.length === 1 && selectedCount === 1) ? { x: offsetX, y: bottomOffsetY } : null)

    // Automatically show edit prompt box when a single image is selected
    if (selectedImages.length === 1 && selectedCount === 1 && selectedImagesRef.current.length > 0) {
      const imageData = selectedImagesRef.current[0]
      const currentImageId = imageData.fileId

      // Show edit prompt automatically if not already showing for this image
      if (editPromptImageIdRef.current !== currentImageId) {
        editPromptImageIdRef.current = currentImageId
        eventBus.emit('Canvas::ShowImageEditPrompt', {
          image: imageData,
          position: { x: offsetX, y: bottomOffsetY },
          onClose: () => {
            editPromptImageIdRef.current = null
            eventBus.emit('Canvas::HideImageEditPrompt', {})
          },
          onGenerate: (prompt: string, selectedTool: ToolInfo | null) => {
            // Emit event to trigger message sending from ChatTextarea
            eventBus.emit('Canvas::ImageEditPrompt', {
              prompt,
              selectedTool,
              image: imageData,
            })
            editPromptImageIdRef.current = null
            eventBus.emit('Canvas::HideImageEditPrompt', {})
          },
        })
      } else if (editPromptData && editPromptImageIdRef.current === currentImageId) {
        // Update both image and position if already showing (image might have changed)
        setEditPromptData({
          ...editPromptData,
          image: imageData, // Update image data to reflect the currently selected image
          position: { x: offsetX, y: bottomOffsetY },
        })
      }
    } else if (editPromptImageIdRef.current !== null && (selectedImages.length !== 1 || selectedCount !== 1)) {
      // Hide edit prompt if selection changes (multiple images or no images)
      editPromptImageIdRef.current = null
      eventBus.emit('Canvas::HideImageEditPrompt', {})
    }
  })

  // Listen for edit prompt events
  useEffect(() => {
    const handleShowEditPrompt = (data: {
      image: TCanvasAddImagesToChatEvent[0]
      position: { x: number; y: number }
      onClose: () => void
      onGenerate: (prompt: string, selectedTool: ToolInfo | null) => void
    }) => {
      setEditPromptData(data)
      setShowEditPrompt(true)
    }

    const handleHideEditPrompt = () => {
      setShowEditPrompt(false)
      setEditPromptData(null)
      editPromptImageIdRef.current = null
    }

    eventBus.on('Canvas::ShowImageEditPrompt', handleShowEditPrompt)
    eventBus.on('Canvas::HideImageEditPrompt', handleHideEditPrompt)

    return () => {
      eventBus.off('Canvas::ShowImageEditPrompt', handleShowEditPrompt)
      eventBus.off('Canvas::HideImageEditPrompt', handleHideEditPrompt)
    }
  }, [])

  return (
    <div className='absolute left-0 bottom-0 w-full h-full z-20 pointer-events-none'>
      <AnimatePresence>
        {(topPos || bottomPos) && (showAddToChat || showMagicGenerate || showImageManipulation) && (
          <CanvasPopbarContainer
            topPos={topPos}
            bottomPos={bottomPos}
            selectedImages={selectedImagesRef.current}
            selectedElements={selectedElementsRef.current}
            showAddToChat={showAddToChat}
            showMagicGenerate={showMagicGenerate}
            showImageManipulation={showImageManipulation}
          />
        )}
      </AnimatePresence>

      {/* Image Edit Prompt Box - Rendered at canvas level */}
      {showEditPrompt && editPromptData && (
        <ImageEditPromptBox
          key={editPromptData.image.fileId} // Force re-render when image changes
          image={editPromptData.image}
          position={editPromptData.position}
          onClose={editPromptData.onClose}
          onGenerate={editPromptData.onGenerate}
        />
      )}
    </div>
  )
}

export default CanvasPopbarWrapper
