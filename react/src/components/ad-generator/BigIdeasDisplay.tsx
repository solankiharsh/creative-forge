import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Separator } from '@/components/ui/separator'
import { 
  Lightbulb, 
  Copy, 
  ThumbsUp, 
  ThumbsDown, 
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Star,
  Eye,
  Download,
  Palette,
  Target,
  Zap
} from 'lucide-react'

interface BigIdea {
  concept: string
  message: string
  visual_concept: string
}

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface BigIdeasDisplayProps {
  bigIdeas: BigIdea[]
  complianceResults: Record<string, ComplianceResult>
  onRegenerate: () => void
  isGenerating: boolean
}

export default function BigIdeasDisplay({ 
  bigIdeas, 
  complianceResults, 
  onRegenerate, 
  isGenerating 
}: BigIdeasDisplayProps) {
  const [selectedIdeas, setSelectedIdeas] = useState<Set<number>>(new Set())
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)
  const [viewMode, setViewMode] = useState<'cards' | 'inspiration'>('cards')
  const [expandedIdea, setExpandedIdea] = useState<number | null>(null)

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

  const toggleIdeaSelection = (index: number) => {
    const newSelection = new Set(selectedIdeas)
    if (newSelection.has(index)) {
      newSelection.delete(index)
    } else {
      newSelection.add(index)
    }
    setSelectedIdeas(newSelection)
  }

  const getOverallComplianceStats = () => {
    const results = Object.values(complianceResults)
    const total = results.length
    const compliant = results.filter(r => r.is_compliant).length
    const averageScore = results.reduce((sum, r) => sum + r.score, 0) / total || 0
    
    return { total, compliant, averageScore }
  }

  const stats = getOverallComplianceStats()

  const IdeaCard = ({ idea, index }: { idea: BigIdea; index: number }) => {
    const isSelected = selectedIdeas.has(index)
    const isCopied = copiedIndex === index
    const isExpanded = expandedIdea === index
    
    // Get compliance for this idea
    const conceptCompliance = complianceResults[`idea_${index + 1}_concept`]
    const messageCompliance = complianceResults[`idea_${index + 1}_message`]
    const visualCompliance = complianceResults[`idea_${index + 1}_visual`]

    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: index * 0.1 }}
        className={`p-6 rounded-lg border transition-all ${
          isSelected 
            ? 'bg-gradient-to-br from-blue-900/30 to-purple-900/30 border-blue-500' 
            : 'bg-gradient-to-br from-slate-700/30 to-slate-800/30 border-slate-600 hover:border-slate-500'
        }`}
      >
        {/* Header */}
        <div className="flex items-start justify-between mb-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-2">
              <Lightbulb className="w-5 h-5 text-yellow-400" />
              <h3 className="text-white font-bold text-xl leading-tight">
                {idea.concept}
              </h3>
            </div>
            
            {conceptCompliance && (
              <div className="flex items-center gap-2 mb-2">
                <div className={`flex items-center gap-1 ${getComplianceColor(conceptCompliance.level)}`}>
                  {getComplianceIcon(conceptCompliance.level)}
                  <span className="text-sm font-medium">{conceptCompliance.score}%</span>
                </div>
                <Badge variant={getComplianceBadgeVariant(conceptCompliance.level)} className="text-xs">
                  {conceptCompliance.level.toUpperCase()}
                </Badge>
              </div>
            )}
          </div>

          <div className="flex items-center gap-1 ml-4">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => toggleIdeaSelection(index)}
              className={`p-1 ${isSelected ? 'text-blue-400' : 'text-slate-400 hover:text-white'}`}
            >
              <Star className={`w-4 h-4 ${isSelected ? 'fill-current' : ''}`} />
            </Button>
            
            <Button
              variant="ghost"
              size="sm"
              onClick={() => copyToClipboard(idea.concept, index)}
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

        {/* Message */}
        <div className="mb-4">
          <h4 className="text-sm font-medium text-slate-300 mb-2 flex items-center gap-2">
            <Target className="w-4 h-4" />
            Core Message
            {messageCompliance && (
              <Badge variant={getComplianceBadgeVariant(messageCompliance.level)} className="text-xs">
                {messageCompliance.score}%
              </Badge>
            )}
          </h4>
          <p className="text-slate-200 text-base leading-relaxed italic">
            "{idea.message}"
          </p>
        </div>

        <Separator className="bg-slate-600 mb-4" />

        {/* Visual Concept */}
        <div className="mb-4">
          <h4 className="text-sm font-medium text-slate-300 mb-2 flex items-center gap-2">
            <Palette className="w-4 h-4" />
            Visual Concept
            {visualCompliance && (
              <Badge variant={getComplianceBadgeVariant(visualCompliance.level)} className="text-xs">
                {visualCompliance.score}%
              </Badge>
            )}
          </h4>
          <div className="p-3 bg-slate-800/50 rounded-lg border border-slate-600">
            <p className="text-slate-200 text-sm leading-relaxed">{idea.visual_concept}</p>
          </div>
        </div>

        {/* Compliance Details */}
        {(conceptCompliance?.violations.length > 0 || messageCompliance?.violations.length > 0 || 
          visualCompliance?.violations.length > 0) && (
          <div className="mb-4 p-3 bg-red-900/20 border border-red-700/30 rounded text-xs">
            <div className="text-red-300 font-medium mb-1">Compliance Issues:</div>
            <ul className="text-red-200 space-y-1">
              {conceptCompliance?.violations.map((violation, i) => (
                <li key={`concept-${i}`}>• Concept: {violation}</li>
              ))}
              {messageCompliance?.violations.map((violation, i) => (
                <li key={`message-${i}`}>• Message: {violation}</li>
              ))}
              {visualCompliance?.violations.map((violation, i) => (
                <li key={`visual-${i}`}>• Visual: {violation}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Action buttons */}
        <div className="flex items-center gap-2 pt-4 border-t border-slate-600">
          <Button
            variant="ghost"
            size="sm"
            className="text-green-400 hover:text-green-300 hover:bg-green-900/20"
          >
            <ThumbsUp className="w-3 h-3 mr-1" />
            Inspiring
          </Button>
          <Button
            variant="ghost"
            size="sm"
            className="text-red-400 hover:text-red-300 hover:bg-red-900/20"
          >
            <ThumbsDown className="w-3 h-3 mr-1" />
            Weak
          </Button>
          <div className="flex-1" />
          <Button
            variant="ghost"
            size="sm"
            className="text-blue-400 hover:text-blue-300"
          >
            <Zap className="w-3 h-3 mr-1" />
            Develop
          </Button>
        </div>
      </motion.div>
    )
  }

  const InspirationView = () => (
    <div className="space-y-6">
      {bigIdeas.map((idea, index) => (
        <motion.div
          key={index}
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: index * 0.1 }}
          className="relative"
        >
          {/* Inspiration quote style */}
          <div className="relative p-8 bg-gradient-to-r from-blue-900/20 to-purple-900/20 rounded-lg border border-blue-700/30">
            <div className="absolute top-4 left-4 text-6xl text-blue-400/20 font-serif">"</div>
            <div className="relative z-10">
              <h3 className="text-2xl font-bold text-white mb-4 leading-relaxed">
                {idea.concept}
              </h3>
              <p className="text-lg text-slate-300 italic mb-6 leading-relaxed">
                {idea.message}
              </p>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Palette className="w-4 h-4 text-blue-400" />
                  <span className="text-sm text-slate-400">Visual: {idea.visual_concept}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => toggleIdeaSelection(index)}
                    className={`p-1 ${selectedIdeas.has(index) ? 'text-blue-400' : 'text-slate-400 hover:text-white'}`}
                  >
                    <Star className={`w-4 h-4 ${selectedIdeas.has(index) ? 'fill-current' : ''}`} />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => copyToClipboard(idea.concept, index)}
                    className="p-1 text-slate-400 hover:text-white"
                  >
                    {copiedIndex === index ? (
                      <CheckCircle className="w-4 h-4 text-green-500" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  )

  return (
    <Card className="bg-slate-800/50 border-slate-700">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-white flex items-center gap-2">
            <Lightbulb className="w-5 h-5" />
            Big Ideas
            <Badge variant="outline" className="text-xs">
              {bigIdeas.length}
            </Badge>
          </CardTitle>
          
          <div className="flex items-center gap-2">
            <div className="flex items-center border border-slate-600 rounded">
              <Button
                variant={viewMode === 'cards' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('cards')}
                className="text-xs px-2"
              >
                Cards
              </Button>
              <Button
                variant={viewMode === 'inspiration' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('inspiration')}
                className="text-xs px-2"
              >
                Inspiration
              </Button>
            </div>
            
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
            <div className="text-xs text-slate-400">Total Ideas</div>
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
        <ScrollArea className="h-[600px]">
          {viewMode === 'cards' ? (
            <div className="space-y-6">
              {bigIdeas.map((idea, index) => (
                <IdeaCard key={index} idea={idea} index={index} />
              ))}
            </div>
          ) : (
            <InspirationView />
          )}
        </ScrollArea>

        {selectedIdeas.size > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-4 p-3 bg-gradient-to-r from-blue-900/20 to-purple-900/20 border border-blue-700/30 rounded-lg"
          >
            <div className="flex items-center justify-between">
              <span className="text-blue-300 text-sm">
                {selectedIdeas.size} idea{selectedIdeas.size !== 1 ? 's' : ''} selected
              </span>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  className="text-blue-400 border-blue-400 hover:bg-blue-900/30"
                >
                  <Download className="w-3 h-3 mr-1" />
                  Export
                </Button>
                <Button
                  size="sm"
                  className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700"
                >
                  <Zap className="w-3 h-3 mr-1" />
                  Develop Campaign
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </CardContent>
    </Card>
  )
}
