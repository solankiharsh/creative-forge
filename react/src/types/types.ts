import { OrderedExcalidrawElement } from '@excalidraw/excalidraw/element/types'
import { AppState, BinaryFiles } from '@excalidraw/excalidraw/types'

export type ToolCallFunctionName =
  | 'generate_image'
  | 'prompt_user_multi_choice'
  | 'prompt_user_single_choice'
  | 'write_plan'
  | 'web_search'
  | 'consult_persuasion_techniques'
  | 'generate_sketch_description'
  | 'generate_sketch_image'
  | 'generate_campaign_concept'
  | 'finish'

export type ToolCall = {
  id: string
  type: 'function'
  function: {
    name: ToolCallFunctionName
    arguments: string
  }
  result?: string // Only for manually merged message list by mergeToolCallResult
}
export type MessageContentType = MessageContent[] | string
export type MessageContent =
  | { text: string; type: 'text' }
  | { image_url: { url: string }; type: 'image_url' }

export type ToolResultMessage = {
  role: 'tool'
  tool_call_id: string
  content: string
}
export type AssistantMessage = {
  role: 'assistant'
  tool_calls?: ToolCall[]
  content?: MessageContent[] | string
}
export type UserMessage = {
  role: 'user'
  content: MessageContent[] | string
}
export type Message = UserMessage | AssistantMessage | ToolResultMessage

export type PendingType = 'text' | 'image' | 'video' | 'tool' | false

export interface ChatSession {
  id: string
  model: string
  provider: string
  title: string | null
  created_at: string
  updated_at: string
}
export interface MessageGroup {
  id: number
  role: string
  messages: Message[]
}

export enum EAgentState {
  IDLE = 'IDLE',
  RUNNING = 'RUNNING',
  FINISHED = 'FINISHED',
  ERROR = 'ERROR',
}

export type LLMConfig = {
  models: Record<
    string,
    {
      type?: 'text' | 'image' | 'video'
      is_custom?: boolean
      is_disabled?: boolean
    }
  >
  url: string
  api_key: string
  max_tokens?: number
  is_custom?: boolean
}

export interface AppStateWithVideos extends AppState {
  videoElements?: any[]
}

export type CanvasData = {
  elements: Readonly<OrderedExcalidrawElement[]>
  appState: AppStateWithVideos
  files: BinaryFiles
}

export type Session = {
  created_at: string
  id: string
  model: string
  provider: string
  title: string
  updated_at: string
}

export type Model = {
  provider: string
  model: string
  url: string
}

// WhatsApp/Telegram Ad interface matching backend dataclass
export interface WhatsAppTelegramAd {
  headline: string
  subHeadline: string
  copy: string
  image_url: string
  visual_description: string

  image_id?: string
  compliance_result?: {
    status: 'COMPLIANT' | 'NON-COMPLIANT'
    category: string
    evidence: string
    severity?: 'MAJOR' | 'MINOR' | 'N/A'
    recommendation?: string
    guidelines: string
    checked_at: string
  }
  compliance_error?: string
  visual_benefit_integration?: string
  visual_method?: string
  visual_instant_understanding?: string
  copy_text_psychological_elements_used?: string
}
