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
  console.log('🔍 MessageImage: Rendering with content:', content)
  console.log('🔍 MessageImage: Content type:', typeof content)
  console.log('🔍 MessageImage: Content keys:', Object.keys(content || {}))
  console.log('🔍 MessageImage: content.image_url:', content.image_url)

  const { excalidrawAPI } = useCanvas()
  const { setSelectedImage } = useImageInteraction()
  const files = excalidrawAPI?.getFiles()
  const filesArray = Object.keys(files || {}).map((key) => ({
    id: key,
    url: files![key].dataURL,
  }))

  const { t } = useTranslation()

  const handleImagePositioning = (id: string) => {
    excalidrawAPI?.scrollToContent(id, { animate: true })
  }

  const handleImageClick = () => {
    if (content.image_url?.url) {
      setSelectedImage({
        url: content.image_url.url,
        fileId: id,
        elementId: id,
      })
    }
  }

  const id = filesArray.find((file) =>
    content.image_url?.url?.includes(file.url)
  )?.id

  // Safety check for content structure
  if (!content.image_url?.url) {
    console.log('🔍 MessageImage: Missing image_url.url, content:', content)
    return <div>Invalid image content</div>
  }

  return (
    <div className="w-full max-w-[140px]">
      <PhotoView src={content.image_url.url}>
        <div className="relative group cursor-pointer" onClick={handleImageClick}>
          <img
            className="w-full h-auto max-h-[140px] object-cover rounded-md border border-border hover:scale-105 transition-transform duration-300 cursor-pointer"
            src={content.image_url.url}
            alt="Image"
          />

          {id && (
            <Button
              variant="secondary"
              size="sm"
              className="group-hover:opacity-100 opacity-0 absolute top-2 right-2 z-10 text-xs"
              onClick={(e) => {
                e.stopPropagation()
                handleImagePositioning(id)
              }}
            >
              {t('chat:messages:imagePositioning')}
            </Button>
          )}
        </div>
      </PhotoView>
    </div>
  )
}

export default MessageImage