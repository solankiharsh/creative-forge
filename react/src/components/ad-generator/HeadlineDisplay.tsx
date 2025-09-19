import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { 
  TrendingUp, 
  Copy, 
  ThumbsUp, 
  ThumbsDown, 
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Star,
  BarChart3
} from 'lucide-react'

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface HeadlineDisplayProps {
  headlines: string[]
  complianceResults: Record<string, ComplianceResult>
  onRegenerate: () => void
  isGenerating: boolean
}

export default function HeadlineDisplay({ 
  headlines, 
  complianceResults, 
  onRegenerate, 
  isGenerating 
}: HeadlineDisplayProps) {
  const [selectedHeadlines, setSelectedHeadlines] = useState<Set<number>>(new Set())
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)
  const [sortBy, setSortBy] = useState<'default' | 'compliance' | 'length'>('default')

  const getComplianceColor = (level: string) => {
    switch (level) {
      case 'green': return 'text-green-500'
      case 'yellow': return 'text-yellow-500'
      case 'red': return 'text-red-500'
      case 'blocked': return 'text-red-700'
      default: return 'text-gray-500'
    }
  }

  const getComplianceIcon = (level: string) => {
    switch (level) {
      case 'green': return <CheckCircle className="w-4 h-4" />
      case 'yellow': return <AlertTriangle className="w-4 h-4" />
      case 'red': return <XCircle className="w-4 h-4" />
      case 'blocked': return <XCircle className="w-4 h-4" />
      default: return null
    }
  }

  const getComplianceBadgeVariant = (level: string) => {
    switch (level) {
      case 'green': return 'default' as const
      case 'yellow': return 'secondary' as const
      case 'red': return 'destructive' as const
      case 'blocked': return 'destructive' as const
      default: return 'outline' as const
    }
  }

  const copyToClipboard = async (text: string, index: number) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedIndex(index)
      setTimeout(() => setCopiedIndex(null), 2000)
    } catch (error) {
      console.error('Failed to copy:', error)
    }
  }

  const toggleHeadlineSelection = (index: number) => {
    const newSelection = new Set(selectedHeadlines)
    if (newSelection.has(index)) {
      newSelection.delete(index)
    } else {
      newSelection.add(index)
    }
    setSelectedHeadlines(newSelection)
  }

  const sortedHeadlines = (headlines || []).sort((a, b) => {
    const indexA = (headlines || []).indexOf(a)
    const indexB = (headlines || []).indexOf(b)
    
    switch (sortBy) {
      case 'compliance':
        const complianceA = complianceResults[`headline_${indexA + 1}`]?.score || 0
        const complianceB = complianceResults[`headline_${indexB + 1}`]?.score || 0
        return complianceB - complianceA
      case 'length':
        return a.length - b.length
      default:
        return indexA - indexB
    }
  })

  const getOverallComplianceStats = () => {
    // Handle null/undefined complianceResults
    if (!complianceResults || typeof complianceResults !== 'object') {
      return { total: 0, compliant: 0, averageScore: 0 }
    }
    
    const results = Object.values(complianceResults)
    const total = results.length
    const compliant = results.filter(r => r && r.is_compliant).length
    const averageScore = results.reduce((sum, r) => sum + (r?.score || 0), 0) / total || 0
    
    return { total, compliant, averageScore }
  }

  const stats = getOverallComplianceStats()

  return (
    <Card className="bg-slate-800/50 border-slate-700">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-white flex items-center gap-2">
            <TrendingUp className="w-5 h-5" />
            Generated Headlines
            <Badge variant="outline" className="text-xs">
              {(headlines || []).length}
            </Badge>
          </CardTitle>
          
          <div className="flex items-center gap-2">
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="px-2 py-1 bg-slate-700 border border-slate-600 rounded text-white text-xs"
            >
              <option value="default">Default Order</option>
              <option value="compliance">Compliance Score</option>
              <option value="length">Length</option>
            </select>
            
            <Button
              onClick={onRegenerate}
              disabled={isGenerating}
              size="sm"
              variant="outline"
              className="text-white border-slate-600 hover:bg-slate-700"
            >
              <RefreshCw className={`w-4 h-4 mr-1 ${isGenerating ? 'animate-spin' : ''}`} />
              Regenerate
            </Button>
          </div>
        </div>

        {/* Compliance stats */}
        <div className="grid grid-cols-3 gap-4 mt-4">
          <div className="text-center p-2 bg-slate-700/30 rounded">
            <div className="text-lg font-bold text-white">{stats.total}</div>
            <div className="text-xs text-slate-400">Total</div>
          </div>
          <div className="text-center p-2 bg-slate-700/30 rounded">
            <div className="text-lg font-bold text-green-400">{stats.compliant}</div>
            <div className="text-xs text-slate-400">Compliant</div>
          </div>
          <div className="text-center p-2 bg-slate-700/30 rounded">
            <div className="text-lg font-bold text-blue-400">{Math.round(stats.averageScore)}%</div>
            <div className="text-xs text-slate-400">Avg Score</div>
          </div>
        </div>
      </CardHeader>
      
      <CardContent>
        <ScrollArea className="h-[500px]">
          <div className="space-y-3">
            {sortedHeadlines.map((headline, index) => {
              const originalIndex = (headlines || []).indexOf(headline)
              const complianceKey = `headline_${originalIndex + 1}`
              const compliance = complianceResults?.[complianceKey]
              const isSelected = selectedHeadlines.has(originalIndex)
              const isCopied = copiedIndex === originalIndex

              return (
                <motion.div
                  key={originalIndex}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className={`p-4 rounded-lg border transition-all ${
                    isSelected 
                      ? 'bg-blue-900/30 border-blue-500' 
                      : 'bg-slate-700/30 border-slate-600 hover:border-slate-500'
                  }`}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex-1">
                      <h3 className="text-white font-medium text-lg leading-tight mb-2">
                        {headline}
                      </h3>
                      
                      {compliance && (
                        <div className="flex items-center gap-2 mb-2">
                          <div className={`flex items-center gap-1 ${getComplianceColor(compliance.level)}`}>
                            {getComplianceIcon(compliance.level)}
                            <span className="text-sm font-medium">{compliance.score}%</span>
                          </div>
                          <Badge variant={getComplianceBadgeVariant(compliance.level)} className="text-xs">
                            {compliance.level.toUpperCase()}
                          </Badge>
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-1 ml-4">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => toggleHeadlineSelection(originalIndex)}
                        className={`p-1 ${isSelected ? 'text-blue-400' : 'text-slate-400 hover:text-white'}`}
                      >
                        <Star className={`w-4 h-4 ${isSelected ? 'fill-current' : ''}`} />
                      </Button>
                      
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => copyToClipboard(headline, originalIndex)}
                        className="p-1 text-slate-400 hover:text-white"
                      >
                        {isCopied ? (
                          <CheckCircle className="w-4 h-4 text-green-500" />
                        ) : (
                          <Copy className="w-4 h-4" />
                        )}
                      </Button>
                    </div>
                  </div>

                  {compliance && (
                    <div className="space-y-2">
                      {(compliance.violations || []).length > 0 && (
                        <div className="p-2 bg-red-900/20 border border-red-700/30 rounded text-xs">
                          <div className="text-red-300 font-medium mb-1">Issues:</div>
                          <ul className="text-red-200 space-y-1">
                            {(compliance.violations || []).map((violation, i) => (
                              <li key={i}>• {violation}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      
                      {(compliance.suggestions || []).length > 0 && (
                        <div className="p-2 bg-blue-900/20 border border-blue-700/30 rounded text-xs">
                          <div className="text-blue-300 font-medium mb-1">Suggestions:</div>
                          <ul className="text-blue-200 space-y-1">
                            {(compliance.suggestions || []).slice(0, 3).map((suggestion, i) => (
                              <li key={i}>• {suggestion}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Action buttons */}
                  <div className="flex items-center gap-2 mt-3 pt-3 border-t border-slate-600">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-green-400 hover:text-green-300 hover:bg-green-900/20"
                    >
                      <ThumbsUp className="w-3 h-3 mr-1" />
                      Good
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-red-400 hover:text-red-300 hover:bg-red-900/20"
                    >
                      <ThumbsDown className="w-3 h-3 mr-1" />
                      Poor
                    </Button>
                    <div className="flex-1" />
                    <span className="text-xs text-slate-500">
                      {headline.length} characters
                    </span>
                  </div>
                </motion.div>
              )
            })}
          </div>
        </ScrollArea>

        {selectedHeadlines.size > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-4 p-3 bg-blue-900/20 border border-blue-700/30 rounded-lg"
          >
            <div className="flex items-center justify-between">
              <span className="text-blue-300 text-sm">
                {selectedHeadlines.size} headline{selectedHeadlines.size !== 1 ? 's' : ''} selected
              </span>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  className="text-blue-400 border-blue-400 hover:bg-blue-900/30"
                >
                  Export Selected
                </Button>
                <Button
                  size="sm"
                  className="bg-blue-600 hover:bg-blue-700"
                >
                  Use for Social Ads
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </CardContent>
    </Card>
  )
}
