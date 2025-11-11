import { sendMessages, getChatSession } from '@/api/chat'
import Blur from '@/components/common/Blur'
import { ScrollArea } from '@/components/ui/scroll-area'
import { eventBus, TEvents } from '@/lib/event'
import ChatMagicGenerator from './ChatMagicGenerator'
import ChatFrameGenerator from './ChatFrameGenerator'
import {
  AssistantMessage,
  Message,
  Model,
  PendingType,
  Session,
  UserMessage,
  ToolResultMessage,
  ToolCall,
} from '@/types/types'
import { useSearch } from '@tanstack/react-router'
import { produce } from 'immer'
import { motion } from 'motion/react'
import { nanoid } from 'nanoid'
import {
  Dispatch,
  SetStateAction,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import { useTranslation } from 'react-i18next'
import { PhotoProvider } from 'react-photo-view'
import { toast } from 'sonner'
import ShinyText from '../ui/shiny-text'
import ChatTextarea from './ChatTextarea'
import MessageRegular from './Message/Regular'
import { ToolCallContent } from './Message/ToolCallContent'
import ToolCallTag from './Message/ToolCallTag'
import SessionSelector from './SessionSelector'
import ChatSpinner from './Spinner'
import ToolcallProgressUpdate from './ToolcallProgressUpdate'
import ShareTemplateDialog from './ShareTemplateDialog'
import { MixedContentImages, MixedContentText } from './Message/MixedContent'

import { useConfigs } from '@/contexts/configs'
import 'react-photo-view/dist/react-photo-view.css'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'
import { ModelInfo, ToolInfo } from '@/api/model'
import { Button } from '@/components/ui/button'
import { Share2 } from 'lucide-react'
import { useQueryClient } from '@tanstack/react-query'


type ChatInterfaceProps = {
  canvasId: string
  sessionList: Session[]
  setSessionList: Dispatch<SetStateAction<Session[]>>
  sessionId: string
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({
  canvasId,
  sessionList,
  setSessionList,
  sessionId: searchSessionId,
}) => {
  const { t } = useTranslation()
  const [session, setSession] = useState<Session | null>(null)
  const { initCanvas, setInitCanvas } = useConfigs()
  const [showShareDialog, setShowShareDialog] = useState(false)
  const queryClient = useQueryClient()

  useEffect(() => {
    console.log('🔍 Chat: sessionList changed:', sessionList)
    console.log('🔍 Chat: searchSessionId:', searchSessionId)

    if (sessionList && sessionList.length > 0) {
      let _session = null
      if (searchSessionId) {
        _session = sessionList.find((s) => s.id === searchSessionId) || null
        console.log('🔍 Chat: Found session by searchSessionId:', _session)
      } else {
        _session = sessionList[0]
        console.log('🔍 Chat: Using first session:', _session)
      }
      setSession(_session)
    } else {
      console.log('🔍 Chat: No sessions available, setting session to null')
      setSession(null)
    }
  }, [sessionList, searchSessionId])

  const [messages, setMessages] = useState<Message[]>([])
  const [pending, setPending] = useState<PendingType>(
    initCanvas ? 'text' : false
  )
  // Store image generation progress metadata by tool_call_id
  const [imageGenerationProgress, setImageGenerationProgress] = useState<
    Record<string, {
      prompt?: string
      aspect_ratio?: string
      model?: string
      provider?: string
      status?: string
      progress?: number
    }>
  >({})
  const lastToolActivityRef = useRef<number>(Date.now())
  const timeoutRef = useRef<NodeJS.Timeout | null>(null)

  // Smart timeout to clear stuck pending state - only clears if no activity for 3 minutes
  // and only if there are no incomplete tool calls
  useEffect(() => {
    if (pending === 'tool') {
      // Clear any existing timeout
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current)
      }

      // Set a new timeout that checks if there's been activity
      const checkTimeout = () => {
        const timeSinceLastActivity = Date.now() - lastToolActivityRef.current
        const threeMinutes = 3 * 60 * 1000 // 3 minutes

        // Check if there are any incomplete tool calls
        setMessages((currentMessages) => {
          const hasIncompleteToolCalls = currentMessages.some(
            (m) =>
              m.role === 'assistant' &&
              m.tool_calls &&
              m.tool_calls.some((tc) => !tc.result)
          )

          // Only clear if no activity for 3 minutes AND no incomplete tool calls
          if (timeSinceLastActivity >= threeMinutes && !hasIncompleteToolCalls) {
            console.warn('⚠️ Pending state stuck for 3 minutes with no activity, clearing it')
            setPending(false)
          } else if (hasIncompleteToolCalls && timeSinceLastActivity < threeMinutes) {
            // If there are incomplete tool calls but activity is recent, check again in 30 seconds
            console.log('🔧 Incomplete tool calls detected, extending timeout')
            timeoutRef.current = setTimeout(checkTimeout, 30000)
          } else if (hasIncompleteToolCalls && timeSinceLastActivity >= threeMinutes) {
            // Even with incomplete tool calls, clear after 3 minutes of no activity
            console.warn('⚠️ Pending state stuck despite incomplete tool calls, clearing it')
            setPending(false)
          }
          return currentMessages
        })
      }

      timeoutRef.current = setTimeout(checkTimeout, 180000) // Check after 3 minutes

      return () => {
        if (timeoutRef.current) {
          clearTimeout(timeoutRef.current)
        }
      }
    } else {
      // Clear timeout when pending is not 'tool'
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current)
        timeoutRef.current = null
      }
    }
  }, [pending])

  // Track when messages are being set
  const setMessagesWithLogging = useCallback((newMessages: Message[] | ((prev: Message[]) => Message[])) => {
    console.log('🔍 Chat: setMessages called with:', typeof newMessages === 'function' ? 'function' : newMessages.length, 'messages')
    if (typeof newMessages === 'function') {
      setMessages((prev) => {
        const result = newMessages(prev)
        console.log('🔍 Chat: setMessages function result:', result.length, 'messages')
        return result
      })
    } else {
      console.log('🔍 Chat: setMessages direct value:', newMessages.length, 'messages')
      setMessages(newMessages)
    }
  }, [])

  // Load chat history when session changes
  useEffect(() => {
    const loadChatHistory = async () => {
      if (session?.id) {
        console.log('🔍 Chat: Loading chat history for session:', session.id)
        try {
          const chatHistory = await getChatSession(session.id)
          console.log('🔍 Chat: Loaded chat history:', chatHistory.length, 'messages')
          setMessagesWithLogging(chatHistory)
        } catch (error) {
          console.error('🔍 Chat: Error loading chat history:', error)
          setMessagesWithLogging([])
        }
      } else {
        console.log('🔍 Chat: No session selected, clearing messages')
        setMessagesWithLogging([])
      }
    }

    loadChatHistory()
  }, [session?.id])

  // Debug messages state changes
  useEffect(() => {
    console.log('🔍 Chat: Messages state changed:', messages.length, 'messages')
    console.log('🔍 Chat: Messages array:', messages)
    if (messages.length > 0) {
      console.log('🔍 Chat: First message in state:', messages[0])
      console.log('🔍 Chat: First message role:', messages[0].role)
      console.log('🔍 Chat: First message content type:', typeof messages[0].content)
    } else {
      console.log('🔍 Chat: Messages array is empty!')
    }
  }, [messages])
  const mergedToolCallIds = useRef<string[]>([])

  // ✅ FIX: Only use sessionId from actual session, don't generate new ones
  const sessionId = useMemo(() => session?.id || searchSessionId, [session?.id, searchSessionId])

  const [expandingToolCalls, setExpandingToolCalls] = useState<string[]>([])
  const [pendingToolConfirmations, setPendingToolConfirmations] = useState<
    string[]
  >([])

  const scrollRef = useRef<HTMLDivElement>(null)
  const isAtBottomRef = useRef(false)

  const scrollToBottom = useCallback(() => {
    if (!isAtBottomRef.current) {
      return
    }
    setTimeout(() => {
      scrollRef.current?.scrollTo({
        top: scrollRef.current!.scrollHeight,
        behavior: 'smooth',
      })
    }, 200)
  }, [])

  const mergeToolCallResult = (messages: Message[]) => {
    console.log('🔍 Chat: mergeToolCallResult input:', messages.length, 'messages')

    const messagesWithToolCallResult = messages.map((message, index) => {
      if (message.role === 'assistant' && message.tool_calls) {
        for (const toolCall of message.tool_calls) {
          // From the next message, find the tool call result
          for (let i = index + 1; i < messages.length; i++) {
            const nextMessage = messages[i]
            if (
              nextMessage.role === 'tool' &&
              nextMessage.tool_call_id === toolCall.id
            ) {
              toolCall.result = nextMessage.content
              mergedToolCallIds.current.push(toolCall.id)
            }
          }
        }
      }
      return message
    })

    console.log('🔍 Chat: mergeToolCallResult output:', messagesWithToolCallResult.length, 'messages')
    return messagesWithToolCallResult
  }

  const handleDelta = useCallback(
    (data: TEvents['Socket::Session::Delta']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      setPending('text')
      setMessagesWithLogging(
        produce((prev) => {
          // ✨ Remove thinking message if it exists (first real content)
          const lastMsg = prev.at(-1)
          if (lastMsg && (lastMsg as any).isThinking) {
            prev.pop()
          }

          const last = prev.at(-1)
          if (
            last?.role === 'assistant' &&
            last.content != null &&
            last.tool_calls == null
          ) {
            if (typeof last.content === 'string') {
              last.content += data.text
            } else if (
              last.content &&
              last.content.at(-1) &&
              last.content.at(-1)!.type === 'text'
            ) {
              ; (last.content.at(-1) as { text: string }).text += data.text
            }
          } else {
            prev.push({
              role: 'assistant',
              content: data.text,
            })
          }
        })
      )
      scrollToBottom()
    },
    [sessionId, scrollToBottom]
  )

  const handleToolCall = useCallback(
    (data: TEvents['Socket::Session::ToolCall']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      const existToolCall = messages.find(
        (m) =>
          m.role === 'assistant' &&
          m.tool_calls &&
          m.tool_calls.find((t) => t.id == data.id)
      )

      if (existToolCall) {
        return
      }

      // Update last activity timestamp when tool call starts
      lastToolActivityRef.current = Date.now()

      setMessagesWithLogging(
        produce((prev) => {
          console.log('👇tool_call event get', data)

          // ✨ Remove thinking message if it exists (first real content)
          const lastMsg = prev.at(-1)
          if (lastMsg && (lastMsg as any).isThinking) {
            prev.pop()
          }

          setPending('tool')
          prev.push({
            role: 'assistant',
            content: '',
            tool_calls: [
              {
                type: 'function',
                function: {
                  name: data.name,
                  arguments: '',
                },
                id: data.id,
              },
            ],
          })
        })
      )

      setExpandingToolCalls(
        produce((prev) => {
          prev.push(data.id)
        })
      )
    },
    [sessionId, messages]
  )

  const handleToolCallPendingConfirmation = useCallback(
    (data: TEvents['Socket::Session::ToolCallPendingConfirmation']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      const existToolCall = messages.find(
        (m) =>
          m.role === 'assistant' &&
          m.tool_calls &&
          m.tool_calls.find((t) => t.id == data.id)
      )

      if (existToolCall) {
        return
      }

      setMessagesWithLogging(
        produce((prev) => {
          console.log('👇tool_call_pending_confirmation event get', data)
          setPending('tool')
          prev.push({
            role: 'assistant',
            content: '',
            tool_calls: [
              {
                type: 'function',
                function: {
                  name: data.name,
                  arguments: data.arguments,
                },
                id: data.id,
              },
            ],
          })
        })
      )

      setPendingToolConfirmations(
        produce((prev) => {
          prev.push(data.id)
        })
      )

      // Auto-expand tool calls that require confirmation
      setExpandingToolCalls(
        produce((prev) => {
          if (!prev.includes(data.id)) {
            prev.push(data.id)
          }
        })
      )
    },
    [sessionId]
  )

  const handleToolCallConfirmed = useCallback(
    (data: TEvents['Socket::Session::ToolCallConfirmed']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      setPendingToolConfirmations(
        produce((prev) => {
          return prev.filter((id) => id !== data.id)
        })
      )

      setExpandingToolCalls(
        produce((prev) => {
          if (!prev.includes(data.id)) {
            prev.push(data.id)
          }
        })
      )
    },
    [sessionId]
  )

  const handleToolCallCancelled = useCallback(
    (data: TEvents['Socket::Session::ToolCallCancelled']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      setPendingToolConfirmations(
        produce((prev) => {
          return prev.filter((id) => id !== data.id)
        })
      )

      // Update tool call status
      setMessagesWithLogging(
        produce((prev) => {
          prev.forEach((msg) => {
            if (msg.role === 'assistant' && msg.tool_calls) {
              msg.tool_calls.forEach((tc) => {
                if (tc.id === data.id) {
                  // Add cancelled status marker
                  tc.result = 'call cancelled'
                }
              })
            }
          })
        })
      )
    },
    [sessionId]
  )

  const handleToolCallArguments = useCallback(
    (data: TEvents['Socket::Session::ToolCallArguments']) => {
      console.log('🔧 ToolCallArguments event received:', {
        id: data.id,
        text: data.text,
        textLength: data.text?.length || 0
      })

      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      // Update last activity timestamp - this resets the timeout
      lastToolActivityRef.current = Date.now()

      // Reset the timeout when activity is received
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current)
        timeoutRef.current = null
      }
      // The timeout will be recreated by the useEffect when pending is still 'tool'

      setMessagesWithLogging(
        produce((prev) => {
          setPending('tool')
          const lastMessage = prev.find(
            (m) =>
              m.role === 'assistant' &&
              m.tool_calls &&
              m.tool_calls.find((t) => t.id == data.id)
          ) as AssistantMessage

          if (lastMessage) {
            const toolCall = lastMessage.tool_calls!.find(
              (t) => t.id == data.id
            )
            if (toolCall) {
              // Check if this is a pending confirmation tool call, if so skip argument appending
              if (pendingToolConfirmations.includes(data.id)) {
                return
              }
              toolCall.function.arguments += data.text
            }
          }
        })
      )

      // Extract prompt and aspect_ratio from arguments immediately if it's an image generation tool
      // Do this OUTSIDE of produce() since we're calling another state setter
      try {
        // Find the tool call in the current messages state to get the updated arguments
        setMessages((currentMessages) => {
          const lastMessage = currentMessages.find(
            (m) =>
              m.role === 'assistant' &&
              m.tool_calls &&
              m.tool_calls.find((t) => t.id == data.id)
          ) as AssistantMessage

          if (lastMessage) {
            const toolCall = lastMessage.tool_calls!.find(
              (t) => t.id == data.id
            )
            if (toolCall) {
              const fullArgs = toolCall.function.arguments
              // Try to parse the full arguments (might be incomplete JSON)
              let args: any = {}
              try {
                args = JSON.parse(fullArgs)
              } catch (e) {
                // If incomplete JSON, try to extract fields manually
                const promptMatch = fullArgs.match(/"prompt"\s*:\s*"([^"]*)"/)
                const aspectMatch = fullArgs.match(/"aspect_ratio"\s*:\s*"([^"]*)"/)
                if (promptMatch) args.prompt = promptMatch[1]
                if (aspectMatch) args.aspect_ratio = aspectMatch[1]
              }

              const name = toolCall.function.name
              if ((name.includes('image') || name.includes('generate')) && (args.prompt || args.aspect_ratio)) {
                const toolCallId = toolCall.id
                setImageGenerationProgress((prev) => ({
                  ...prev,
                  [toolCallId]: {
                    prompt: args.prompt ?? prev[toolCallId]?.prompt,
                    aspect_ratio: args.aspect_ratio ?? prev[toolCallId]?.aspect_ratio,
                    model: prev[toolCallId]?.model,
                    provider: prev[toolCallId]?.provider,
                    status: prev[toolCallId]?.status || 'starting',
                    progress: prev[toolCallId]?.progress || 0,
                  },
                }))
                console.log('📝 Extracted prompt/aspect_ratio from tool call arguments:', {
                  toolCallId: toolCallId,
                  prompt: args.prompt,
                  aspect_ratio: args.aspect_ratio,
                })
              }
            }
          }
          return currentMessages
        })
      } catch (e) {
        // Arguments might be incomplete, that's okay
        console.warn('⚠️ Failed to extract image generation metadata from tool call arguments:', e)
      }

      scrollToBottom()
    },
    [sessionId, scrollToBottom, pendingToolConfirmations]
  )

  const handleToolCallResult = useCallback(
    (data: TEvents['Socket::Session::ToolCallResult']) => {
      console.log('😘🖼️tool_call_result event get', data)
      if (data.session_id && data.session_id !== sessionId) {
        return
      }
      // TODO: support other non string types of returning content like image_url
      if (data.message.content) {
        setMessagesWithLogging(
          produce((prev) => {
            prev.forEach((m) => {
              if (m.role === 'assistant' && m.tool_calls) {
                m.tool_calls.forEach((t) => {
                  if (t.id === data.id) {
                    t.result = data.message.content
                  }
                })
              }
            })
          })
        )
      }

      // Check if this is an image generation tool result
      // Clear pending as a fallback if 'done' event doesn't arrive
      const toolName = data.message.content?.toString().toLowerCase() || ''
      const isImageGenerationResult = toolName.includes('image generated') ||
        toolName.includes('image_id') ||
        toolName.includes('generated successfully')

      // If this is an image generation result, clear pending after a short delay
      // This is a fallback in case the 'done' event doesn't arrive
      if (isImageGenerationResult) {
        console.log('✅ Image generation tool result received, will clear pending if done event doesn\'t arrive')
        // Set a timeout to clear pending if 'done' doesn't come within 2 seconds
        setTimeout(() => {
          // Only clear if still pending (done event might have cleared it)
          setPending((currentPending) => {
            if (currentPending) {
              console.log('⚠️ Clearing pending state (fallback - done event may not have arrived)')
              return false
            }
            return currentPending
          })
        }, 2000)
      }
    },
    [canvasId, sessionId]
  )

  const handleImageGenerated = useCallback(
    (data: TEvents['Socket::Session::ImageGenerated']) => {
      if (
        data.canvas_id &&
        data.canvas_id !== canvasId &&
        data.session_id !== sessionId
      ) {
        return
      }

      console.log('⭐️dispatching image_generated', data)
      // Image generation is complete - don't set pending here
      // The 'done' event will clear the pending state
      // Setting pending here causes "Thinking..." to persist after generation
    },
    [canvasId, sessionId]
  )


  const handleVideoGenerated = useCallback(
    (data: TEvents['Socket::Session::VideoGenerated']) => {
      if (
        data.canvas_id &&
        data.canvas_id !== canvasId &&
        data.session_id !== sessionId
      ) {
        return
      }

      console.log('🎥 dispatching video_generated', data)
      // Video generation is complete, don't set pending state
      // The 'done' event will clear the pending state
    },
    [canvasId, sessionId]
  )

  const handleImageGenerationProgress = useCallback(
    (event: TEvents['Socket::Session::ImageGenerationProgress']) => {
      if (event.session_id && event.session_id !== sessionId) {
        return
      }

      const progressData = event.data ?? {}
      console.log('🖼️ Image generation progress:', progressData)

      // Update last activity timestamp when progress is received
      lastToolActivityRef.current = Date.now()

      // Handle errors in image generation
      if (progressData.status === 'error' && progressData.error) {
        setPending(false)
        setMessagesWithLogging(
          produce((prev) => {
            const lastMsg = prev.at(-1)
            if (lastMsg && (lastMsg as any).isThinking) {
              prev.pop()
            }
          })
        )
        toast.error(`Image generation failed: ${progressData.error}`, {
          closeButton: true,
          duration: 10000,
          style: { color: 'red' },
        })
        return
      }

      // Find the most recent active tool call for image generation
      // Do this BEFORE checking completion so we preserve the metadata
      setMessages((currentMessages) => {
        // Find the last assistant message with tool calls
        const lastAssistantMessage = [...currentMessages]
          .reverse()
          .find((m): m is AssistantMessage =>
            m.role === 'assistant' &&
            'tool_calls' in m &&
            m.tool_calls !== undefined &&
            m.tool_calls.length > 0
          )

        if (lastAssistantMessage && lastAssistantMessage.tool_calls) {
          // Find the most recent incomplete tool call that's generating an image
          // Also include completed ones if they don't have metadata yet (to preserve it)
          const imageToolCall = lastAssistantMessage.tool_calls
            .filter((tc: ToolCall) => {
              const name = tc.function.name
              return (
                (name.includes('image') || name.includes('generate'))
              )
            })
            .at(-1)

          if (imageToolCall) {
            console.log('📝 Found image tool call:', imageToolCall.id, imageToolCall.function.name)
            console.log('📝 Progress data:', {
              prompt: progressData.prompt,
              aspect_ratio: progressData.aspect_ratio,
              model: progressData.model,
              provider: progressData.provider,
            })

            // Store progress metadata for this tool call
            // Always update to preserve metadata even after completion
            setImageGenerationProgress((prev) => {
              const updated = {
                ...prev,
                [imageToolCall.id]: {
                  prompt: progressData.prompt ?? prev[imageToolCall.id]?.prompt,
                  aspect_ratio: progressData.aspect_ratio ?? prev[imageToolCall.id]?.aspect_ratio,
                  model: progressData.model ?? prev[imageToolCall.id]?.model,
                  provider: progressData.provider ?? prev[imageToolCall.id]?.provider,
                  status: progressData.status ?? prev[imageToolCall.id]?.status,
                  progress: progressData.progress ?? prev[imageToolCall.id]?.progress,
                },
              }
              console.log('💾 Updated imageGenerationProgress:', updated)
              return updated
            })
          } else {
            console.warn('⚠️ No image tool call found for progress update')
          }
        } else {
          console.warn('⚠️ No assistant message with tool calls found')
        }

        return currentMessages
      })

      // Clear pending when generation is completed (after storing metadata)
      // But preserve the metadata so it stays visible in the purple component
      if (progressData.status === 'completed' || progressData.progress === 100) {
        console.log('✅ Image generation completed, clearing pending state')
        setPending(false)
        // Metadata is already stored above, so it will persist in the UI
      }
    },
    [sessionId, setMessagesWithLogging]
  )

  const handleAllMessages = useCallback(
    (data: TEvents['Socket::Session::AllMessages']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      console.log('👇all_messages', data.messages)
      setMessagesWithLogging(mergeToolCallResult(data.messages))
      scrollToBottom()
    },
    [sessionId, scrollToBottom]
  )

  const handleDone = useCallback(
    (data: TEvents['Socket::Session::Done']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      setPending(false)
      setMessagesWithLogging(
        produce((prev) => {
          const lastMsg = prev.at(-1)
          if (lastMsg && (lastMsg as any).isThinking) {
            prev.pop()
          }
        })
      )
      scrollToBottom()

      // after chat is done, update balance
      if (true) { // authStatus.is_logged_in
        queryClient.invalidateQueries({ queryKey: ['balance'] })
      }
    },
    [sessionId, scrollToBottom, queryClient]
  )

  const handleError = useCallback((data: TEvents['Socket::Session::Error']) => {
    setPending(false)
    toast.error('Error: ' + data.error, {
      closeButton: true,
      duration: 3600 * 1000,
      style: { color: 'red' },
    })
  }, [])

  // Handle generic error messages from backend
  const handleGenericError = useCallback((data: { type: 'error', message: string }) => {
    setPending(false)
    toast.error(data.message, {
      closeButton: true,
      duration: 5000, // Shorter duration for generic errors
      style: { color: 'red' },
    })
  }, [])

  const handleInfo = useCallback((data: TEvents['Socket::Session::Info']) => {
    if (data.session_id && data.session_id !== sessionId) {
      return
    }

    console.log('👇info event get', data)

    // Check if this is a video generation started message
    if (data.info && data.info.includes('video')) {
      console.log('🎥 Video generation started:', data.info)
      setPending('video')
      return
    }

    // Show toast for other info messages
    toast.info(data.info, {
      closeButton: true,
      duration: 10 * 1000,
    })
  }, [sessionId])

  const handleSessionInitialized = useCallback(
    (data: TEvents['Socket::Session::SessionInitialized']) => {
      // Backend generated a new session_id - update the URL
      console.log('🔄 Session initialized by backend:', data.session_id)
      if (data.canvas_id === canvasId) {
        window.history.pushState(
          {},
          '',
          `/canvas/${canvasId}?sessionId=${data.session_id}`
        )
      }

      // ✨ Add thinking indicator message
      setMessagesWithLogging(
        produce((prev) => {
          // Add the thinking message
          prev.push({
            role: 'assistant',
            content: '🧠 Analyzing your request and creating execution plan...',
            isThinking: true, // Custom flag to identify this as a thinking message
          } as AssistantMessage)
        })
      )
      setPending('text')
      scrollToBottom()
    },
    [canvasId, scrollToBottom]
  )

  useEffect(() => {
    const handleScroll = () => {
      if (scrollRef.current) {
        isAtBottomRef.current =
          scrollRef.current.scrollHeight - scrollRef.current.scrollTop <=
          scrollRef.current.clientHeight + 1
      }
    }
    const scrollEl = scrollRef.current
    scrollEl?.addEventListener('scroll', handleScroll)

    eventBus.on('Socket::Session::Delta', handleDelta)
    eventBus.on('Socket::Session::ToolCall', handleToolCall)
    eventBus.on(
      'Socket::Session::ToolCallPendingConfirmation',
      handleToolCallPendingConfirmation
    )
    eventBus.on('Socket::Session::ToolCallConfirmed', handleToolCallConfirmed)
    eventBus.on('Socket::Session::ToolCallCancelled', handleToolCallCancelled)
    eventBus.on('Socket::Session::ToolCallArguments', handleToolCallArguments)
    eventBus.on('Socket::Session::ToolCallResult', handleToolCallResult)
    eventBus.on('Socket::Session::ImageGenerated', handleImageGenerated)
    eventBus.on('Socket::Session::VideoGenerated', handleVideoGenerated)
    eventBus.on('Socket::Session::ImageGenerationProgress', handleImageGenerationProgress)
    eventBus.on('Socket::Session::AllMessages', handleAllMessages)
    eventBus.on('Socket::Session::Done', handleDone)
    eventBus.on('Socket::Session::Error', handleError)
    eventBus.on('Socket::Session::Info', handleInfo)
    eventBus.on('Socket::Session::SessionInitialized', handleSessionInitialized)

    // Handle generic error messages from backend
    eventBus.on('*', (type, data) => {
      if (type === 'error') {
        handleGenericError(data as any)
      }
    })
    return () => {
      scrollEl?.removeEventListener('scroll', handleScroll)

      eventBus.off('Socket::Session::Delta', handleDelta)
      eventBus.off('Socket::Session::ToolCall', handleToolCall)
      eventBus.off(
        'Socket::Session::ToolCallPendingConfirmation',
        handleToolCallPendingConfirmation
      )
      eventBus.off(
        'Socket::Session::ToolCallConfirmed',
        handleToolCallConfirmed
      )
      eventBus.off(
        'Socket::Session::ToolCallCancelled',
        handleToolCallCancelled
      )
      eventBus.off(
        'Socket::Session::ToolCallArguments',
        handleToolCallArguments
      )
      eventBus.off('Socket::Session::ToolCallResult', handleToolCallResult)
      eventBus.off('Socket::Session::ImageGenerated', handleImageGenerated)
      eventBus.off('Socket::Session::VideoGenerated', handleVideoGenerated)
      eventBus.off('Socket::Session::ImageGenerationProgress', handleImageGenerationProgress)
      eventBus.off('Socket::Session::AllMessages', handleAllMessages)
      eventBus.off('Socket::Session::Done', handleDone)
      eventBus.off('Socket::Session::Error', handleError)
      eventBus.off('Socket::Session::Info', handleInfo)
      eventBus.off('Socket::Session::SessionInitialized', handleSessionInitialized)

      // Cleanup generic error handler
      eventBus.off('*', (type, data) => {
        if (type === 'error') {
          handleGenericError(data as any)
        }
      })
    }
  })

  const initChat = useCallback(async () => {
    console.log('🔍 Chat: initChat called with sessionId:', sessionId)

    if (!sessionId) {
      console.log('🔍 Chat: No sessionId, skipping initChat')
      return
    }

    try {
      console.log('🔍 Chat: Fetching messages using getChatSession for sessionId:', sessionId)
      const msgs = await getChatSession(sessionId)
      console.log('🔍 Chat: Processed messages:', msgs.length, 'messages')

      const processedMessages = mergeToolCallResult(msgs)
      console.log('🔍 Chat: Setting messages to:', processedMessages.length, 'messages')
      console.log('🔍 Chat: First message:', processedMessages[0])

      setMessagesWithLogging(processedMessages)
      if (msgs.length > 0) {
        setInitCanvas(false)
      }

      scrollToBottom()
    } catch (error) {
      console.error('🔍 Chat: Error fetching messages:', error)
    }
  }, [sessionId, scrollToBottom, setInitCanvas])

  useEffect(() => {
    console.log('🔍 Chat: useEffect for initChat - session:', session?.id, 'sessionList:', sessionList?.length)
    // Only init chat if we have a session from the session list (not a generated ID)
    if (session && sessionList && sessionList.length > 0) {
      console.log('🔍 Chat: Calling initChat with session:', session.id)
      initChat()
    } else {
      console.log('🔍 Chat: Not calling initChat - session:', !!session, 'sessionList:', sessionList?.length)
    }
  }, [session, sessionList, initChat])

  const onSelectSession = (sessionId: string) => {
    setSession(sessionList.find((s) => s.id === sessionId) || null)
    window.history.pushState(
      {},
      '',
      `/canvas/${canvasId}?sessionId=${sessionId}`
    )
  }

  const onClickNewChat = () => {
    const newSession: Session = {
      id: nanoid(),
      title: t('chat:newChat'),
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      model: session?.model || 'gpt-4o',
      provider: session?.provider || 'openai',
    }

    setSessionList((prev) => [...prev, newSession])
    onSelectSession(newSession.id)
  }

  const onSendMessages = useCallback(
    (data: Message[], configs: { textModel: Model; toolList: ToolInfo[] }) => {
      setPending('text')
      setMessagesWithLogging(data)

      sendMessages({
        sessionId: sessionId!,
        canvasId: canvasId,
        newMessages: data,
        textModel: configs.textModel,
        toolList: configs.toolList,
        systemPrompt:
          localStorage.getItem('system_prompt') || DEFAULT_SYSTEM_PROMPT,
      })

      if (searchSessionId !== sessionId) {
        window.history.pushState(
          {},
          '',
          `/canvas/${canvasId}?sessionId=${sessionId}`
        )
      }

      scrollToBottom()
    },
    [canvasId, sessionId, searchSessionId, scrollToBottom]
  )

  const handleCancelChat = useCallback(() => {
    setPending(false)
  }, [])

  return (
    <PhotoProvider>
      <div className='flex flex-col h-screen relative'>
        {/* Chat messages */}

        <header className='flex items-center px-2 py-2 absolute top-0 z-1 w-full'>
          <div className='flex-1 min-w-0'>
            <SessionSelector
              session={session}
              sessionList={sessionList}
              onClickNewChat={onClickNewChat}
              onSelectSession={onSelectSession}
            />
          </div>

          {/* Share Template Button */}
          <Button
            variant="outline"
            size="sm"
            className="ml-2 shrink-0"
            onClick={() => setShowShareDialog(true)}
          >
            <Share2 className="h-4 w-4 mr-1" />
          </Button>

          <Blur className='absolute top-0 left-0 right-0 h-full -z-1' />
        </header>

        <ScrollArea className='h-[calc(100vh-45px)]' viewportRef={scrollRef}>
          {messages.length > 0 ? (
            <div className='flex flex-col flex-1 px-4 pb-50 pt-15 w-full max-w-full overflow-x-hidden'>
              {/* Messages */}
              {messages.map((message, idx) => (
                <div key={`${idx}`} className='flex flex-col gap-4 mb-2'>
                  {/* Regular message content */}
                  {typeof message.content == 'string' &&
                    (message.role !== 'tool' ? (
                      <MessageRegular
                        message={message}
                        content={message.content}
                      />
                    ) : message.tool_call_id &&
                      mergedToolCallIds.current.includes(
                        message.tool_call_id
                      ) ? (
                      <></>
                    ) : (
                      <ToolCallContent
                        expandingToolCalls={expandingToolCalls}
                        message={message}
                      />
                    ))}

                  {/* Mixed content messages */}
                  {Array.isArray(message.content) && (
                    <>
                      <MixedContentImages
                        contents={message.content}
                      />
                      <MixedContentText
                        message={message}
                        contents={message.content}
                      />
                    </>
                  )}

                  {message.role === 'assistant' &&
                    message.tool_calls &&
                    message.tool_calls.at(-1)?.function.name != 'finish' &&
                    message.tool_calls.map((toolCall, i) => {
                      return (
                        <ToolCallTag
                          key={toolCall.id}
                          toolCall={toolCall}
                          isExpanded={expandingToolCalls.includes(toolCall.id)}
                          imageGenerationProgress={imageGenerationProgress[toolCall.id]}
                          onToggleExpand={() => {
                            if (expandingToolCalls.includes(toolCall.id)) {
                              setExpandingToolCalls((prev) =>
                                prev.filter((id) => id !== toolCall.id)
                              )
                            } else {
                              setExpandingToolCalls((prev) => [
                                ...prev,
                                toolCall.id,
                              ])
                            }
                          }}
                          requiresConfirmation={pendingToolConfirmations.includes(
                            toolCall.id
                          )}
                          onConfirm={() => {
                            // 发送确认事件到后端
                            fetch('/api/tool_confirmation', {
                              method: 'POST',
                              headers: {
                                'Content-Type': 'application/json',
                              },
                              body: JSON.stringify({
                                session_id: sessionId,
                                tool_call_id: toolCall.id,
                                confirmed: true,
                              }),
                            })
                          }}
                          onCancel={() => {
                            // Send cancel event to backend
                            fetch('/api/tool_confirmation', {
                              method: 'POST',
                              headers: {
                                'Content-Type': 'application/json',
                              },
                              body: JSON.stringify({
                                session_id: sessionId,
                                tool_call_id: toolCall.id,
                                confirmed: false,
                              }),
                            })
                          }}
                        />
                      )
                    })}
                </div>
              ))}
              {pending && <ChatSpinner pending={pending} />}
              {pending && sessionId && (
                <ToolcallProgressUpdate sessionId={sessionId} />
              )}
            </div>
          ) : (
            <motion.div className='flex flex-col h-full p-4 items-start justify-start pt-16 select-none'>
              <motion.span
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className='text-muted-foreground text-3xl'
              >
                <ShinyText text='Hello, Creative People!' />
              </motion.span>
              <motion.span
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6 }}
                className='text-muted-foreground text-2xl'
              >
                <ShinyText text='How can I help you today?' />
              </motion.span>
            </motion.div>
          )}
        </ScrollArea>

        <div className='p-2 gap-2 sticky bottom-0'>
          <ChatTextarea
            sessionId={sessionId!}
            pending={!!pending}
            messages={messages}
            onSendMessages={onSendMessages}
            onCancelChat={handleCancelChat}
          />

          {/* 魔法生成组件 */}
          <ChatMagicGenerator
            sessionId={sessionId || ''}
            canvasId={canvasId}
            messages={messages}
            setMessages={setMessages}
            setPending={setPending}
            scrollToBottom={scrollToBottom}
          />

          {/* Frame generation component */}
          <ChatFrameGenerator
            sessionId={sessionId || ''}
            canvasId={canvasId}
            messages={messages}
            setMessages={setMessages}
            setPending={setPending}
            scrollToBottom={scrollToBottom}
          />
        </div>
      </div>

      {/* Share Template Dialog */}
      <ShareTemplateDialog
        open={showShareDialog}
        onOpenChange={setShowShareDialog}
        canvasId={canvasId}
        sessionId={sessionId || ''}
        messages={messages}
      />
    </PhotoProvider>
  )
}

export default ChatInterface
