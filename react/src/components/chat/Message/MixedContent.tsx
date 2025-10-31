import { Message, MessageContent } from '@/types/types'
import Markdown from '../Markdown'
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

// image component
export const MixedContentImages: React.FC<MixedContentImagesProps> = ({ contents }) => {
  const images = contents.filter((content) => content.type === 'image_url')

  if (images.length === 0) return null

  return (
    <div className="px-4 w-full max-w-full">
      {images.length === 1 ? (
        // arrange image vertically 
        <div className="max-h-[512px] flex justify-start mb-4">
          <MessageImage content={images[0]} />
        </div>
      ) : (
        // arrange images horizontally
        <div className="flex gap-2 max-h-[512px] justify-start flex-wrap mb-4">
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

// text component
export const MixedContentText: React.FC<MixedContentTextProps> = ({ message, contents }) => {
  const textContents = contents.filter((content) => content.type === 'text')

  // remove image references from text
  const combinedText = textContents
    .map((content) => content.text)
    .join('\n')
    .replace(/!\[.*?\]\(.*?\)/g, '') // remove markdown image syntax
    .replace(/!\[.*?\]\[.*?\]/g, '') // remove reference image syntax
    .replace(/^\s*$/gm, '') // remove empty lines
    .trim()

  if (!combinedText) return null

  return (
    <>
      {message.role === 'user' ? (
        <div className="flex justify-end mb-4">
          <div className="bg-primary text-primary-foreground rounded-xl rounded-br-md px-4 py-3 text-left max-w-[80%] sm:max-w-[600px] w-fit break-words" style={{ overflowWrap: 'anywhere', wordBreak: 'break-word' }}>
            <div className="w-full max-w-full">
              <Markdown>{combinedText}</Markdown>
            </div>
          </div>
        </div>
      ) : (
        <div className="text-gray-800 dark:text-gray-200 text-left items-start mb-4 break-words max-w-full" style={{ overflowWrap: 'anywhere', wordBreak: 'break-word' }}>
          <div className="w-full max-w-full">
            <Markdown>{combinedText}</Markdown>
          </div>
        </div>
      )}
    </>
  )
}

// keep the original MixedContent component for backward compatibility (if needed)
const MixedContent: React.FC<MixedContentProps> = ({ message, contents }) => {
  return (
    <>
      <MixedContentImages contents={contents} />
      <MixedContentText message={message} contents={contents} />
    </>
  )
}

export default MixedContent