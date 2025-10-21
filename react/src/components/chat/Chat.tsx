import { sendMessages } from '@/api/chat'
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
    [sessionId]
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

      // 自动展开需要确认的工具调用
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

      // 更新工具调用的状态
      setMessagesWithLogging(
        produce((prev) => {
          prev.forEach((msg) => {
            if (msg.role === 'assistant' && msg.tool_calls) {
              msg.tool_calls.forEach((tc) => {
                if (tc.id === data.id) {
                  // 添加取消状态标记
                  tc.result = '工具调用已取消'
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
              // 检查是否是待确认的工具调用，如果是则跳过参数追加
              if (pendingToolConfirmations.includes(data.id)) {
                return
              }
              toolCall.function.arguments += data.text
            }
          }
        })
      )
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
      setPending('image')
    },
    [canvasId, sessionId]
  )

  const handleAllMessages = useCallback(
    (data: TEvents['Socket::Session::AllMessages']) => {
      if (data.session_id && data.session_id !== sessionId) {
        return
      }

      setMessagesWithLogging(() => {
        console.log('👇all_messages', data.messages)
        return data.messages
      })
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
      scrollToBottom()

      // 聊天输出完毕后更新余额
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

  const handleInfo = useCallback((data: TEvents['Socket::Session::Info']) => {
    toast.info(data.info, {
      closeButton: true,
      duration: 10 * 1000,
    })
  }, [])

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
    eventBus.on('Socket::Session::AllMessages', handleAllMessages)
    eventBus.on('Socket::Session::Done', handleDone)
    eventBus.on('Socket::Session::Error', handleError)
    eventBus.on('Socket::Session::Info', handleInfo)
    eventBus.on('Socket::Session::SessionInitialized', handleSessionInitialized)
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
      eventBus.off('Socket::Session::AllMessages', handleAllMessages)
      eventBus.off('Socket::Session::Done', handleDone)
      eventBus.off('Socket::Session::Error', handleError)
      eventBus.off('Socket::Session::Info', handleInfo)
      eventBus.off('Socket::Session::SessionInitialized', handleSessionInitialized)
    }
  })

  const initChat = useCallback(async () => {
    console.log('🔍 Chat: initChat called with sessionId:', sessionId)

    if (!sessionId) {
      console.log('🔍 Chat: No sessionId, skipping initChat')
      return
    }

    try {
      console.log('🔍 Chat: Fetching messages from /api/chat_session/' + sessionId)
      const resp = await fetch('/api/chat_session/' + sessionId)
      const data = await resp.json()
      console.log('🔍 Chat: API response:', data)

      const msgs = data?.length ? data : []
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
          {(() => {
            console.log('🔍 Chat: Rendering messages, length:', messages.length);
            console.log('🔍 Chat: Messages array:', messages);
            console.log('🔍 Chat: First message:', messages[0]);
            console.log('🔍 Chat: Messages.length > 0?', messages.length > 0);
            console.log('🔍 Chat: Will render messages?', messages.length > 0);
            return null;
          })()}
          {messages.length > 0 ? (
            <div className='flex flex-col flex-1 px-4 pb-50 pt-15'>
              {/* Messages */}
              {messages.map((message, idx) => {
                console.log('🔍 Chat: Rendering message', idx, ':', message.role, typeof message.content);
                console.log('🔍 Chat: Message content:', message.content);
                console.log('🔍 Chat: Is array?', Array.isArray(message.content));
                if (Array.isArray(message.content)) {
                  console.log('🔍 Chat: Array length:', message.content.length);
                  console.log('🔍 Chat: First element:', message.content[0]);
                }
                return (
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

                    {/* Object content - handle database object format */}
                    {(typeof message.content == 'object' && message.content !== null && !Array.isArray(message.content)) &&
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

                    {/* Array content - handle database array format with MessageRegular */}
                    {Array.isArray(message.content) && message.content.length === 1 && message.content[0].type === 'text' &&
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

                    {/* Array content - handle database array format */}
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
                              // 发送取消事件到后端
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
                )
              })}
              {pending && <ChatSpinner pending={pending} />}
              {pending && sessionId && (
                <ToolcallProgressUpdate sessionId={sessionId} />
              )}
            </div>
          ) : (
            <div>
              {(() => {
                console.log('🔍 Chat: Showing welcome message, messages.length:', messages.length);
                console.log('🔍 Chat: Messages array in else:', messages);
                return null;
              })()}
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
            </div>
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
