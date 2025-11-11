import { ToolResultMessage } from '@/types/types'
import { AnimatePresence, motion } from 'motion/react'
import Markdown from '../Markdown'

type ToolCallContentProps = {
  expandingToolCalls: string[]
  message: ToolResultMessage
}

export const ToolCallContent: React.FC<ToolCallContentProps> = ({
  expandingToolCalls,
  message,
}) => {
  console.log('🔍 ToolCallContent: Rendering with message:', message)
  console.log('🔍 ToolCallContent: message.content type:', typeof message.content)
  console.log('🔍 ToolCallContent: message.content:', message.content)

  const isExpanded = expandingToolCalls.includes(message.tool_call_id)

  // Safety check for content type
  if (typeof message.content === 'string' && message.content.includes('<hide_in_user_ui>')) {
    return null
  }

  return (
    <AnimatePresence>
      {isExpanded && (
        <motion.div
          initial={{ opacity: 0, y: -5, height: 0 }}
          animate={{ opacity: 1, y: 0, height: 'auto' }}
          exit={{ opacity: 0, y: -5, height: 0 }}
          layout
          transition={{ duration: 0.2, ease: 'easeOut' }}
          className="p-3 bg-muted rounded-lg"
        >
          <Markdown>{typeof message.content === 'string' ? message.content : JSON.stringify(message.content)}</Markdown>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

const ToolCallContentV2: React.FC<{ content: string }> = ({ content }) => {
  if (typeof content === 'string' && content.includes('<hide_in_user_ui>')) {
    return null
  }

  // Extract image URL and image_id from result text for image generation tools
  const extractImageFromResult = (text: string): { imageUrl?: string; imageId?: string; markdown?: string } => {
    // Pattern 1: image_id: filename.jpg in markdown format ![image_id: filename](url)
    const markdownImageMatch = text.match(/!\[image_id:\s*([^\]]+)\]\(([^)]+)\)/)
    if (markdownImageMatch) {
      return {
        imageUrl: markdownImageMatch[2],
        imageId: markdownImageMatch[1],
        markdown: `![Generated image](${markdownImageMatch[2]})`
      }
    }

    // Pattern 2: "Image ID: filename.jpg" or "Image ID: filename" - extract filename
    const imageIdMatch = text.match(/Image ID:\s*([^\s\n.]+(?:\.(?:jpg|jpeg|png|webp|gif))?)/i)
    if (imageIdMatch) {
      const filename = imageIdMatch[1].trim()
      // Try to find URL in text
      const urlMatch = text.match(/(https?:\/\/[^\s\n]+)/)
      if (urlMatch) {
        return {
          imageUrl: urlMatch[1],
          imageId: filename,
          markdown: `![Generated image](${urlMatch[1]})`
        }
      }
      // If no URL found, construct it from filename (assuming it's in Supabase)
      // Format: /api/file/filename or construct Supabase URL
      const imageUrl = `/api/file/${filename}`
      return {
        imageUrl: imageUrl,
        imageId: filename,
        markdown: `![Generated image](${imageUrl})`
      }
    }

    // Pattern 3: Just URL in text (fallback)
    const urlMatch = text.match(/(https?:\/\/[^\s\n]+)/)
    if (urlMatch && (urlMatch[1].includes('.jpg') || urlMatch[1].includes('.jpeg') || urlMatch[1].includes('.png') || urlMatch[1].includes('.webp'))) {
      return {
        imageUrl: urlMatch[1],
        markdown: `![Generated image](${urlMatch[1]})`
      }
    }

    return {}
  }

  const imageInfo = extractImageFromResult(content)

  // If we found an image, display it prominently
  if (imageInfo.markdown) {
    return (
      <div className="p-2 bg-muted rounded-lg">
        <Markdown>{imageInfo.markdown}</Markdown>
      </div>
    )
  }

  // Otherwise, display the content as-is
  return (
    <div className="p-2 bg-muted rounded-lg">
      <Markdown>{content}</Markdown>
    </div>
  )
}

export default ToolCallContentV2
