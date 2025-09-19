import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { 
  Brain, 
  FileText, 
  Target, 
  TrendingUp, 
  Share2, 
  Lightbulb,
  Calendar,
  Clock,
  BarChart3,
  Eye,
  EyeOff,
  ChevronDown,
  ChevronRight
} from 'lucide-react'

interface ContextMemory {
  id: string
  campaign_description: string
  document_analysis?: {
    key_topics?: string[]
    target_audience?: string[]
    summary?: string
    word_count?: number
    char_count?: number
  }
  generated_content: {
    headlines?: string[]
    ads?: any[]
    big_ideas?: any[]
  }
  compliance_scores: {
    headlines?: Record<string, any>
    ads?: Record<string, any>
    big_ideas?: Record<string, any>
  }
  timestamp: string
  usage_count: number
  last_used?: string
}

interface ContextMemoryDisplayProps {
  contextMemory: ContextMemory[]
  onSelectContext: (contextId: string) => void
  onDeleteContext: (contextId: string) => void
  selectedContextId?: string
}

export default function ContextMemoryDisplay({
  contextMemory,
  onSelectContext,
  onDeleteContext,
  selectedContextId
}: ContextMemoryDisplayProps) {
  const [expandedContexts, setExpandedContexts] = useState<Set<string>>(new Set())
  const [showDetails, setShowDetails] = useState(true)

  const toggleExpanded = (contextId: string) => {
    const newExpanded = new Set(expandedContexts)
    if (newExpanded.has(contextId)) {
      newExpanded.delete(contextId)
    } else {
      newExpanded.add(contextId)
    }
    setExpandedContexts(newExpanded)
  }

  const getComplianceScore = (scores: Record<string, any>) => {
    if (!scores) return 0
    const scoreValues = Object.values(scores).map((score: any) => score.score || 0)
    return scoreValues.length > 0 ? Math.round(scoreValues.reduce((a, b) => a + b, 0) / scoreValues.length) : 0
  }

  const getComplianceColor = (score: number) => {
    if (score >= 90) return 'text-green-400'
    if (score >= 70) return 'text-yellow-400'
    return 'text-red-400'
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString()
  }

  const formatTime = (dateString: string) => {
    return new Date(dateString).toLocaleTimeString()
  }

  const getContentSummary = (context: ContextMemory) => {
    const headlines = context.generated_content.headlines?.length || 0
    const ads = context.generated_content.ads?.length || 0
    const ideas = context.generated_content.big_ideas?.length || 0
    return { headlines, ads, ideas }
  }

  const getMemoryUsage = () => {
    const totalContexts = contextMemory.length
    const totalUsage = contextMemory.reduce((sum, ctx) => sum + ctx.usage_count, 0)
    const avgUsage = totalContexts > 0 ? Math.round(totalUsage / totalContexts) : 0
    return { totalContexts, totalUsage, avgUsage }
  }

  const memoryStats = getMemoryUsage()

  return (
    <div className="space-y-4">
      {/* Memory Statistics */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <Brain className="w-5 h-5" />
            Context Memory
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowDetails(!showDetails)}
              className="text-slate-400 hover:text-white ml-auto"
            >
              {showDetails ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </Button>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="text-center">
              <div className="text-2xl font-bold text-white">{memoryStats.totalContexts}</div>
              <div className="text-sm text-slate-400">Total Contexts</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-white">{memoryStats.totalUsage}</div>
              <div className="text-sm text-slate-400">Total Usage</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-white">{memoryStats.avgUsage}</div>
              <div className="text-sm text-slate-400">Avg Usage/Context</div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Context List */}
      {showDetails && (
        <div className="space-y-3">
          {contextMemory.length === 0 ? (
            <Card className="bg-slate-800/50 border-slate-700">
              <CardContent className="text-center py-8">
                <Brain className="w-12 h-12 text-slate-500 mx-auto mb-4" />
                <h3 className="text-white font-medium mb-2">No Context Memory Yet</h3>
                <p className="text-slate-400 text-sm">
                  Generate content to start building your context memory
                </p>
              </CardContent>
            </Card>
          ) : (
            contextMemory.map((context) => {
              const isExpanded = expandedContexts.has(context.id)
              const isSelected = selectedContextId === context.id
              const contentSummary = getContentSummary(context)
              const complianceScore = getComplianceScore(context.compliance_scores.headlines || {})
              
              return (
                <motion.div
                  key={context.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`border rounded-lg transition-all ${
                    isSelected 
                      ? 'border-blue-500 bg-blue-900/20' 
                      : 'border-slate-700 bg-slate-800/50 hover:border-slate-600'
                  }`}
                >
                  <div className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => toggleExpanded(context.id)}
                            className="p-1 h-auto text-slate-400 hover:text-white"
                          >
                            {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                          </Button>
                          <h4 className="text-white font-medium text-sm">
                            Context {context.id.slice(-8)}
                          </h4>
                          {isSelected && (
                            <Badge variant="secondary" className="text-xs">
                              Selected
                            </Badge>
                          )}
                          <Badge 
                            variant="outline" 
                            className={`text-xs ${getComplianceColor(complianceScore)} border-current`}
                          >
                            {complianceScore}% Compliant
                          </Badge>
                        </div>
                        
                        <p className="text-slate-300 text-sm mb-2 line-clamp-2 ml-6">
                          {context.campaign_description}
                        </p>
                        
                        <div className="flex items-center gap-4 text-xs text-slate-400 ml-6">
                          <div className="flex items-center gap-1">
                            <TrendingUp className="w-3 h-3" />
                            {contentSummary.headlines} headlines
                          </div>
                          <div className="flex items-center gap-1">
                            <Share2 className="w-3 h-3" />
                            {contentSummary.ads} ads
                          </div>
                          <div className="flex items-center gap-1">
                            <Lightbulb className="w-3 h-3" />
                            {contentSummary.ideas} ideas
                          </div>
                          <div className="flex items-center gap-1">
                            <BarChart3 className="w-3 h-3" />
                            Used {context.usage_count} times
                          </div>
                        </div>
                        
                        <div className="flex items-center gap-4 text-xs text-slate-500 ml-6 mt-1">
                          <div className="flex items-center gap-1">
                            <Calendar className="w-3 h-3" />
                            {formatDate(context.timestamp)}
                          </div>
                          {context.last_used && (
                            <div className="flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              Last used: {formatDate(context.last_used)}
                            </div>
                          )}
                        </div>
                      </div>
                      
                      <div className="flex gap-2 ml-4">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => onSelectContext(context.id)}
                          className="text-slate-300 border-slate-600 hover:bg-slate-700"
                        >
                          Select
                        </Button>
                      </div>
                    </div>
                    
                    {isExpanded && (
                      <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="mt-4 ml-6 space-y-4"
                      >
                        {/* Document Analysis */}
                        {context.document_analysis && (
                          <div className="p-3 bg-slate-700/50 rounded-lg">
                            <h5 className="text-white font-medium text-sm mb-2 flex items-center gap-2">
                              <FileText className="w-4 h-4" />
                              Document Analysis
                            </h5>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                              <div>
                                <span className="text-slate-400">Word Count:</span>
                                <span className="text-slate-200 ml-2">{context.document_analysis.word_count || 0}</span>
                              </div>
                              <div>
                                <span className="text-slate-400">Key Topics:</span>
                                <span className="text-slate-200 ml-2">
                                  {context.document_analysis.key_topics?.length || 0}
                                </span>
                              </div>
                              {context.document_analysis.summary && (
                                <div className="md:col-span-2">
                                  <span className="text-slate-400">Summary:</span>
                                  <p className="text-slate-200 mt-1 line-clamp-2">
                                    {context.document_analysis.summary}
                                  </p>
                                </div>
                              )}
                            </div>
                          </div>
                        )}
                        
                        {/* Compliance Scores */}
                        <div className="p-3 bg-slate-700/50 rounded-lg">
                          <h5 className="text-white font-medium text-sm mb-2 flex items-center gap-2">
                            <BarChart3 className="w-4 h-4" />
                            Compliance Scores
                          </h5>
                          <div className="space-y-2">
                            {Object.entries(context.compliance_scores).map(([type, scores]) => {
                              if (!scores || Object.keys(scores).length === 0) return null
                              const avgScore = getComplianceScore(scores)
                              return (
                                <div key={type} className="flex items-center justify-between">
                                  <span className="text-slate-400 text-xs capitalize">
                                    {type.replace('_', ' ')}:
                                  </span>
                                  <div className="flex items-center gap-2">
                                    <Progress 
                                      value={avgScore} 
                                      className="w-16 h-2"
                                    />
                                    <span className={`text-xs font-medium ${getComplianceColor(avgScore)}`}>
                                      {avgScore}%
                                    </span>
                                  </div>
                                </div>
                              )
                            })}
                          </div>
                        </div>
                      </motion.div>
                    )}
                  </div>
                </motion.div>
              )
            })
          )}
        </div>
      )}
    </div>
  )
}
