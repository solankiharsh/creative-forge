import { Button } from '@/components/ui/button'
import { useCanvas } from '@/contexts/canvas'
import { memo, useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import ReactMarkdown, { Components } from 'react-markdown'
import { PhotoView } from 'react-photo-view'
import remarkGfm from 'remark-gfm'
import TextFoldTag from './Message/TextFoldTag'

type MarkdownProps = {
  children: string
}

const NonMemoizedMarkdown: React.FC<MarkdownProps> = ({ children }) => {
  console.log('🔍 Markdown: RENDERED! children:', children, 'type:', typeof children)
  const { excalidrawAPI } = useCanvas()
  const { t } = useTranslation()
  const [isThinkExpanded, setIsThinkExpanded] = useState(false)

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

  // Find element ID from image URL
  const findElementIdFromImageUrl = (imageUrl: string): string | undefined => {
    if (!excalidrawAPI) return undefined

    const files = excalidrawAPI.getFiles() || {}
    const elements = excalidrawAPI.getSceneElements() || []
    const filename = extractFilename(imageUrl)

    if (!filename) return undefined

    // Find file ID by matching filename
    const fileId = Object.keys(files).find((key) => {
      const file = files[key]
      return key === filename ||
        (typeof file.dataURL === 'string' && extractFilename(file.dataURL) === filename) ||
        (typeof file.dataURL === 'string' && file.dataURL.includes(filename))
    })

    if (!fileId) return undefined

    // Find element ID by matching fileId
    const imageElement = elements.find(
      (el) => el.type === 'image' && (el as any).fileId === fileId
    )

    return imageElement?.id
  }

  // Main function to process think tags
  const processThinkTags = (content: string) => {
    // Remove empty think tags and fix unclosed tags
    const cleanedContent = content.replace(/<think>\s*<\/think>/g, '')
    const openTags = (cleanedContent.match(/<think>/g) || []).length
    const closeTags = (cleanedContent.match(/<\/think>/g) || []).length
    const fixedContent =
      openTags > closeTags
        ? cleanedContent + '</think>'.repeat(openTags - closeTags)
        : cleanedContent

    const thinkRegex = /<think>([\s\S]*?)<\/think>/g
    const parts = []
    let lastIndex = 0
    let match

    while ((match = thinkRegex.exec(fixedContent)) !== null) {
      if (match.index > lastIndex) {
        const beforeContent = fixedContent.slice(lastIndex, match.index).trim()
        if (beforeContent) {
          parts.push({ type: 'normal', content: beforeContent })
        }
      }

      const thinkContent = match[1]?.trim()
      if (thinkContent) {
        parts.push({ type: 'think', content: thinkContent })
      }
      lastIndex = match.index + match[0].length
    }

    if (lastIndex < fixedContent.length) {
      const remainingContent = fixedContent.slice(lastIndex).trim()
      if (remainingContent) {
        parts.push({ type: 'normal', content: remainingContent })
      }
    }

    if (parts.length === 0 && fixedContent.trim()) {
      parts.push({ type: 'normal', content: fixedContent.trim() })
    }

    console.log('Think tags processing:', {
      parts,
      originalContent: children.substring(0, 100),
    })

    return { parts, hasUnclosed: openTags > closeTags }
  }

  // Check if it should auto-expand
  const { parts, hasUnclosed } = children.includes('<think>')
    ? processThinkTags(children)
    : { parts: [], hasUnclosed: false }

  useEffect(() => {
    setIsThinkExpanded(hasUnclosed)
  }, [hasUnclosed])

  const handleImagePositioning = (id: string) => {
    excalidrawAPI?.scrollToContent(id, { animate: true })
  }

  const components: Components = {
    code: ({ node, className, children, ref, ...props }) => {
      const match = /language-(\w+)/.exec(className || '')
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      return !(props as any).inline && match ? (
        <pre
          {...props}
          className={`${className} text-sm w-full max-w-full overflow-x-auto p-3 rounded-lg mt-2 bg-zinc-800 text-white dark:bg-zinc-300 dark:text-black whitespace-pre-wrap break-all`}
        >
          <code
            className={match[1]}
            style={{
              wordBreak: 'break-all',
              whiteSpace: 'pre-wrap',
              wordWrap: 'break-word'
            }}
          >
            {children}
          </code>
        </pre>
      ) : (
        <code
          className={`${className} text-sm py-0.5 px-1 overflow-x-auto whitespace-pre-wrap rounded-md bg-zinc-800 text-white dark:bg-zinc-300 dark:text-black break-all`}
          {...props}
        >
          {children}
        </code>
      )
    },

    ol: ({ node, children, ...props }) => {
      return (
        <ol className="list-decimal ml-4 space-y-1 break-words" {...props}>
          {children}
        </ol>
      )
    },
    li: ({ node, children, ...props }) => {
      return (
        <li className="py-1 break-words [&>p]:m-0 [&>p]:inline" style={{ overflowWrap: 'anywhere', wordBreak: 'break-word' }} {...props}>
          {children}
        </li>
      )
    },
    ul: ({ node, children, ...props }) => {
      return (
        <ul className="list-disc ml-4 space-y-1 break-words" {...props}>
          {children}
        </ul>
      )
    },
    p: ({ node, children, ...props }) => {
      return (
        <p className="mb-2 last:mb-0 break-words whitespace-pre-wrap" style={{ overflowWrap: 'anywhere', wordBreak: 'break-word' }} {...props}>
          {children}
        </p>
      )
    },
    strong: ({ node, children, ...props }) => {
      return (
        <span className="font-bold" {...props}>
          {children}
        </span>
      )
    },
    a: ({ node, children, ...props }) => {
      return (
        <a
          className="text-blue-500 hover:underline break-all"
          target="_blank"
          rel="noreferrer"
          {...props}
        >
          {children}
        </a>
      )
    },
    h1: ({ node, children, ...props }) => {
      return (
        <h1 className="text-3xl font-semibold mt-6 mb-2" {...props}>
          {children}
        </h1>
      )
    },
    h2: ({ node, children, ...props }) => {
      return (
        <h2 className="text-2xl font-semibold mt-6 mb-2" {...props}>
          {children}
        </h2>
      )
    },
    h3: ({ node, children, ...props }) => {
      return (
        <h3 className="text-xl font-semibold mt-6 mb-2" {...props}>
          {children}
        </h3>
      )
    },
    h4: ({ node, children, ...props }) => {
      return (
        <h4 className="text-lg font-semibold mt-6 mb-2" {...props}>
          {children}
        </h4>
      )
    },
    h5: ({ node, children, ...props }) => {
      return (
        <h5 className="text-base font-semibold mt-6 mb-2" {...props}>
          {children}
        </h5>
      )
    },
    h6: ({ node, children, ...props }) => {
      return (
        <h6 className="text-sm font-semibold mt-6 mb-2" {...props}>
          {children}
        </h6>
      )
    },
    blockquote: ({ node, children, ...props }) => {
      return (
        <blockquote
          className="border-l-3 border-b-accent-foreground pl-4 py-2"
          {...props}
        >
          {children}
        </blockquote>
      )
    },
    img: ({ node, children, ...props }) => {
      console.log('🔍 Markdown: Rendering image with src:', props.src)

      // Fix malformed URLs and convert localhost URLs
      let imageSrc = props.src

      // Convert localhost URLs to relative URLs (prevents Mixed Content errors)
      if (imageSrc && (imageSrc.startsWith('http://localhost') || imageSrc.startsWith('http://127.0.0.1'))) {
        // Extract filename and convert to relative URL
        const filenameMatch = imageSrc.match(/\/api\/file\/([^/?]+)/)
        if (filenameMatch) {
          imageSrc = `/api/file/${filenameMatch[1]}`
          console.log('🔍 Markdown: Converted localhost URL to relative URL:', imageSrc)
        }
      } else if (imageSrc && imageSrc.startsWith('/api/file/')) {
        // Relative URL is fine - keep as-is
        console.log('🔍 Markdown: Using relative URL:', imageSrc)
      } else if (imageSrc && imageSrc.startsWith('api.file/')) {
        // This is a malformed URL missing the protocol and domain
        imageSrc = `/api/file/${imageSrc.replace('api.file/', '')}`
        console.log('🔍 Markdown: Fixed malformed URL to:', imageSrc)
      } else if (imageSrc && imageSrc.startsWith('https://api.file/')) {
        // This is a malformed URL with https but missing the domain
        imageSrc = `/api/file/${imageSrc.replace('https://api.file/', '')}`
        console.log('🔍 Markdown: Fixed https://api.file/ URL to:', imageSrc)
      }

      const id = findElementIdFromImageUrl(imageSrc || '')

      // check if the image is a video
      const isVideo = props.alt && props.alt.includes('video_id:')

      if (isVideo) {
        return (
          <span className="group block relative overflow-hidden rounded-md my-2 last:mb-4">
            <video
              className="w-full max-w-full h-auto rounded-md cursor-pointer group-hover:scale-105 transition-transform duration-300"
              controls
              preload="metadata"
              src={imageSrc}
              {...(props.alt && { title: props.alt })}
            >
              Your browser does not support the video tag.
            </video>

            {id && (
              <Button
                variant="secondary"
                className="group-hover:opacity-100 opacity-0 absolute top-2 right-2 z-10"
                onClick={(e) => {
                  e.stopPropagation()
                  handleImagePositioning(id)
                }}
              >
                {t('chat:messages:imagePositioning')}
              </Button>
            )}
          </span>
        )
      }

      return (
        <PhotoView src={imageSrc}>
          <span className="group block relative overflow-hidden rounded-md my-2 last:mb-4 max-w-full">
            <img
              className="cursor-pointer group-hover:scale-105 transition-transform duration-300 max-w-full h-auto"
              {...props}
              src={imageSrc}
              style={{ maxWidth: '100%', height: 'auto' }}
            />

            {id && (
              <Button
                variant="secondary"
                className="group-hover:opacity-100 opacity-0 absolute top-2 right-2 z-10"
                onClick={(e) => {
                  e.stopPropagation()
                  handleImagePositioning(id)
                }}
              >
                {t('chat:messages:imagePositioning')}
              </Button>
            )}
          </span>
        </PhotoView>
      )
    },
    video: ({ node, children, ...props }) => {
      const id = findElementIdFromImageUrl(props.src || '')
      return (
        <span className="group block relative overflow-hidden rounded-md my-2 last:mb-4">
          <video
            className="w-full max-w-full h-auto rounded-md"
            controls
            preload="metadata"
            {...props}
          >
            Your browser does not support the video tag.
          </video>

          {/* Clickable link to open video in new tab */}
          <div className="mt-2 text-center">
            <a
              href={props.src}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-3 py-2 text-sm text-blue-600 hover:text-blue-800 hover:underline bg-blue-50 hover:bg-blue-100 rounded-md transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
              </svg>
              Open video in new tab
            </a>
          </div>

          {id && (
            <Button
              variant="secondary"
              className="group-hover:opacity-100 opacity-0 absolute top-2 right-2 z-10"
              onClick={(e) => {
                e.stopPropagation()
                handleImagePositioning(id)
              }}
            >
              {t('chat:messages:imagePositioning')}
            </Button>
          )}
        </span>
      )
    },
  }
  // Special handling if content contains think tags
  if (children.includes('<think>')) {
    return (
      <div className="space-y-3 flex flex-col w-full max-w-full">
        {parts.map((part, index) =>
          part.type === 'think' ? (
            <TextFoldTag
              key={index}
              isExpanded={isThinkExpanded}
              onToggleExpand={() => setIsThinkExpanded(!isThinkExpanded)}
            >
              <div className="prose prose-sm dark:prose-invert max-w-none">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={components}
                >
                  {part.content}
                </ReactMarkdown>
              </div>
            </TextFoldTag>
          ) : (
            <div key={index} className="w-full max-w-full">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={components}
              >
                {part.content}
              </ReactMarkdown>
            </div>
          )
        )}
      </div>
    )
  }

  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {children}
    </ReactMarkdown>
  )
}

const Markdown = memo(
  NonMemoizedMarkdown,
  (prevProps, nextProps) => prevProps.children === nextProps.children
)

export default Markdown
