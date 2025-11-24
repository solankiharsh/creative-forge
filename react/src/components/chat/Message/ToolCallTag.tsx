import { Button } from '@/components/ui/button'
import { TOOL_CALL_NAME_MAPPING } from '@/constants'
import { ToolCall } from '@/types/types'
import {
  ChevronDown,
  ChevronRight,
  AlertTriangle,
  Check,
  X,
} from 'lucide-react'
import MultiChoicePrompt from '../MultiChoicePrompt'
import SingleChoicePrompt from '../SingleChoicePrompt'
import WritePlanToolCall from './WritePlanToolcall'
import ToolCallContentV2 from './ToolCallContent'
import { useTranslation } from 'react-i18next'

type ToolCallTagProps = {
  toolCall: ToolCall
  isExpanded: boolean
  onToggleExpand: () => void
  requiresConfirmation?: boolean
  onConfirm?: () => void
  onCancel?: () => void
  imageGenerationProgress?: {
    prompt?: string
    aspect_ratio?: string
    model?: string
    provider?: string
    status?: string
    progress?: number
  }
}

const ToolCallTag: React.FC<ToolCallTagProps> = ({
  toolCall,
  isExpanded,
  onToggleExpand,
  requiresConfirmation = false,
  onConfirm,
  onCancel,
  imageGenerationProgress,
}) => {
  const { name, arguments: inputs } = toolCall.function
  const { t } = useTranslation()

  // Debug logging
  if (imageGenerationProgress) {
    console.log('🎨 ToolCallTag received progress:', {
      toolCallId: toolCall.id,
      progress: imageGenerationProgress,
    })
  }

  if (name == 'prompt_user_multi_choice') {
    return <MultiChoicePrompt />
  }
  if (name == 'prompt_user_single_choice') {
    return <SingleChoicePrompt />
  }
  if (name == 'write_plan') {
    return <WritePlanToolCall args={inputs} />
  }
  if (name.startsWith('transfer_to')) {
    return null
  }

  const needsConfirmation = requiresConfirmation

  let parsedArgs: Record<string, any> | null = null
  let isStreaming = false

  try {
    parsedArgs = JSON.parse(inputs)
  } catch (error) {
    // Check if this looks like incomplete JSON (streaming in progress)
    const trimmedInput = inputs.trim()
    const looksLikeStreamingJSON =
      trimmedInput.length === 0 ||
      trimmedInput === '{' ||
      trimmedInput === '{}' ||
      (trimmedInput.startsWith('{') && !trimmedInput.endsWith('}')) ||
      (error instanceof SyntaxError && (
        error.message.includes('Unexpected end of JSON input') ||
        error.message.includes('Unterminated string')
      ))

    if (looksLikeStreamingJSON) {
      isStreaming = true

      // Try to extract prompt and aspect_ratio from incomplete JSON for real-time display
      const extractField = (fieldName: string) => {
        const pattern = new RegExp(`"${fieldName}"\\s*:\\s*"([^"]*)"`, 'g')
        const match = pattern.exec(trimmedInput)
        if (match && match[1]) {
          return match[1]
        }
        // Also try incomplete pattern (no closing quote)
        const incompletePattern = new RegExp(`"${fieldName}"\\s*:\\s*"([^"]*)$`)
        const incompleteMatch = incompletePattern.exec(trimmedInput)
        if (incompleteMatch && incompleteMatch[1]) {
          return incompleteMatch[1]
        }
        return null
      }

      // Create partial args for streaming display
      const prompt = extractField('prompt')
      const aspectRatio = extractField('aspect_ratio')

      if (prompt || aspectRatio) {
        parsedArgs = {}
        if (prompt) parsedArgs.prompt = prompt
        if (aspectRatio) parsedArgs.aspect_ratio = aspectRatio
      }
    } else {
      // Try to clean and parse
      try {
        const cleanedInput = inputs.trim()
        const jsonEndIndex = cleanedInput.lastIndexOf('}')
        if (jsonEndIndex > 0) {
          const jsonPart = cleanedInput.substring(0, jsonEndIndex + 1)
          parsedArgs = JSON.parse(jsonPart)
        }
      } catch (cleanError) {
        console.error('Failed to parse even after cleaning:', cleanError)
      }
    }
  }

  // Purple-themed cards (like Seedream 4 in jaaz)
  return (
    <div className="bg-purple-50 dark:bg-purple-950/50 border border-purple-200 dark:border-purple-800 rounded-md shadow-sm overflow-hidden">
      {/* Header */}
      <div
        className="cursor-pointer hover:bg-purple-100/50 dark:hover:bg-purple-900/30 transition-colors"
        onClick={onToggleExpand}
      >
        <div className="flex items-center justify-between p-3">
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className="bg-purple-200/70 dark:bg-purple-800 p-1 rounded flex-shrink-0">
              {/* Purple lightning bolt icon */}
              <svg
                className="w-4 h-4 text-purple-700 dark:text-purple-300"
                fill="currentColor"
                viewBox="0 0 24 24"
                xmlns="http://www.w3.org/2000/svg"
                aria-hidden="true"
              >
                <path d="M13 2L3 14h8l-1 8 10-12h-8l1-8z" />
              </svg>
            </div>

            <div className="font-bold text-purple-900 dark:text-purple-100 leading-relaxed break-all min-w-0">
              {TOOL_CALL_NAME_MAPPING[name] ?? name}
            </div>

            {/* Show aspect_ratio in header if available from progress event */}
            {imageGenerationProgress?.aspect_ratio && (
              <div className="text-xs text-purple-700 dark:text-purple-300 bg-purple-200 dark:bg-purple-800 px-2 py-0.5 rounded flex-shrink-0">
                aspect_ratio: {imageGenerationProgress.aspect_ratio}
              </div>
            )}
          </div>
          <div className="flex items-center gap-2">
            {needsConfirmation && (
              <div className="bg-yellow-200 dark:bg-yellow-800 text-yellow-800 dark:text-yellow-200 text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
                <AlertTriangle className="h-3 w-3" />
                {t('chat.toolCall.requiresConfirmation', 'Needs Confirmation')}
              </div>
            )}
            {!needsConfirmation && toolCall.result === 'call cancelled' && (
              <div className="bg-gray-200 dark:bg-gray-800 text-gray-800 dark:text-gray-200 text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
                <X className="h-3 w-3" />
                {t('chat.toolCall.cancelled', 'Cancelled')}
              </div>
            )}
            {/* Removed streaming indicator - showing args is enough */}
            {!isStreaming && parsedArgs && Object.keys(parsedArgs).length > 0 && (
              <div className="bg-purple-200 dark:bg-purple-800 text-purple-800 dark:text-purple-200 text-xs px-2 py-0.5 rounded-full">
                {Object.keys(parsedArgs).length}
              </div>
            )}
            {isExpanded ? (
              <ChevronDown className="h-4 w-4 text-purple-600 dark:text-purple-400" />
            ) : (
              <ChevronRight className="h-4 w-4 text-purple-600 dark:text-purple-400" />
            )}
          </div>
        </div>

        {/* Show prompt preview in collapsed state if available */}
        {!isExpanded && imageGenerationProgress?.prompt && (
          <div className="px-3 pb-2 border-t border-purple-200 dark:border-purple-800">
            <div className="pt-2">
              <div className="text-xs font-semibold text-purple-800 dark:text-purple-200 mb-1">prompt:</div>
              <div className="text-xs text-purple-700 dark:text-purple-300 line-clamp-3 whitespace-pre-wrap">
                {imageGenerationProgress.prompt}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Collapsible Content */}
      {isExpanded && (
        <div className="border-t border-purple-200 dark:border-purple-950">
          <div className="p-3">
            {name === 'generate_campaign_concept' ? (
              // For generate_campaign_concept, don't show arguments at all (they're internal)
              <div className="space-y-2">
                {isStreaming && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="text-gray-600 dark:text-gray-400 text-sm italic">
                      Generating campaign concept...
                    </div>
                  </div>
                )}
              </div>
            ) : isStreaming && parsedArgs && Object.keys(parsedArgs).length > 0 ? (
              <div className="space-y-2">
                {/* Show prompt and aspect_ratio first if available during streaming or from progress event */}
                {(parsedArgs.aspect_ratio || imageGenerationProgress?.aspect_ratio) && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex flex-col gap-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-gray-900 dark:text-gray-100">
                          aspect_ratio:
                        </span>
                      </div>
                      <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words">
                        {String(imageGenerationProgress?.aspect_ratio || parsedArgs.aspect_ratio)}
                      </div>
                    </div>
                  </div>
                )}
                {(parsedArgs.prompt || imageGenerationProgress?.prompt) && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex flex-col gap-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-gray-900 dark:text-gray-100">
                          prompt:
                        </span>
                      </div>
                      <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words whitespace-pre-wrap">
                        {String(imageGenerationProgress?.prompt || parsedArgs.prompt)}
                        {!imageGenerationProgress?.prompt && inputs && typeof inputs === 'string' &&
                          inputs.includes('"prompt"') &&
                          !inputs.match(/"prompt"\s*:\s*"[^"]*"/) &&
                          inputs.match(/"prompt"\s*:\s*"[^"]*$/) && (
                            <span className="text-purple-500">...</span>
                          )}
                      </div>
                    </div>
                  </div>
                )}
                {/* Show other arguments if any */}
                {Object.entries(parsedArgs)
                  .filter(([key]) => {
                    // Hide internal parameters that shouldn't be shown to users
                    const hiddenKeys = ['prompt', 'aspect_ratio', 'user_prompt', 'persona', 'tool_call_id', 'provider', 'model', 'max_chapters']
                    return !hiddenKeys.includes(key)
                  })
                  .map(([key, value]) => (
                    <div
                      key={key}
                      className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3"
                    >
                      <div className="flex flex-col gap-1">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-gray-900 dark:text-gray-100">
                            {key}:
                          </span>
                          <div className="flex items-center gap-1 text-purple-600 dark:text-purple-400">
                            <div className="animate-pulse text-xs">●</div>
                            <span className="text-xs">{t('chat.toolCall.streaming', 'Streaming...')}</span>
                          </div>
                        </div>
                        <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words whitespace-pre-wrap">
                          {String(value)}
                        </div>
                      </div>
                    </div>
                  ))}
                {/* Show loading state if no arguments extracted yet */}
                {Object.keys(parsedArgs).length === 0 && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex items-center gap-2 text-purple-600 dark:text-purple-400">
                      <div className="animate-pulse">●</div>
                      <span className="text-sm">
                        {name.includes('image') || name.includes('generate')
                          ? 'Preparing image generation...'
                          : 'Preparing...'}
                      </span>
                    </div>
                  </div>
                )}
              </div>
            ) : parsedArgs && Object.keys(parsedArgs).filter(key => {
              // Filter out hidden keys for display
              const hiddenKeys = ['user_prompt', 'persona', 'tool_call_id', 'provider', 'model', 'max_chapters']
              return !hiddenKeys.includes(key)
            }).length > 0 ? (
              <div className="space-y-2">
                {/* Show prompt and aspect_ratio first if available from progress event or parsed args */}
                {(parsedArgs.aspect_ratio || imageGenerationProgress?.aspect_ratio) && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex flex-col gap-1">
                      <span className="font-bold text-gray-900 dark:text-gray-100">
                        aspect_ratio:
                      </span>
                      <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words whitespace-pre-wrap">
                        {String(imageGenerationProgress?.aspect_ratio || parsedArgs.aspect_ratio)}
                      </div>
                    </div>
                  </div>
                )}
                {(parsedArgs.prompt || imageGenerationProgress?.prompt) && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex flex-col gap-1">
                      <span className="font-bold text-gray-900 dark:text-gray-100">
                        prompt:
                      </span>
                      <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words whitespace-pre-wrap">
                        {String(imageGenerationProgress?.prompt || parsedArgs.prompt)}
                      </div>
                    </div>
                  </div>
                )}
                {/* Show other arguments */}
                {Object.entries(parsedArgs)
                  .filter(([key]) => {
                    // Hide internal parameters that shouldn't be shown to users
                    const hiddenKeys = ['prompt', 'aspect_ratio', 'user_prompt', 'persona', 'tool_call_id', 'provider', 'model', 'max_chapters']
                    return !hiddenKeys.includes(key)
                  })
                  .map(([key, value]) => (
                    <div
                      key={key}
                      className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3 hover:shadow-sm transition-shadow"
                    >
                      <div className="flex flex-col gap-1">
                        <span className="font-bold text-gray-900 dark:text-gray-100">
                          {key}:
                        </span>
                        <div className="text-gray-600 dark:text-gray-400 leading-relaxed break-all">
                          {typeof value == 'object'
                            ? JSON.stringify(value, null, 2)
                            : String(value)}
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            ) : (
              <div className="space-y-2">
                {/* Show prompt and aspect_ratio from progress event even if no parsed args */}
                {imageGenerationProgress?.aspect_ratio && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex flex-col gap-1">
                      <span className="font-bold text-gray-900 dark:text-gray-100">
                        aspect_ratio:
                      </span>
                      <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words">
                        {String(imageGenerationProgress.aspect_ratio)}
                      </div>
                    </div>
                  </div>
                )}
                {imageGenerationProgress?.prompt && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3">
                    <div className="flex flex-col gap-1">
                      <span className="font-bold text-gray-900 dark:text-gray-100">
                        prompt:
                      </span>
                      <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words whitespace-pre-wrap">
                        {String(imageGenerationProgress.prompt)}
                      </div>
                    </div>
                  </div>
                )}
                {/* Show raw inputs if no progress data and no parsed args */}
                {!imageGenerationProgress?.prompt && !imageGenerationProgress?.aspect_ratio && (
                  <div className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3 hover:shadow-sm transition-shadow">
                    <div className="text-gray-600 dark:text-gray-400 leading-relaxed break-all">
                      {inputs}
                    </div>
                  </div>
                )}
              </div>
            )}
            {toolCall.result && <ToolCallContentV2 content={toolCall.result} toolName={name} />}

            {/* Confirm button - only show when needed */}
            {needsConfirmation && (
              <div className="mt-4 pt-4 border-t border-purple-200 dark:border-purple-800">
                <div className="flex gap-2">
                  <Button
                    onClick={onConfirm}
                    className="flex-1 bg-purple-600 hover:bg-purple-700 text-white"
                  >
                    <Check className="h-4 w-4 mr-2" />
                    {t('chat.toolCall.confirm', 'Confirm')}
                  </Button>
                  <Button
                    onClick={onCancel}
                    variant="outline"
                    className="flex-1 border-purple-300 text-purple-700 hover:bg-purple-100 dark:border-purple-600 dark:text-purple-300 dark:hover:bg-purple-800"
                  >
                    <X className="h-4 w-4 mr-2" />
                    {t('chat.toolCall.cancel', 'Cancel')}
                  </Button>
                </div>
              </div>
            )}

            {/* Cancel status display */}
            {!needsConfirmation && toolCall.result === 'call cancelled' && (
              <div className="mt-4 pt-4 border-t border-purple-200 dark:border-purple-800">
                <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400">
                  <X className="h-4 w-4" />
                  <span className="text-sm">{t('chat.toolCall.cancelled', 'Call cancelled')}</span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default ToolCallTag
