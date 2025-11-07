import React, { useState } from 'react'
import { ChevronDown, ChevronRight, Search, ExternalLink, CheckCircle2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'

export default function WebSearchToolCall({ args, result }: { args: string; result?: string }) {
    const [isExpanded, setIsExpanded] = useState(true)
    const { t } = useTranslation()

    let parsedArgs: {
        query?: string
        domain?: string
        max_results?: number
    } | null = null

    let parsedResult: {
        success?: boolean
        query?: string
        domain?: string
        summary?: string
        sources?: string[]
        sources_count?: number
        key_insights?: string[]
        search_type?: string
        error?: string
    } | null = null

    try {
        parsedArgs = JSON.parse(args)
    } catch (error) {
        // Handle streaming/incomplete JSON
        console.log('WebSearchToolCall: Could not parse args:', args)
    }

    try {
        if (result) {
            parsedResult = JSON.parse(result)

            // Extract and clean summary if it's in a structured format
            if (parsedResult && parsedResult.summary && typeof parsedResult.summary === 'string') {
                // If summary contains "Structured results" or similar, try to extract the actual content
                const summaryText = parsedResult.summary
                if (summaryText.includes('Structured results') || summaryText.includes('Source')) {
                    // Try to extract the concise summary section if present
                    const conciseMatch = summaryText.match(/Concise summary\s*[•\-\n]*(.+?)(?:\n\n|$)/s)
                    if (conciseMatch && parsedResult) {
                        parsedResult.summary = conciseMatch[1].trim()
                    } else if (parsedResult) {
                        // Otherwise, use the first 500 chars as summary
                        parsedResult.summary = summaryText.substring(0, 500) + (summaryText.length > 500 ? '...' : '')
                    }
                }
            }
        }
    } catch (error) {
        // Handle streaming/incomplete JSON
        console.log('WebSearchToolCall: Could not parse result:', result)
    }

    const searchQuery = parsedArgs?.query || 'Unknown query'
    const domain = parsedArgs?.domain || parsedResult?.domain
    const isDomainSearch = !!domain

    return (
        <div className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md shadow-sm overflow-hidden">
            {/* Header */}
            <div
                className="flex items-center justify-between p-3 cursor-pointer hover:bg-blue-100/50 dark:hover:bg-blue-900/30 transition-colors"
                onClick={() => setIsExpanded(!isExpanded)}
            >
                <div className="flex items-center gap-2">
                    <div className="bg-blue-200/70 dark:bg-blue-800 p-1 rounded">
                        <Search className="h-4 w-4 text-blue-700 dark:text-blue-300" />
                    </div>
                    <div className="flex flex-col">
                        <p className="font-bold text-blue-900 dark:text-blue-100">
                            Web Search
                        </p>
                        {searchQuery && (
                            <p className="text-xs text-blue-700 dark:text-blue-300 truncate max-w-md">
                                {searchQuery}
                                {isDomainSearch && ` (${domain})`}
                            </p>
                        )}
                    </div>
                </div>
                <div className="flex items-center gap-2">
                    {parsedResult?.success && parsedResult.sources_count !== undefined && (
                        <div className="bg-blue-200 dark:bg-blue-800 text-blue-800 dark:text-blue-200 text-xs px-2 py-0.5 rounded-full">
                            {parsedResult.sources_count} {parsedResult.sources_count === 1 ? 'source' : 'sources'}
                        </div>
                    )}
                    {isExpanded ? (
                        <ChevronDown className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                    ) : (
                        <ChevronRight className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                    )}
                </div>
            </div>

            {/* Collapsible Content */}
            {isExpanded && (
                <div className="border-t border-blue-200 dark:border-blue-950">
                    <div className="p-3 space-y-3">
                        {/* Search Query Info */}
                        <div className="bg-white dark:bg-gray-950 border border-blue-200 dark:border-blue-950 rounded-md p-3">
                            <div className="flex items-start gap-2">
                                <Search className="h-4 w-4 text-blue-600 dark:text-blue-400 mt-0.5 flex-shrink-0" />
                                <div className="flex-1">
                                    <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 mb-1">
                                        Search Query
                                    </p>
                                    <p className="text-sm text-gray-700 dark:text-gray-300">
                                        {searchQuery}
                                    </p>
                                    {isDomainSearch && (
                                        <p className="text-xs text-blue-600 dark:text-blue-400 mt-1">
                                            🔍 Searching within: {domain}
                                        </p>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Results */}
                        {parsedResult ? (
                            parsedResult.success ? (
                                <>
                                    {/* Summary */}
                                    {parsedResult.summary && (
                                        <div className="bg-white dark:bg-gray-950 border border-blue-200 dark:border-blue-950 rounded-md p-3">
                                            <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 mb-2">
                                                Summary
                                            </p>
                                            <div className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed whitespace-pre-wrap">
                                                {parsedResult.summary.length > 1000
                                                    ? (
                                                        <>
                                                            {parsedResult.summary.substring(0, 1000)}
                                                            <span className="text-blue-600 dark:text-blue-400">... (truncated, see sources for full details)</span>
                                                        </>
                                                    )
                                                    : parsedResult.summary
                                                }
                                            </div>
                                        </div>
                                    )}

                                    {/* Key Insights */}
                                    {parsedResult.key_insights && parsedResult.key_insights.length > 0 && (
                                        <div className="bg-white dark:bg-gray-950 border border-blue-200 dark:border-blue-950 rounded-md p-3">
                                            <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 mb-2">
                                                Key Insights
                                            </p>
                                            <ul className="space-y-1">
                                                {parsedResult.key_insights.map((insight, index) => (
                                                    <li key={index} className="text-sm text-gray-700 dark:text-gray-300 flex items-start gap-2">
                                                        <CheckCircle2 className="h-3 w-3 text-blue-600 dark:text-blue-400 mt-1 flex-shrink-0" />
                                                        <span>{insight}</span>
                                                    </li>
                                                ))}
                                            </ul>
                                        </div>
                                    )}

                                    {/* Sources */}
                                    {parsedResult.sources && parsedResult.sources.length > 0 && (
                                        <div className="bg-white dark:bg-gray-950 border border-blue-200 dark:border-blue-950 rounded-md p-3">
                                            <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 mb-2">
                                                Sources ({parsedResult.sources.length})
                                            </p>
                                            <div className="space-y-2">
                                                {parsedResult.sources.map((source, index) => (
                                                    <a
                                                        key={index}
                                                        href={source}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                        className="flex items-center gap-2 text-sm text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 hover:underline transition-colors"
                                                    >
                                                        <ExternalLink className="h-3 w-3 flex-shrink-0" />
                                                        <span className="truncate">{source}</span>
                                                    </a>
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </>
                            ) : (
                                <div className="bg-yellow-50 dark:bg-yellow-950/50 border border-yellow-200 dark:border-yellow-800 rounded-md p-3">
                                    <p className="text-sm text-yellow-800 dark:text-yellow-200">
                                        ❌ Search failed: {parsedResult.error || 'Unknown error'}
                                    </p>
                                </div>
                            )
                        ) : result ? (
                            // Show raw result if parsing failed
                            <div className="bg-white dark:bg-gray-950 border border-blue-200 dark:border-blue-950 rounded-md p-3">
                                <p className="text-sm text-gray-600 dark:text-gray-400">
                                    {result.substring(0, 500)}...
                                </p>
                            </div>
                        ) : (
                            // Loading state
                            <div className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-md p-3">
                                <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                                    <div className="animate-pulse">●</div>
                                    <span className="text-sm">Searching...</span>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    )
}

