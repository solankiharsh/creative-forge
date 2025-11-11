import React from 'react'
import { Button } from '@/components/ui/button'
import { useCanvas } from '@/contexts/canvas'
import { useTranslation } from 'react-i18next'
import { PhotoView } from 'react-photo-view'
import { useImageInteraction } from '@/contexts/ImageInteractionContext'

type MessageImageProps = {
  content: {
    image_url: {
      url: string
    }
    type: 'image_url'
  }
}

const MessageImage = ({ content }: MessageImageProps) => {
  const { excalidrawAPI } = useCanvas()
  const { setSelectedImage } = useImageInteraction()
  const { t } = useTranslation()

  // Extract filename from URL
  const extractFilename = (url: string): string | null => {
    try {
      // Handle different URL formats:
      // 1. Supabase URLs: https://.../canvases/filename.png
      // 2. API URLs: /api/serve_file?file_path=.../filename.png or /api/file/filename.png
      // 3. Direct paths: filename.png

      // Extract from Supabase URLs
      const supabaseMatch = url.match(/canvases\/([^/?]+)/)
      if (supabaseMatch) return supabaseMatch[1]

      // Extract from API URLs
      const apiFileMatch = url.match(/\/api\/file\/([^/?]+)/)
      if (apiFileMatch) return apiFileMatch[1]

      // Extract from serve_file query params
      const serveFileMatch = url.match(/file_path=.*?([^/]+\.(png|jpg|jpeg|gif|webp))/i)
      if (serveFileMatch) return serveFileMatch[1]

      // Extract from path ending
      const pathMatch = url.match(/([^/]+\.(png|jpg|jpeg|gif|webp))(?:\?|$)/i)
      if (pathMatch) return pathMatch[1]

      return null
    } catch {
      return null
    }
  }

  const handleImagePositioning = (elementId: string) => {
    if (excalidrawAPI) {
      excalidrawAPI.scrollToContent(elementId, { animate: true })
    }
  }

  const handleImageClick = () => {
    if (content.image_url?.url && elementId) {
      setSelectedImage({
        url: content.image_url.url,
        fileId: fileId || undefined,
        elementId: elementId,
      })
    }
  }

  // Get files and elements from Excalidraw
  const files = excalidrawAPI?.getFiles() || {}
  const elements = excalidrawAPI?.getSceneElements() || []

  // Extract filename from image URL
  const imageUrl = content.image_url?.url || ''
  const filename = extractFilename(imageUrl)

  // Try multiple strategies to find the element:
  // 1. Match by filename → fileId → elementId
  // 2. Direct URL matching in elements
  // 3. Match by filename in element fileId directly

  let fileId: string | undefined = undefined
  let elementId: string | undefined = undefined

  if (filename) {
    // Strategy 1: Find fileId by matching filename in files
    fileId = Object.keys(files).find((key) => {
      const file = files[key]
      // Check if file ID matches filename or if URL contains filename
      return key === filename ||
        (typeof file.dataURL === 'string' && extractFilename(file.dataURL) === filename) ||
        (typeof file.dataURL === 'string' && file.dataURL.includes(filename)) ||
        (typeof file.dataURL === 'string' && imageUrl.includes(key) || key.includes(filename))
    })

    // Strategy 2: If fileId found, find element by fileId
    if (fileId) {
      const imageElement = elements.find(
        (el) => el.type === 'image' && (el as any).fileId === fileId
      )
      if (imageElement) {
        elementId = imageElement.id
      }
    }

    // Strategy 3: If still no match, try to find element directly by filename in fileId
    if (!elementId) {
      const imageElement = elements.find((el) => {
        if (el.type !== 'image') return false
        const elFileId = (el as any).fileId
        return elFileId === filename ||
          (typeof elFileId === 'string' && elFileId.includes(filename))
      })
      if (imageElement) {
        elementId = imageElement.id
        fileId = (imageElement as any).fileId
      }
    }

    // Strategy 4: Try to match by URL directly in element data
    if (!elementId && fileId) {
      const file = files[fileId]
      if (file && file.dataURL) {
        // Normalize URLs for comparison
        const normalizeUrl = (url: string) => {
          return url.replace(/^https?:\/\//, '').replace(/\?.*$/, '').toLowerCase()
        }
        const normalizedImageUrl = normalizeUrl(imageUrl)
        const normalizedFileUrl = normalizeUrl(file.dataURL)

        // Find element with matching file
        const imageElement = elements.find((el) => {
          if (el.type !== 'image') return false
          const elFileId = (el as any).fileId
          return elFileId === fileId
        })
        if (imageElement && (normalizedImageUrl.includes(normalizedFileUrl) || normalizedFileUrl.includes(normalizedImageUrl))) {
          elementId = imageElement.id
        }
      }
    }
  }

  // Debug logging (only in development)
  if (process.env.NODE_ENV === 'development' && filename) {
    if (!elementId) {
      console.debug(`🔍 Image "${filename}": Not found on canvas`, {
        filename,
        imageUrl,
        filesCount: Object.keys(files).length,
        elementsCount: elements.length,
        fileIds: Object.keys(files).slice(0, 5),
        elementFileIds: elements.filter(el => el.type === 'image').map(el => (el as any).fileId).slice(0, 5),
      })
    }
  }

  // Safety check for content structure
  if (!content.image_url?.url) {
    return <div>Invalid image content</div>
  }

  return (
    <div className="w-full max-w-[400px] sm:max-w-[512px]">
      <PhotoView src={content.image_url.url}>
        <div className="relative group cursor-pointer" onClick={handleImageClick}>
          <img
            className="w-full h-auto max-h-[512px] object-contain rounded-md border border-border hover:scale-105 transition-transform duration-300 cursor-pointer"
            src={content.image_url.url}
            alt="Image"
          />

          {elementId ? (
            <Button
              variant="secondary"
              size="sm"
              className="group-hover:opacity-100 opacity-0 absolute top-2 right-2 z-10 text-xs"
              onClick={(e) => {
                e.stopPropagation()
                handleImagePositioning(elementId!)
              }}
            >
              {t('chat:messages:imagePositioning')}
            </Button>
          ) : (
            // Show why button is not available (debug info in dev mode)
            process.env.NODE_ENV === 'development' && (
              <div className="absolute top-2 right-2 z-10 opacity-0 group-hover:opacity-100 text-[10px] text-gray-500 bg-white px-1 rounded">
                Not on canvas
              </div>
            )
          )}
        </div>
      </PhotoView>
    </div>
  )
}

export default MessageImage