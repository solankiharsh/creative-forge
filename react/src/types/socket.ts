import { ExcalidrawImageElement } from '@excalidraw/excalidraw/element/types'
import { BinaryFileData } from '@excalidraw/excalidraw/types'
import { Message, ToolCallFunctionName, ToolResultMessage } from './types'

export enum SessionEventType {
  Error = 'error',
  Done = 'done',
  Info = 'info',
  SessionInitialized = 'session_initialized',
  ImageGenerated = 'image_generated',
  VideoGenerated = 'video_generated',
  VideoGenerationStarted = 'video_generation_started',
  ImagePlaceholderCreated = 'image_placeholder_created',
  ImagePlaceholderUpdated = 'image_placeholder_updated',
  Delta = 'delta',
  ToolCall = 'tool_call',
  ToolCallArguments = 'tool_call_arguments',
  ToolCallResult = 'tool_call_result',
  AllMessages = 'all_messages',
  ToolCallProgress = 'tool_call_progress',
  ToolCallPendingConfirmation = 'tool_call_pending_confirmation',
  ToolCallConfirmed = 'tool_call_confirmed',
  ToolCallCancelled = 'tool_call_cancelled',
  ImageGenerationProgress = 'image_generation_progress',
}

export interface SessionBaseEvent {
  session_id: string
}

export interface SessionErrorEvent extends SessionBaseEvent {
  type: SessionEventType.Error
  error: string
}

export interface GenericErrorEvent {
  type: 'error'
  message: string
}
export interface SessionDoneEvent extends SessionBaseEvent {
  type: SessionEventType.Done
}
export interface SessionInfoEvent extends SessionBaseEvent {
  type: SessionEventType.Info
  info: string
}
export interface SessionInitializedEvent extends SessionBaseEvent {
  type: SessionEventType.SessionInitialized
  session_id: string
  canvas_id: string
  message: string
}
export interface SessionImageGeneratedEvent extends SessionBaseEvent {
  type: SessionEventType.ImageGenerated
  element: ExcalidrawImageElement
  file: BinaryFileData
  canvas_id: string
  image_url: string
}
export interface SessionVideoGeneratedEvent extends SessionBaseEvent {
  type: SessionEventType.VideoGenerated
  element: any
  file: BinaryFileData & { duration?: number }
  canvas_id: string
  video_url: string
}
export interface SessionVideoGenerationStartedEvent extends SessionBaseEvent {
  type: SessionEventType.VideoGenerationStarted
  message: string
}
export interface SessionImagePlaceholderCreatedEvent extends SessionBaseEvent {
  type: SessionEventType.ImagePlaceholderCreated
  element: ExcalidrawImageElement
  file: BinaryFileData
  canvas_id: string
  original_element_id: string
}
export interface SessionImagePlaceholderUpdatedEvent extends SessionBaseEvent {
  type: SessionEventType.ImagePlaceholderUpdated
  element: ExcalidrawImageElement
  file: BinaryFileData
  canvas_id: string
  placeholder_element_id: string
}

export interface SessionDeltaEvent extends SessionBaseEvent {
  type: SessionEventType.Delta
  text: string
}
export interface SessionToolCallEvent extends SessionBaseEvent {
  type: SessionEventType.ToolCall
  id: string
  name: ToolCallFunctionName
}
export interface SessionToolCallArgumentsEvent extends SessionBaseEvent {
  type: SessionEventType.ToolCallArguments
  id: string
  text: string
}
export interface SessionToolCallResultEvent extends SessionBaseEvent {
  type: SessionEventType.ToolCallResult
  id: string
  message: ToolResultMessage
}
export interface SessionAllMessagesEvent extends SessionBaseEvent {
  type: SessionEventType.AllMessages
  messages: Message[]
}
export interface SessionToolCallProgressEvent extends SessionBaseEvent {
  type: SessionEventType.ToolCallProgress
  tool_call_id: string
  update: string
}

export interface SessionImageGenerationProgressEvent extends SessionBaseEvent {
  type: SessionEventType.ImageGenerationProgress
  canvas_id?: string
  data: {
    prompt?: string
    aspect_ratio?: string
    model?: string
    provider?: string
    status: string
    progress: number
    error?: string
  }
}

export interface SessionToolCallPendingConfirmationEvent
  extends SessionBaseEvent {
  type: SessionEventType.ToolCallPendingConfirmation
  id: string
  name: ToolCallFunctionName
  arguments: string
}

export interface SessionToolCallConfirmedEvent extends SessionBaseEvent {
  type: SessionEventType.ToolCallConfirmed
  id: string
}

export interface SessionToolCallCancelledEvent extends SessionBaseEvent {
  type: SessionEventType.ToolCallCancelled
  id: string
}

export type SessionUpdateEvent =
  | SessionDeltaEvent
  | SessionToolCallEvent
  | SessionToolCallArgumentsEvent
  | SessionToolCallProgressEvent
  | SessionImageGenerationProgressEvent
  | SessionImageGeneratedEvent
  | SessionVideoGeneratedEvent
  | SessionVideoGenerationStartedEvent
  | SessionImagePlaceholderCreatedEvent
  | SessionImagePlaceholderUpdatedEvent
  | SessionAllMessagesEvent
  | SessionDoneEvent
  | SessionErrorEvent
  | SessionInfoEvent
  | SessionInitializedEvent
  | SessionToolCallResultEvent
  | SessionToolCallPendingConfirmationEvent
  | SessionToolCallConfirmedEvent
  | SessionToolCallCancelledEvent
