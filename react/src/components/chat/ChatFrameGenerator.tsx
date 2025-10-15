import { sendMessages } from '@/api/chat'
import { eventBus, TCanvasFrameGenerateEvent } from '@/lib/event'
import { Message, MessageContent, PendingType } from '@/types/types'
import { useCallback, useEffect } from 'react'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'

type ChatFrameGeneratorProps = {
    sessionId: string
    canvasId: string
    messages: Message[]
    setMessages: (messages: Message[]) => void
    setPending: (pending: PendingType) => void
    scrollToBottom: () => void
}

const ChatFrameGenerator: React.FC<ChatFrameGeneratorProps> = ({
    sessionId,
    canvasId,
    messages,
    setMessages,
    setPending,
    scrollToBottom,
}) => {
    const handleFrameGenerate = useCallback(
        async (data: TCanvasFrameGenerateEvent) => {
            // Set pending status to text, indicating that it is processing
            setPending('text')

            // Build the message content with frame metadata
            let textContent = `${data.prompt}\n\n`

            // Add frame metadata
            textContent += `<frame_generation>\n`
            textContent += `<frame_id>${data.frameId}</frame_id>\n`
            textContent += `<frame_x>${data.frameX}</frame_x>\n`
            textContent += `<frame_y>${data.frameY}</frame_y>\n`
            textContent += `<frame_width>${data.frameWidth}</frame_width>\n`
            textContent += `<frame_height>${data.frameHeight}</frame_height>\n`

            // Add generation options
            if (data.aspectRatio !== 'auto') {
                textContent += `<aspect_ratio>${data.aspectRatio}</aspect_ratio>\n`
            }
            if (data.duration) {
                textContent += `<duration>${data.duration}</duration>\n`
            }

            // Add input images if provided
            if (data.inputImages && data.inputImages.length > 0) {
                data.inputImages.forEach((imageId) => {
                    textContent += `<input_image>${imageId}</input_image>\n`
                })
            }

            textContent += `</frame_generation>`

            // Create user message
            const frameMessage: Message = {
                role: 'user',
                content: [
                    {
                        type: 'text',
                        text: textContent,
                    },
                ] as MessageContent[],
            }

            // Update message list
            const newMessages = [...messages, frameMessage]
            setMessages(newMessages)
            scrollToBottom()

            // Send to backend
            try {
                await sendMessages({
                    sessionId: sessionId,
                    canvasId: canvasId,
                    newMessages: newMessages,
                    systemPrompt:
                        localStorage.getItem('system_prompt') || DEFAULT_SYSTEM_PROMPT,
                    textModel: data.textModel,
                    toolList: data.models,
                })

                scrollToBottom()
                console.log('Frame generate message sent to backend')
            } catch (error) {
                console.error('Failed to send frame generate message:', error)
                // Reset pending status when an error occurs
                setPending(false)
            }
        },
        [
            sessionId,
            canvasId,
            messages,
            setMessages,
            setPending,
            scrollToBottom,
        ]
    )

    useEffect(() => {
        // Listen for frame generate event
        eventBus.on('Canvas::FrameGenerate', handleFrameGenerate)

        return () => {
            eventBus.off('Canvas::FrameGenerate', handleFrameGenerate)
        }
    }, [handleFrameGenerate])

    return null // This is a pure logic component, no UI is rendered
}

export default ChatFrameGenerator

