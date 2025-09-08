import { Message, MessageContent } from '@/types/types'
import { Markdown } from '../Markdown'
import MessageImage from './Image'

type MixedContentProps = {
  message: Message
  contents: MessageContent[]
}

type MixedContentImagesProps = {
  contents: MessageContent[]
}

type MixedContentTextProps = {
  message: Message
  contents: MessageContent[]
}

// Image component in chat box
export const MixedContentImages: React.FC<MixedContentImagesProps> = ({ contents }) => {
  const images = contents.filter((content) => content.type === 'image_url')

  if (images.length === 0) return null

  return (
    <div className="px-4">
      {images.length === 1 ? (
        // Single image: keep aspect ratio, max width limit
        <div className="max-h-[512px] flex justify-end">
          <MessageImage content={images[0]} />
        </div>
      ) : (
        // Multiple images: horizontal layout, first image on right
        <div className="flex gap-2 max-h-[512px] justify-end flex-row-reverse">
          {images.map((image, index) => (
            <div key={index} className="max-h-[512px]">
              <MessageImage content={image} />
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// Text component in chat box
export const MixedContentText: React.FC<MixedContentTextProps> = ({ message, contents }) => {
  const textContents = contents.filter((content) => content.type === 'text')

  // Filter out image references from text, only keep pure text
  const combinedText = textContents
    .map((content) => content.text)
    .join('\n')
    .replace(/!\[.*?\]\(.*?\)/g, '') // Remove markdown image syntax
    .replace(/!\[.*?\]\[.*?\]/g, '') // Remove reference image syntax
    .replace(/^\s*$/gm, '') // Remove empty lines
    .trim()

  if (!combinedText) return null

  return (
    <>
      {message.role === 'user' ? (
        <div className="flex justify-end mb-4">
          <div className="bg-primary text-primary-foreground rounded-xl rounded-br-md px-4 py-3 text-left max-w-[300px] w-fit">
            <div className="w-full">
              <Markdown>{combinedText}</Markdown>
            </div>
          </div>
        </div>
      ) : (
        <div className="text-gray-800 dark:text-gray-200 text-left items-start mb-4">
          <div className="w-full">
            <Markdown>{combinedText}</Markdown>
          </div>
        </div>
      )}
    </>
  )
}

// Keep the original MixedContent component for backward compatibility (if needed)
const MixedContent: React.FC<MixedContentProps> = ({ message, contents }) => {
  return (
    <>
      <MixedContentImages contents={contents} />
      <MixedContentText message={message} contents={contents} />
    </>
  )
}

export default MixedContent
