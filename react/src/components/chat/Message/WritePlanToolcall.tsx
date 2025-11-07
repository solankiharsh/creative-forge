import React, { useState } from 'react'
import { ChevronDown, ChevronRight, FileText, CheckCircle2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'

export default function WritePlanToolCall({ args }: { args: string }) {
  const [isExpanded, setIsExpanded] = useState(true)
  const { t } = useTranslation()

  let parsedArgs: {
    steps: {
      title: string
      description: string
    }[]
  } | null = null

  let isStreaming = false
  let partialSteps: { title: string; description: string }[] = []

  // Handle empty or invalid args
  if (!args || args.trim().length === 0) {
    isStreaming = true
  } else {
    try {
      parsedArgs = JSON.parse(args)

      // Validate structure
      if (parsedArgs && !parsedArgs.steps) {
        console.warn('WritePlanToolCall: Invalid args structure, missing steps:', parsedArgs)
        parsedArgs = null
      }
    } catch (error) {
      // Check if this looks like streaming/incomplete JSON
      const trimmed = args.trim()
      const looksLikeStreaming =
        trimmed === '' ||
        trimmed === '{' ||
        trimmed === '{}' ||
        (trimmed.startsWith('{') && !trimmed.endsWith('}')) ||
        (trimmed.includes('"steps"') && !trimmed.includes(']'))

      if (looksLikeStreaming) {
        isStreaming = true
        console.log('🔄 WritePlanToolCall: Streaming in progress, args:', trimmed.substring(0, 100))

        // Try to extract partial steps if possible
        try {
          // Look for partial steps array
          const stepsMatch = trimmed.match(/"steps"\s*:\s*\[(.*?)(\]|$)/s)
          if (stepsMatch) {
            const stepsContent = stepsMatch[1]
            // Try to extract individual step objects
            const stepMatches = stepsContent.matchAll(/\{\s*"title"\s*:\s*"([^"]*)"\s*,\s*"description"\s*:\s*"([^"]*)"?\s*/g)
            for (const match of stepMatches) {
              partialSteps.push({
                title: match[1] || '',
                description: match[2] || ''
              })
            }
          }
        } catch (e) {
          // Ignore partial parsing errors
        }
      } else {
        console.error('❌ WritePlanToolCall: Failed to parse args:', error, 'Args:', args)
      }
    }
  }

  return (
    <div className="bg-purple-50 dark:bg-purple-950/50 border border-purple-200 dark:border-purple-800 rounded-md shadow-sm overflow-hidden">
      {/* Header */}
      <div
        className="flex items-center justify-between p-3 cursor-pointer hover:bg-purple-100/50 dark:hover:bg-purple-900/30 transition-colors"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-2">
          <div className="bg-purple-200/70 dark:bg-purple-800 p-1 rounded">
            <FileText className="h-4 w-4 text-purple-700 dark:text-purple-300" />
          </div>

          <p className="font-bold text-purple-900 dark:text-purple-100">
            {t('chat:plan.title')}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {isStreaming ? (
            <div className="bg-blue-200 dark:bg-blue-800 text-blue-800 dark:text-blue-200 text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
              <div className="animate-pulse">●</div>
              {partialSteps.length > 0 ? `${partialSteps.length}...` : 'Loading...'}
            </div>
          ) : parsedArgs ? (
            <div className="bg-purple-200 dark:bg-purple-800 text-purple-800 dark:text-purple-200 text-xs px-2 py-0.5 rounded-full">
              {parsedArgs.steps.length}
            </div>
          ) : null}
          {isExpanded ? (
            <ChevronDown className="h-4 w-4 text-purple-600 dark:text-purple-400" />
          ) : (
            <ChevronRight className="h-4 w-4 text-purple-600 dark:text-purple-400" />
          )}
        </div>
      </div>

      {/* Collapsible Content */}
      {isExpanded && (
        <div className="border-t border-purple-200 dark:border-purple-950">
          <div className="p-3 space-y-2">
            {isStreaming ? (
              // Show streaming state
              partialSteps.length > 0 ? (
                // Show partial steps while streaming
                <>
                  {partialSteps.map((step, index) => (
                    <div
                      key={`partial-${index}`}
                      className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md p-3"
                    >
                      <div className="flex items-start gap-2">
                        <div className="bg-blue-100 dark:bg-blue-900 border border-blue-300 dark:border-blue-800 rounded-full p-0.5 mt-0.5 flex-shrink-0">
                          <div className="h-3 w-3 animate-pulse bg-blue-600 dark:bg-blue-400 rounded-full" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <h4 className="text-md font-bold text-gray-900 dark:text-gray-100 mb-1">
                            {index + 1}. {step.title || 'Loading...'}
                          </h4>
                          {step.description && (
                            <p className="text-gray-600 dark:text-gray-400 leading-relaxed">
                              {step.description}
                            </p>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                  <div className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md p-3">
                    <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                      <div className="animate-pulse">●</div>
                      <span className="text-sm">Streaming more steps...</span>
                    </div>
                  </div>
                </>
              ) : (
                // No partial data yet, show loading
                <div className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md p-3">
                  <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                    <div className="animate-pulse">●</div>
                    <span className="text-sm">Generating plan...</span>
                  </div>
                </div>
              )
            ) : parsedArgs && parsedArgs.steps && parsedArgs.steps.length > 0 ? (
              // Show complete steps
              parsedArgs.steps.map((step, index) => (
                <div
                  key={`${step.title}-${index}`}
                  className="bg-white dark:bg-gray-950 border border-purple-200 dark:border-purple-950 rounded-md p-3 hover:shadow-sm transition-shadow"
                >
                  <div className="flex items-start gap-2">
                    <div className="bg-purple-100 dark:bg-purple-900 border border-purple-300 dark:border-purple-950 rounded-full p-0.5 mt-0.5 flex-shrink-0">
                      <CheckCircle2 className="h-3 w-3 text-purple-600 dark:text-purple-400" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-md font-bold text-gray-900 dark:text-gray-100 mb-1">
                        {index + 1}. {step.title}
                      </h4>
                      {step.description && (
                        <p className="text-gray-600 dark:text-gray-400 leading-relaxed">
                          {step.description}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              ))
            ) : (
              // Fallback: show raw args if parsing failed
              <div className="bg-yellow-50 dark:bg-yellow-950/50 border border-yellow-200 dark:border-yellow-800 rounded-md p-3">
                <p className="text-sm text-yellow-800 dark:text-yellow-200">
                  Unable to parse plan. Raw data: {args.substring(0, 200)}
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
