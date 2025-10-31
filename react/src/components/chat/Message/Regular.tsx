import { Message, MessageContent } from '@/types/types'
import Markdown from '../Markdown'
import MessageImage from './Image'

type MessageRegularProps = {
  message: Message
  content: MessageContent | string
}

const MessageRegular: React.FC<MessageRegularProps> = ({
  message,
  content,
}) => {
  console.log('🔍 MessageRegular: RENDERED! message.role:', message.role, 'content type:', typeof content, 'content:', content)

  const isStrContent = typeof content === 'string'

  // Handle different content formats from database
  let markdownText = ''
  if (isStrContent) {
    markdownText = content
  } else if (Array.isArray(content)) {
    // Handle array content like [{"type":"text","text":"..."}]
    const textContent = content.find(item => item.type === 'text')
    if (textContent && textContent.text) {
      markdownText = textContent.text
    } else {
      markdownText = JSON.stringify(content)
    }
  } else if (content && typeof content === 'object') {
    // Check if this is actually a message object (database bug)
    if ('role' in content && 'content' in content) {
      console.log('🔍 MessageRegular: Detected message object, extracting content:', content.content)
      // This is a message object, extract the actual content
      if (Array.isArray(content.content)) {
        const textContent = content.content.find(item => item.type === 'text')
        if (textContent && textContent.text) {
          markdownText = textContent.text
        } else {
          markdownText = JSON.stringify(content.content)
        }
      } else if (typeof content.content === 'string') {
        markdownText = content.content
      } else {
        markdownText = JSON.stringify(content.content)
      }
    } else if ('content' in content && typeof content.content === 'string') {
      markdownText = content.content
    } else if ('text' in content && content.text) {
      markdownText = content.text
    } else {
      markdownText = JSON.stringify(content)
    }
  }

  console.log('🔍 MessageRegular: markdownText:', markdownText)

  // Check if this is an image content
  if (content && typeof content === 'object' && 'image_url' in content && content.image_url && content.image_url.url) {
    console.log('🔍 MessageRegular: Has image_url, returning MessageImage')
    return <MessageImage content={content} />
  }

  return (
    <>
      {message.role === 'user' ? (
        <div className="flex justify-end mb-4">
          <div className="bg-primary text-primary-foreground rounded-xl rounded-br-md px-4 py-3 text-left max-w-[80%] sm:max-w-[600px] w-fit flex flex-col break-words" style={{ overflowWrap: 'anywhere', wordBreak: 'break-word' }}>
            <Markdown>{markdownText}</Markdown>
          </div>
        </div>
      ) : (
        <div className="text-gray-800 dark:text-gray-200 text-left items-start mb-4 flex flex-col break-words max-w-full" style={{ overflowWrap: 'anywhere', wordBreak: 'break-word' }}>
          <div className="w-full max-w-full">
            <Markdown>{markdownText}</Markdown>
          </div>
        </div>
      )}
    </>
  )
}

export default MessageRegular
