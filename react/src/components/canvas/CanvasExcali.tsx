import { saveCanvas } from '@/api/canvas'
import { resolveFileUrl } from '@/api/config'
import { getFileServiceUrl } from '@/api/settings'
import { useCanvas } from '@/contexts/canvas'
import useDebounce from '@/hooks/use-debounce'
import { useTheme } from '@/hooks/use-theme'
import { eventBus } from '@/lib/event'
import * as ISocket from '@/types/socket'
import { CanvasData } from '@/types/types'
import { convertCanvasFileUrls } from '@/utils/fileUrlConverter'
import { Excalidraw, convertToExcalidrawElements } from '@excalidraw/excalidraw'
import {
  ExcalidrawImageElement,
  ExcalidrawEmbeddableElement,
  OrderedExcalidrawElement,
  Theme,
  NonDeleted,
} from '@excalidraw/excalidraw/element/types'
import '@excalidraw/excalidraw/index.css'
import {
  AppState,
  BinaryFileData,
  BinaryFiles,
  ExcalidrawInitialDataState,
} from '@excalidraw/excalidraw/types'
import { useCallback, useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { VideoElement } from './VideoElement'

import '@/assets/style/canvas.css'

type LastImagePosition = {
  x: number
  y: number
  width: number
  height: number
  col: number // col index
}

type CanvasExcaliProps = {
  canvasId: string
  initialData?: ExcalidrawInitialDataState
}

const CanvasExcali: React.FC<CanvasExcaliProps> = ({
  canvasId,
  initialData,
}) => {
  const { excalidrawAPI, setExcalidrawAPI } = useCanvas()

  const { i18n } = useTranslation()


  // Immediate handler for UI updates (no debounce)
  const handleSelectionChange = (
    elements: Readonly<OrderedExcalidrawElement[]>,
    appState: AppState
  ) => {
    if (!appState) return

    // Check if any selected element is embeddable type
    const selectedElements = elements.filter((element) =>
      appState.selectedElementIds[element.id]
    )
    const hasEmbeddableSelected = selectedElements.some(
      (element) => element.type === 'embeddable'
    )

    // Toggle CSS class to hide/show left panel immediately
    const excalidrawContainer = document.querySelector('.excalidraw')
    if (excalidrawContainer) {
      if (hasEmbeddableSelected) {
        excalidrawContainer.classList.add('hide-left-panel')
      } else {
        excalidrawContainer.classList.remove('hide-left-panel')
      }
    }
  }

  // Debounced handler for saving (performance optimization)
  const handleSave = useDebounce(
    (
      elements: Readonly<OrderedExcalidrawElement[]>,
      appState: AppState,
      files: BinaryFiles
    ) => {
      if (elements.length === 0 || !appState) {
        return
      }

      // 🔒 FIX: Clean up elements with error status that have valid fileIds
      // This prevents the frontend from saving broken placeholder data
      const cleanedElements = elements.map((element) => {
        // Only fix image elements with error status that have valid fileIds
        if (
          element.type === 'image' &&
          (element as any).status === 'error' &&
          element.fileId &&
          files[element.fileId]
        ) {
          console.log(`🔧 Fixing element ${element.id} with error status but valid fileId`)
          // Create a cleaned copy of the element
          const cleaned: any = { ...element }
          cleaned.status = 'saved'
          cleaned.updated = Date.now()

          // Remove placeholder-specific fields
          delete cleaned.points
          delete cleaned.lastCommittedPoint
          delete cleaned.startBinding
          delete cleaned.endBinding
          delete cleaned.startArrowhead
          delete cleaned.endArrowhead

          // Remove customData
          delete cleaned.customData

          // Fix backgroundColor and roughness
          if (cleaned.backgroundColor === '#f0f0f0') {
            cleaned.backgroundColor = 'transparent'
          }
          if (cleaned.roughness === 1) {
            cleaned.roughness = 0
          }

          return cleaned
        }
        return element
      })

      const data: CanvasData = {
        elements: cleanedElements,
        appState: {
          ...appState,
          collaborators: undefined!,
        },
        files,
      }

      let thumbnail = ''
      // First try to find a video element
      const latestVideo = elements
        .filter((element) => element.type === 'embeddable' && element.link &&
          (element.link.includes('.mp4') || element.link.includes('.webm') || element.link.includes('.ogg')))
        .sort((a, b) => b.updated - a.updated)[0]

      if (latestVideo) {
        thumbnail = latestVideo.link!
        console.log('🎥 Canvas thumbnail set to video:', thumbnail)
      } else {
        // Fallback to image element
        const latestImage = elements
          .filter((element) => element.type === 'image')
          .sort((a, b) => b.updated - a.updated)[0]
        if (latestImage) {
          const file = files[latestImage.fileId!]
          if (file) {
            thumbnail = file.dataURL
            console.log('🖼️ Canvas thumbnail set to image:', thumbnail)
          }
        }
      }

      saveCanvas(canvasId, { data, thumbnail })
    },
    1000
  )

  // Combined handler that calls both immediate and debounced functions
  const handleChange = (
    elements: Readonly<OrderedExcalidrawElement[]>,
    appState: AppState,
    files: BinaryFiles
  ) => {
    // Immediate UI updates
    handleSelectionChange(elements, appState)
    // Debounced save operation
    handleSave(elements, appState, files)
  }

  const lastImagePosition = useRef<LastImagePosition | null>(
    localStorage.getItem('excalidraw-last-image-position')
      ? JSON.parse(localStorage.getItem('excalidraw-last-image-position')!)
      : null
  )
  const { theme } = useTheme()

  // Add custom class name to apply our CSS fixes
  const excalidrawClassName = `excalidraw-custom ${theme === 'dark' ? 'excalidraw-dark-fix' : ''}`

  // Use custom theme setting in dark mode to avoid using default filter
  // This ensures colors display correctly in dark mode
  const customTheme = theme === 'dark' ? 'light' : theme

  // Set dark mode background color when component mounts and theme changes
  useEffect(() => {
    if (excalidrawAPI && theme === 'dark') {
      // Set dark background but keep light theme to avoid color inversion
      excalidrawAPI.updateScene({
        appState: {
          viewBackgroundColor: '#121212',
        }
      })
    } else if (excalidrawAPI && theme === 'light') {
      // Restore light background
      excalidrawAPI.updateScene({
        appState: {
          viewBackgroundColor: '#ffffff',
        }
      })
    }
  }, [excalidrawAPI, theme])

  const addImageToExcalidraw = useCallback(
    async (imageElement: ExcalidrawImageElement, file: BinaryFileData) => {
      if (!excalidrawAPI) return

      // Get current canvas elements to add new element
      const currentElements = excalidrawAPI.getSceneElements()

      excalidrawAPI.addFiles([file])

      console.log('👇 Adding new image element to canvas:', imageElement.id)
      console.log('👇 Image element properties:', {
        id: imageElement.id,
        type: imageElement.type,
        locked: imageElement.locked,
        groupIds: imageElement.groupIds,
        isDeleted: imageElement.isDeleted,
        x: imageElement.x,
        y: imageElement.y,
        width: imageElement.width,
        height: imageElement.height,
      })

      // Ensure image is not locked and can be manipulated
      const unlockedImageElement = {
        ...imageElement,
        locked: false,
        groupIds: [],
        isDeleted: false,
      }

      excalidrawAPI.updateScene({
        elements: [...(currentElements || []), unlockedImageElement],
      })

      localStorage.setItem(
        'excalidraw-last-image-position',
        JSON.stringify(lastImagePosition.current)
      )
    },
    [excalidrawAPI]
  )

  const addVideoEmbed = useCallback(
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    async (elementData: any, videoSrc: string) => {
      if (!excalidrawAPI) return

      // Function to create video element with given dimensions
      const createVideoElement = (finalWidth: number, finalHeight: number) => {
        console.log('👇 Video element properties:', {
          id: elementData.id,
          type: elementData.type,
          locked: elementData.locked,
          groupIds: elementData.groupIds,
          isDeleted: elementData.isDeleted,
          x: elementData.x,
          y: elementData.y,
          width: elementData.width,
          height: elementData.height,
        })

        const videoElements = convertToExcalidrawElements([
          {
            type: 'embeddable',
            id: elementData.id,
            x: elementData.x,
            y: elementData.y,
            width: elementData.width,
            height: elementData.height,
            link: videoSrc,
            // Add required basic style properties
            strokeColor: '#000000',
            backgroundColor: 'transparent',
            fillStyle: 'solid',
            strokeWidth: 1,
            strokeStyle: 'solid',
            roundness: null,
            roughness: 1,
            opacity: 100,
            // Add required transform properties
            angle: 0,
            seed: Math.random(),
            version: 1,
            versionNonce: Math.random(),
            // Add required state properties
            locked: false,
            isDeleted: false,
            groupIds: [],
            // Add binding box properties
            boundElements: [],
            updated: Date.now(),
            // Add required index and frame ID properties
            frameId: null,
            index: null, // Add missing index property
            // Add custom data properties
            customData: {},
          },
        ])

        console.log('👇 Converted video elements:', videoElements)

        const currentElements = excalidrawAPI.getSceneElements()
        const newElements = [...currentElements, ...videoElements]

        console.log(
          '👇 Updating scene with elements count:',
          newElements.length
        )

        excalidrawAPI.updateScene({
          elements: newElements,
        })

        console.log(
          '👇 Added video embed element:',
          videoSrc,
          `${elementData.width}x${elementData.height}`
        )
      }

      // If dimensions are provided, use them directly
      if (elementData.width && elementData.height) {
        createVideoElement(elementData.width, elementData.height)
        return
      }

      // Otherwise, try to get video's natural dimensions
      const video = document.createElement('video')
      video.crossOrigin = 'anonymous'

      video.onloadedmetadata = () => {
        const videoWidth = video.videoWidth
        const videoHeight = video.videoHeight

        if (videoWidth && videoHeight) {
          // Scale down if video is too large (max 800px width)
          const maxWidth = 800
          let finalWidth = videoWidth
          let finalHeight = videoHeight

          if (videoWidth > maxWidth) {
            const scale = maxWidth / videoWidth
            finalWidth = maxWidth
            finalHeight = videoHeight * scale
          }

          createVideoElement(finalWidth, finalHeight)
        } else {
          // Fallback to default dimensions
          createVideoElement(320, 180)
        }
      }

      video.onerror = () => {
        console.warn('Could not load video metadata, using default dimensions')
        createVideoElement(320, 180)
      }

      // Resolve relative /api/file/ so metadata request hits backend in dev
      video.src = resolveFileUrl(videoSrc)
    },
    [excalidrawAPI]
  )

  const renderEmbeddable = useCallback(
    (element: NonDeleted<ExcalidrawEmbeddableElement>, appState: AppState) => {
      const { link } = element

      // Check if this is a video URL
      if (
        link &&
        (link.includes('.mp4') ||
          link.includes('.webm') ||
          link.includes('.ogg') ||
          link.startsWith('blob:') ||
          link.includes('video'))
      ) {
        // Resolve relative /api/file/ to backend URL so dev (Vite :5174) hits API server
        return (
          <VideoElement
            src={resolveFileUrl(link)}
            width={element.width}
            height={element.height}
          />
        )
      }

      console.log('👇 Not a video URL, returning null for:', link)
      // Return null for non-video embeds to use default rendering
      return null
    },
    []
  )

  const handleImageGenerated = useCallback(
    (imageData: ISocket.SessionImageGeneratedEvent) => {
      console.log('👇 CanvasExcali received image_generated event:', {
        canvas_id: imageData.canvas_id,
        current_canvas_id: canvasId,
        element_id: imageData.element?.id,
        element_position: imageData.element ? `(${imageData.element.x}, ${imageData.element.y})` : 'N/A',
        element_size: imageData.element ? `${imageData.element.width}x${imageData.element.height}` : 'N/A',
        file_id: imageData.file?.id,
        image_url: imageData.image_url?.substring(0, 100),
      })

      // Only handle if it's for this canvas
      if (imageData.canvas_id !== canvasId) {
        console.log(`⚠️ Image canvas_id (${imageData.canvas_id}) doesn't match current canvas (${canvasId}), ignoring`)
        return
      }

      // Check if this is actually a video generation event that got mislabeled
      if (imageData.file?.mimeType?.startsWith('video/')) {
        console.log(
          '⚠️ This appears to be a video, not an image. Ignoring in image handler.'
        )
        return
      }

      // Validate element data
      if (!imageData.element) {
        console.error('❌ Image element data is missing!')
        return
      }

      if (!imageData.file) {
        console.error('❌ Image file data is missing!')
        return
      }

      console.log('✅ Adding image to Excalidraw canvas...')
      try {
        addImageToExcalidraw(imageData.element, imageData.file)
        console.log('✅ Image successfully added to Excalidraw')
      } catch (error) {
        console.error('❌ Error adding image to Excalidraw:', error)
      }
    },
    [addImageToExcalidraw, canvasId]
  )

  const handleVideoGenerated = useCallback(
    (videoData: ISocket.SessionVideoGeneratedEvent) => {
      console.log('👇 CanvasExcali received video_generated:', videoData)

      // Only handle if it's for this canvas
      if (videoData.canvas_id !== canvasId) {
        console.log('👇 Video not for this canvas, ignoring')
        return
      }

      // Create video embed element using the video URL
      addVideoEmbed(videoData.element, videoData.video_url)
    },
    [addVideoEmbed, canvasId]
  )

  const handlePlaceholderCreated = useCallback(
    (placeholderData: ISocket.SessionImagePlaceholderCreatedEvent) => {
      console.log('🎨 CanvasExcali received placeholder_created event:', {
        canvas_id: placeholderData.canvas_id,
        element_id: placeholderData.element?.id,
        original_element_id: placeholderData.original_element_id,
      })

      if (placeholderData.canvas_id !== canvasId) {
        console.log(`⚠️ Placeholder canvas_id (${placeholderData.canvas_id}) doesn't match current canvas (${canvasId}), ignoring`)
        return
      }

      if (!placeholderData.element || !placeholderData.file) {
        console.error('❌ Placeholder element or file data is missing!')
        return
      }

      // Add placeholder with blur effect and loading animation
      // The placeholder uses the original image but will be blurred via CSS
      try {
        addImageToExcalidraw(placeholderData.element, placeholderData.file)
        console.log('✅ Placeholder added to Excalidraw with loading state')

        // Apply blur and loading animation via CSS
        // This will be handled by Excalidraw's custom rendering or CSS classes
        setTimeout(() => {
          const element = document.querySelector(`[data-id="${placeholderData.element.id}"]`)
          if (element) {
            element.classList.add('image-placeholder-loading')
          }
        }, 100)
      } catch (error) {
        console.error('❌ Error adding placeholder to Excalidraw:', error)
      }
    },
    [addImageToExcalidraw, canvasId]
  )

  const handlePlaceholderUpdated = useCallback(
    (updateData: ISocket.SessionImagePlaceholderUpdatedEvent) => {
      console.log('🔄 CanvasExcali received placeholder_updated event:', {
        canvas_id: updateData.canvas_id,
        placeholder_element_id: updateData.placeholder_element_id,
        new_file_id: updateData.file?.id,
      })

      if (updateData.canvas_id !== canvasId) {
        console.log(`⚠️ Update canvas_id (${updateData.canvas_id}) doesn't match current canvas (${canvasId}), ignoring`)
        return
      }

      if (!updateData.element || !updateData.file) {
        console.error('❌ Updated element or file data is missing!')
        return
      }

      // Update the placeholder element with the new image
      if (!excalidrawAPI) return

      try {
        const currentElements = excalidrawAPI.getSceneElements()
        const placeholderElement = currentElements.find(
          (el) => el.id === updateData.placeholder_element_id
        )

        if (placeholderElement && placeholderElement.type === 'image') {
          // Update the file
          excalidrawAPI.addFiles([updateData.file])

          // Update the element to use the new file
          const updatedElements = currentElements.map((el) => {
            if (el.id === updateData.placeholder_element_id) {
              return {
                ...el,
                ...updateData.element,
                fileId: updateData.file.id as any,
              }
            }
            return el
          })

          excalidrawAPI.updateScene({ elements: updatedElements })

          // Remove loading class
          setTimeout(() => {
            const element = document.querySelector(`[data-id="${updateData.placeholder_element_id}"]`)
            if (element) {
              element.classList.remove('image-placeholder-loading')
            }
          }, 100)

          console.log('✅ Placeholder updated with new image')
        } else {
          console.warn('⚠️ Placeholder element not found, adding as new image')
          addImageToExcalidraw(updateData.element, updateData.file)
        }
      } catch (error) {
        console.error('❌ Error updating placeholder:', error)
      }
    },
    [addImageToExcalidraw, canvasId, excalidrawAPI]
  )

  const handleMaterialAddToChat = useCallback(
    (files: Array<{
      filePath: string
      fileName: string
      fileType: string
      width?: number
      height?: number
    }>) => {
      console.log('👇 CanvasExcali received Material::AddImagesToChat:', files)

      files.forEach((file) => {
        if (file.fileType === 'image') {
          // Create image element for canvas
          const imageElement = {
            type: 'image' as const,
            id: `image_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
            x: Math.random() * 200 + 100, // Random position
            y: Math.random() * 200 + 100,
            width: file.width || 200,
            height: file.height || 200,
            angle: 0,
            strokeColor: '#000000',
            backgroundColor: 'transparent',
            fillStyle: 'solid' as const,
            strokeWidth: 1,
            strokeStyle: 'solid' as const,
            roughness: 1,
            opacity: 100,
            groupIds: [],
            frameId: null,
            scale: [1, 1] as [number, number],
            isDeleted: false,
            boundElements: null,
            updated: 1,
            link: null,
            locked: false,
            roundness: null,
            seed: Math.floor(Math.random() * 1000000),
            versionNonce: Math.floor(Math.random() * 1000000),
            version: 1,
            index: 'a0' as any,
            fileId: null as any,
            status: 'saved' as const,
            crop: null,
          } as ExcalidrawImageElement

          // Create file data for the image
          const fileData: BinaryFileData = {
            id: imageElement.id as any,
            mimeType: 'image/png', // Default mime type
            dataURL: (file.filePath.startsWith('http') ? file.filePath : getFileServiceUrl(file.filePath)) as any,
            created: Date.now(),
          }

          addImageToExcalidraw(imageElement, fileData)
        } else if (file.fileType === 'video') {
          // Handle video files - you can implement video handling here
          console.log('👇 Video file added to chat:', file)
        }
      })
    },
    [addImageToExcalidraw]
  )

  useEffect(() => {
    eventBus.on('Socket::Session::ImageGenerated', handleImageGenerated)
    eventBus.on('Socket::Session::VideoGenerated', handleVideoGenerated)
    eventBus.on('Socket::Session::ImagePlaceholderCreated', handlePlaceholderCreated)
    eventBus.on('Socket::Session::ImagePlaceholderUpdated', handlePlaceholderUpdated)
    eventBus.on('Material::AddImagesToChat', handleMaterialAddToChat)
    return () => {
      eventBus.off('Socket::Session::ImageGenerated', handleImageGenerated)
      eventBus.off('Socket::Session::VideoGenerated', handleVideoGenerated)
      eventBus.off('Socket::Session::ImagePlaceholderCreated', handlePlaceholderCreated)
      eventBus.off('Socket::Session::ImagePlaceholderUpdated', handlePlaceholderUpdated)
      eventBus.off('Material::AddImagesToChat', handleMaterialAddToChat)
    }
  }, [handleImageGenerated, handleVideoGenerated, handlePlaceholderCreated, handlePlaceholderUpdated, handleMaterialAddToChat])

  return (
    <Excalidraw
      theme={customTheme as Theme}
      langCode={i18n.language}

      excalidrawAPI={(api) => {
        setExcalidrawAPI(api)
      }}
      onChange={handleChange}
      initialData={() => {
        if (!initialData) return null

        // Create a deep copy to avoid mutating original data
        const data = {
          ...initialData,
          appState: initialData.appState ? {
            ...initialData.appState,
            collaborators: undefined!,
          } : undefined,
          elements: initialData.elements ? [...initialData.elements] : undefined,
          files: initialData.files ? { ...initialData.files } : undefined,
        }

        console.log('👇initialData', data)

        // Convert localhost URLs to relative URLs to prevent Mixed Content errors
        if (data.files) {
          data.files = convertCanvasFileUrls(data.files)
          console.log('✅ Converted canvas file URLs to relative URLs')
        }

        // Basic cleanup: Fix elements with error status or placeholder structure
        if (data.elements) {
          const cleanedElements = data.elements.map((element: any) => {
            if (
              element.type === 'image' &&
              (element.status === 'error' ||
                element.points ||
                element.customData?.isPlaceholder ||
                element.backgroundColor === '#f0f0f0' ||
                element.roughness === 1)
            ) {
              const cleaned: any = { ...element }
              cleaned.status = 'saved'
              cleaned.updated = Date.now()
              delete cleaned.points
              delete cleaned.lastCommittedPoint
              delete cleaned.startBinding
              delete cleaned.endBinding
              delete cleaned.startArrowhead
              delete cleaned.endArrowhead
              delete cleaned.customData
              if (cleaned.backgroundColor === '#f0f0f0') {
                cleaned.backgroundColor = 'transparent'
              }
              if (cleaned.roughness === 1) {
                cleaned.roughness = 0
              }
              return cleaned
            }
            return element
          })
          data.elements = cleanedElements
        }

        return data
      }}
      renderEmbeddable={renderEmbeddable}
      // Allow all URLs for embeddable content
      validateEmbeddable={(url: string) => {
        console.log('👇 Validating embeddable URL:', url)
        // Allow all URLs - return true for everything
        return true
      }}
      // Ensure interactive mode is enabled
      viewModeEnabled={false}
      zenModeEnabled={false}
      // Allow element manipulation
      onPointerUpdate={(payload) => {
        // Minimal logging - only log significant pointer events
        if (payload.button === 'down' && Math.random() < 0.05) {
          // console.log('👇 Pointer down on:', payload.pointer.x, payload.pointer.y)
        }
      }}
    />
  )
}

export { CanvasExcali }
export default CanvasExcali
