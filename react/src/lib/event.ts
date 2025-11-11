import * as ISocket from '@/types/socket'
import mitt from 'mitt'

export type TCanvasAddImagesToChatEvent = {
  fileId: string
  base64?: string
  width: number
  height: number
}[]

export type TCanvasMagicGenerateEvent = {
  fileId: string
  base64: string
  width: number
  height: number
  timestamp: string
}

export type TCanvasFrameGenerateEvent = {
  frameId: string
  frameX: number
  frameY: number
  frameWidth: number
  frameHeight: number
  prompt: string
  aspectRatio: string
  duration: number
  models: any[] // ToolInfo[]
  textModel: any // Model
  inputImages?: string[] // Optional uploaded image file IDs
}

export type TMaterialAddImagesToChatEvent = {
  filePath: string
  fileName: string
  fileType: string
  width?: number
  height?: number
}[]

export type TCanvasImageEditPromptEvent = {
  prompt: string
  selectedTool: {
    provider: string
    id: string
  } | null
  image: TCanvasAddImagesToChatEvent[0]
}

export type TCanvasShowImageEditPromptEvent = {
  image: TCanvasAddImagesToChatEvent[0]
  position: { x: number; y: number }
  onClose: () => void
  onGenerate: (prompt: string, selectedTool: any) => void
}

export type TEvents = {
  // ********** Socket events - Start **********
  'Socket::Session::Error': ISocket.SessionErrorEvent
  'Socket::Session::Done': ISocket.SessionDoneEvent
  'Socket::Session::Info': ISocket.SessionInfoEvent
  'Socket::Session::SessionInitialized': ISocket.SessionInitializedEvent
  'Socket::Session::ImageGenerated': ISocket.SessionImageGeneratedEvent
  'Socket::Session::ImageGenerationProgress': {
    type: 'image_generation_progress';
    session_id?: string;
    data: {
      prompt?: string;
      aspect_ratio?: string;
      model?: string;
      provider?: string;
      status: string;
      progress: number;
      error?: string;
    };
  }
  'Socket::Session::ImagePlaceholderCreated': ISocket.SessionImagePlaceholderCreatedEvent
  'Socket::Session::ImagePlaceholderUpdated': ISocket.SessionImagePlaceholderUpdatedEvent
  'Socket::Session::VideoGenerated': ISocket.SessionVideoGeneratedEvent
  'Socket::Session::Delta': ISocket.SessionDeltaEvent
  'Socket::Session::ToolCall': ISocket.SessionToolCallEvent
  'Socket::Session::ToolCallArguments': ISocket.SessionToolCallArgumentsEvent
  'Socket::Session::ToolCallResult': ISocket.SessionToolCallResultEvent
  'Socket::Session::AllMessages': ISocket.SessionAllMessagesEvent
  'Socket::Session::ToolCallProgress': ISocket.SessionToolCallProgressEvent
  'Socket::Session::ToolCallPendingConfirmation': ISocket.SessionToolCallPendingConfirmationEvent
  'Socket::Session::ToolCallConfirmed': ISocket.SessionToolCallConfirmedEvent
  'Socket::Session::ToolCallCancelled': ISocket.SessionToolCallCancelledEvent
  // Generic error event
  'error': ISocket.GenericErrorEvent
  // ********** Socket events - End **********

  // ********** Canvas events - Start **********
  'Canvas::AddImagesToChat': TCanvasAddImagesToChatEvent
  'Canvas::MagicGenerate': TCanvasMagicGenerateEvent
  'Canvas::FrameGenerate': TCanvasFrameGenerateEvent
  'Canvas::ImageEditPrompt': TCanvasImageEditPromptEvent
  'Canvas::ShowImageEditPrompt': TCanvasShowImageEditPromptEvent
  'Canvas::HideImageEditPrompt': {}
  // ********** Canvas events - End **********

  // ********** Material events - Start **********
  'Material::AddImagesToChat': TMaterialAddImagesToChatEvent
  // ********** Material events - End **********
}

export const eventBus = mitt<TEvents>()
