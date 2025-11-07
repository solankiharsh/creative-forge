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
import WebSearchToolCall from './WebSearchToolcall'
import ToolCallContentV2 from './ToolCallContent'
import { useTranslation } from 'react-i18next'

type ToolCallTagProps = {
  toolCall: ToolCall
  isExpanded: boolean
  onToggleExpand: () => void
  requiresConfirmation?: boolean
  onConfirm?: () => void
  onCancel?: () => void
}

const ToolCallTag: React.FC<ToolCallTagProps> = ({
  toolCall,
  isExpanded,
  onToggleExpand,
  requiresConfirmation = false,
  onConfirm,
  onCancel,
}) => {
  const { name, arguments: inputs } = toolCall.function
  const { t } = useTranslation()

  if (name == 'prompt_user_multi_choice') {
    return <MultiChoicePrompt />
  }
  if (name == 'prompt_user_single_choice') {
    return <SingleChoicePrompt />
  }
  if (name == 'write_plan') {
    return <WritePlanToolCall args={inputs} />
  }
  if (name == 'web_search') {
    return <WebSearchToolCall args={inputs} result={toolCall.result} />
  }
  if (name.startsWith('transfer_to')) {
    return null
  }

  const needsConfirmation = requiresConfirmation

  let parsedArgs = null
  let isStreaming = false
  let partialArgs: Record<string, any> = {}

  try {
    parsedArgs = JSON.parse(inputs)
  } catch (error) {
    // Check if this looks like incomplete JSON (streaming in progress)
    const trimmedInput = inputs.trim()

    // Detect various streaming states:
    // 1. Empty or just "{" 
    // 2. Starts with "{" but doesn't end with "}"
    // 3. Has unclosed quotes or incomplete structure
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
      // This is likely streaming in progress, don't log errors
      isStreaming = true

      // Debug: Log the streaming input
      console.log('🔄 Streaming tool arguments:', name)
      console.log('   Input length:', trimmedInput.length)
      console.log('   Input preview:', trimmedInput.substring(0, 200))
      console.log('   Full input:', trimmedInput)

      // Try to extract partial arguments while streaming
      // Strategy: manually parse the JSON string character by character
      try {
        let currentKey = ''
        let currentValue = ''
        let inKey = false
        let inValue = false
        let escapeNext = false

        for (let i = 0; i < trimmedInput.length; i++) {
          const char = trimmedInput[i]

          if (escapeNext) {
            if (inKey) currentKey += char
            if (inValue) currentValue += char
            escapeNext = false
            continue
          }

          if (char === '\\') {
            escapeNext = true
            if (inKey) currentKey += char
            if (inValue) currentValue += char
            continue
          }

          if (char === '"' && !escapeNext) {
            if (!inKey && !inValue) {
              // Starting a key
              inKey = true
              currentKey = ''
            } else if (inKey) {
              // Ending a key
              inKey = false
            } else if (inValue) {
              // Ending a value
              inValue = false
              if (currentKey && currentValue !== undefined) {
                partialArgs[currentKey] = currentValue
              }
              currentKey = ''
              currentValue = ''
            }
          } else if (char === ':' && !inKey && !inValue) {
            // About to start value
            // Skip whitespace
            let j = i + 1
            while (j < trimmedInput.length && /\s/.test(trimmedInput[j])) j++
            if (j < trimmedInput.length && trimmedInput[j] === '"') {
              inValue = true
              currentValue = ''
              i = j // Skip to the opening quote
            }
          } else if (inKey) {
            currentKey += char
          } else if (inValue) {
            currentValue += char
          }
        }

        // If we're still in a value (streaming in progress), save what we have
        if (inValue && currentKey) {
          partialArgs[currentKey] = currentValue
        }

        // Debug: Log what we extracted
        console.log('✅ Extracted partial args for', name)
        console.log('   Args count:', Object.keys(partialArgs).length)
        console.log('   Args keys:', Object.keys(partialArgs))
        console.log('   Args:', JSON.stringify(partialArgs, null, 2))
      } catch (e) {
        // Ignore parsing errors for partial content
        console.debug('Partial JSON parsing error:', e)
      }
    } else {
      // This might be a real error, try to clean and parse
      try {
        const cleanedInput = trimmedInput
        const jsonEndIndex = cleanedInput.lastIndexOf('}')
        if (jsonEndIndex > 0) {
          const jsonPart = cleanedInput.substring(0, jsonEndIndex + 1)
          parsedArgs = JSON.parse(jsonPart)
        }
      } catch (cleanError) {
        // Only log actual errors for debugging (not streaming issues)
        if (trimmedInput.length > 2 && !trimmedInput.startsWith('{')) {
          console.error('❌ Tool argument parsing error:', cleanError)
        }
      }
    }
  }

  // Normal mode style
  return (
    <div className="bg-green-50 dark:bg-green-950/50 border border-green-200 dark:border-green-800 rounded-md shadow-sm overflow-hidden">
      {/* Header */}
      <div
        className="flex items-center justify-between p-3 cursor-pointer hover:bg-green-100/50 dark:hover:bg-green-900/30 transition-colors"
        onClick={onToggleExpand}
      >
        <div className="flex items-center gap-2">
          <div className="bg-green-200/70 dark:bg-green-800 p-1 rounded">
            <svg
              className="w-4 h-4 text-green-700 dark:text-green-300"
              fill="currentColor"
              viewBox="0 0 24 24"
              xmlns="http://www.w3.org/2000/svg"
              aria-hidden="true"
            >
              <path
                clipRule="evenodd"
                fillRule="evenodd"
                d="M20.599 1.5c-.376 0-.743.111-1.055.32l-5.08 3.385a18.747 18.747 0 0 0-3.471 2.987 10.04 10.04 0 0 1 4.815 4.815 18.748 18.748 0 0 0 2.987-3.472l3.386-5.079A1.902 1.902 0 0 0 20.599 1.5Zm-8.3 14.025a18.76 18.76 0 0 0 1.896-1.207 8.026 8.026 0 0 0-4.513-4.513A18.75 18.75 0 0 0 8.475 11.7l-.278.5a5.26 5.26 0 0 1 3.601 3.602l.502-.278ZM6.75 13.5A3.75 3.75 0 0 0 3 17.25a1.5 1.5 0 0 1-1.601 1.497.75.75 0 0 0-.7 1.123 5.25 5.25 0 0 0 9.8-2.62 3.75 3.75 0 0 0-3.75-3.75Z"
              ></path>
            </svg>
          </div>

          <div className="font-bold text-green-900 dark:text-green-100 leading-relaxed break-all">
            {TOOL_CALL_NAME_MAPPING[name] ?? name}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {needsConfirmation && (
            <div className="bg-yellow-200 dark:bg-yellow-800 text-yellow-800 dark:text-yellow-200 text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
              <AlertTriangle className="h-3 w-3" />
              {t('chat.toolCall.requiresConfirmation', 'Needs Confirmation')}
            </div>
          )}
          {!needsConfirmation && toolCall.result === '工具调用已取消' && (
            <div className="bg-gray-200 dark:bg-gray-800 text-gray-800 dark:text-gray-200 text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
              <X className="h-3 w-3" />
              {t('chat.toolCall.cancelled', 'Cancelled')}
            </div>
          )}
          {isStreaming && (
            <div className="bg-blue-200 dark:bg-blue-800 text-blue-800 dark:text-blue-200 text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
              <div className="animate-pulse">●</div>
              {Object.keys(partialArgs).length > 0
                ? `${Object.keys(partialArgs).length} ${t('chat.toolCall.streaming', 'Streaming...')}`
                : t('chat.toolCall.streaming', 'Loading...')}
            </div>
          )}
          {!isStreaming && parsedArgs && Object.keys(parsedArgs).length > 0 && (
            <div className="bg-green-200 dark:bg-green-800 text-green-800 dark:text-green-200 text-xs px-2 py-0.5 rounded-full">
              {Object.keys(parsedArgs).length}
            </div>
          )}
          {isExpanded ? (
            <ChevronDown className="h-4 w-4 text-green-600 dark:text-green-400" />
          ) : (
            <ChevronRight className="h-4 w-4 text-green-600 dark:text-green-400" />
          )}
        </div>
      </div>

      {/* Collapsible Content */}
      {isExpanded && (
        <div className="border-t border-green-200 dark:border-green-950">
          <div className="p-3">
            {isStreaming ? (
              <div className="space-y-2">
                {/* Show partial arguments as they stream */}
                {Object.keys(partialArgs).length > 0 ? (
                  Object.entries(partialArgs).map(([key, value]) => (
                    <div
                      key={key}
                      className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md p-3"
                    >
                      <div className="flex flex-col gap-1">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-blue-900 dark:text-blue-100">
                            {key}:
                          </span>
                          <div className="flex items-center gap-1 text-blue-600 dark:text-blue-400">
                            <div className="animate-pulse text-xs">●</div>
                            <span className="text-xs">{t('chat.toolCall.streaming', 'Streaming...')}</span>
                          </div>
                        </div>
                        <div className="text-gray-700 dark:text-gray-300 leading-relaxed break-words whitespace-pre-wrap">
                          {String(value)}
                        </div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md p-3">
                    <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                      <div className="animate-pulse">●</div>
                      <span className="text-sm">{t('chat.toolCall.streaming', 'Streaming response...')}</span>
                    </div>
                  </div>
                )}
              </div>
            ) : parsedArgs && Object.keys(parsedArgs).length > 0 ? (
              <div className="space-y-2">
                {Object.entries(parsedArgs).map(([key, value]) => (
                  <div
                    key={key}
                    className="bg-white dark:bg-gray-950 border border-green-200 dark:border-green-950 rounded-md p-3 hover:shadow-sm transition-shadow"
                  >
                    <div className="flex flex-col gap-1">
                      <span className="font-bold text-green-900 dark:text-green-100">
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
              <div className="bg-white dark:bg-gray-950 border border-green-200 dark:border-green-950 rounded-md p-3 hover:shadow-sm transition-shadow">
                <div className="text-gray-600 dark:text-gray-400 leading-relaxed break-all">
                  {inputs}
                </div>
              </div>
            )}
            {toolCall.result && <ToolCallContentV2 content={toolCall.result} />}

            {/* Confirm button - only show when needed */}
            {needsConfirmation && (
              <div className="mt-4 pt-4 border-t border-green-200 dark:border-green-800">
                <div className="flex gap-2">
                  <Button
                    onClick={onConfirm}
                    className="flex-1 bg-green-600 hover:bg-green-700 text-white"
                  >
                    <Check className="h-4 w-4 mr-2" />
                    {t('chat.toolCall.confirm', 'Confirm')}
                  </Button>
                  <Button
                    onClick={onCancel}
                    variant="outline"
                    className="flex-1 border-green-300 text-green-700 hover:bg-green-100"
                  >
                    <X className="h-4 w-4 mr-2" />
                    {t('chat.toolCall.cancel', 'Cancel')}
                  </Button>
                </div>
              </div>
            )}

            {/* Cancel status display */}
            {!needsConfirmation && toolCall.result === '工具调用已取消' && (
              <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-800">
                <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400">
                  <X className="h-4 w-4" />
                  <span className="text-sm">Tool call cancelled</span>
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
