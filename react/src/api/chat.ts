import { Message, Model } from '@/types/types'
import { ModelInfo, ToolInfo } from './model'

export const getChatSession = async (sessionId: string) => {
  const response = await fetch(`/api/chat_session/${sessionId}`)
  const data = await response.json()

  // Parse the JSON content from the database
  const parsedMessages = data.map((message: any) => {
    try {
      // Parse the content.text JSON string
      const parsedContent = JSON.parse(message.content.text)

      // Extract the correct content - prioritize the actual content field
      let content = parsedContent.content

      // If content is undefined or null, try other fields
      if (content === undefined || content === null) {
        if (parsedContent.text) {
          content = parsedContent.text
        } else if (typeof parsedContent === 'string') {
          content = parsedContent
        } else {
          // Last resort - convert to string
          content = JSON.stringify(parsedContent)
        }
      }

      // Ensure content is either string or array, never an object
      if (typeof content === 'object' && !Array.isArray(content)) {
        console.warn('Content is an object, converting to string:', content)
        content = JSON.stringify(content)
      }

      return {
        ...message,
        content: content,
        role: parsedContent.role || message.role,
        tool_calls: parsedContent.tool_calls || message.tool_calls,
        tool_call_id: parsedContent.tool_call_id || message.tool_call_id
      }
    } catch (error) {
      console.error('Error parsing message content:', error, message)
      // Fallback to original message if parsing fails
      return message
    }
  })

  return parsedMessages as Message[]
}

export const sendMessages = async (payload: {
  sessionId: string
  canvasId: string
  newMessages: Message[]
  textModel: Model
  toolList: ToolInfo[]
  systemPrompt: string | null
}) => {
  const response = await fetch(`/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      messages: payload.newMessages,
      canvas_id: payload.canvasId,
      session_id: payload.sessionId,
      text_model: payload.textModel,
      tool_list: payload.toolList,
      system_prompt: payload.systemPrompt,
    }),
  })
  const data = await response.json()
  return data as Message[]
}

export const cancelChat = async (sessionId: string) => {
  const response = await fetch(`/api/cancel/${sessionId}`, {
    method: 'POST',
  })
  return await response.json()
}
