import React, { useState } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Textarea } from '@/components/ui/textarea'
import { 
  Lightbulb, 
  CheckCircle, 
  ArrowRight, 
  Copy, 
  RefreshCw,
  Target,
  Shield,
  TrendingUp,
  BookOpen,
  Zap
} from 'lucide-react'

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface ComplianceSuggestionsPanelProps {
  complianceResults: Record<string, ComplianceResult>
  onApplySuggestion?: (suggestion: string, targetKey: string) => void
  onRegenerateWithSuggestions?: (suggestions: string[]) => void
  className?: string
}

interface Suggestion {
  id: string
  text: string
  category: 'compliance' | 'improvement' | 'optimization'
  priority: 'high' | 'medium' | 'low'
  targetKey?: string
  applied?: boolean
}

export default function ComplianceSuggestionsPanel({
  complianceResults,
  onApplySuggestion,
  onRegenerateWithSuggestions,
  className = ''
}: ComplianceSuggestionsPanelProps) {
  const [appliedSuggestions, setAppliedSuggestions] = useState<Set<string>>(new Set())
  const [selectedSuggestions, setSelectedSuggestions] = useState<Set<string>>(new Set())
  const [customSuggestion, setCustomSuggestion] = useState('')

  const generateSuggestions = (): Suggestion[] => {
    const suggestions: Suggestion[] = []
    
    // Extract suggestions from compliance results
    Object.entries(complianceResults).forEach(([key, result]) => {
      result.suggestions.forEach((suggestion, index) => {
        suggestions.push({
          id: `${key}-${index}`,
          text: suggestion,
          category: 'compliance',
          priority: result.level === 'red' || result.level === 'blocked' ? 'high' : 'medium',
          targetKey: key
        })
      })
    })

    // Add general improvement suggestions
    const generalSuggestions: Suggestion[] = [
      {
        id: 'general-1',
        text: 'Focus on educational content and skill development rather than quick profits',
        category: 'improvement',
        priority: 'high'
      },
      {
        id: 'general-2',
        text: 'Include risk disclaimers and responsible trading messaging',
        category: 'compliance',
        priority: 'high'
      },
      {
        id: 'general-3',
        text: 'Use emotional triggers that emphasize learning and growth',
        category: 'optimization',
        priority: 'medium'
      },
      {
        id: 'general-4',
        text: 'Highlight platform features that support responsible trading',
        category: 'improvement',
        priority: 'medium'
      },
      {
        id: 'general-5',
        text: 'Create content that builds trust through transparency',
        category: 'optimization',
        priority: 'low'
      }
    ]

    return [...suggestions, ...generalSuggestions]
  }

  const getCategoryIcon = (category: string) => {
    switch (category) {
      case 'compliance':
        return Shield
      case 'improvement':
        return TrendingUp
      case 'optimization':
        return Zap
      default:
        return Lightbulb
    }
  }

  const getCategoryColor = (category: string) => {
    switch (category) {
      case 'compliance':
        return 'text-red-400 bg-red-900/20 border-red-700/30'
      case 'improvement':
        return 'text-blue-400 bg-blue-900/20 border-blue-700/30'
      case 'optimization':
        return 'text-purple-400 bg-purple-900/20 border-purple-700/30'
      default:
        return 'text-yellow-400 bg-yellow-900/20 border-yellow-700/30'
    }
  }

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high':
        return 'bg-red-600'
      case 'medium':
        return 'bg-yellow-600'
      case 'low':
        return 'bg-green-600'
      default:
        return 'bg-gray-600'
    }
  }

  const applySuggestion = (suggestion: Suggestion) => {
    setAppliedSuggestions(prev => new Set([...prev, suggestion.id]))
    if (onApplySuggestion && suggestion.targetKey) {
      onApplySuggestion(suggestion.text, suggestion.targetKey)
    }
  }

  const toggleSuggestionSelection = (suggestionId: string) => {
    const newSelection = new Set(selectedSuggestions)
    if (newSelection.has(suggestionId)) {
      newSelection.delete(suggestionId)
    } else {
      newSelection.add(suggestionId)
    }
    setSelectedSuggestions(newSelection)
  }

  const regenerateWithSelectedSuggestions = () => {
    const selectedSuggestionTexts = suggestions
      .filter(s => selectedSuggestions.has(s.id))
      .map(s => s.text)
    
    if (onRegenerateWithSuggestions) {
      onRegenerateWithSuggestions(selectedSuggestionTexts)
    }
  }

  const suggestions = generateSuggestions()
  const appliedCount = appliedSuggestions.size
  const selectedCount = selectedSuggestions.size

  return (
    <Card className={`bg-slate-800/50 border-slate-700 ${className}`}>
      <CardHeader>
        <CardTitle className="text-white flex items-center gap-2">
          <Lightbulb className="w-5 h-5 text-yellow-500" />
          Compliance Suggestions
          <Badge variant="outline" className="ml-2">
            {suggestions.length} suggestions
          </Badge>
        </CardTitle>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Action Bar */}
        <div className="flex items-center justify-between p-3 bg-slate-700/30 rounded-lg border border-slate-600">
          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-300">
              {appliedCount} applied, {selectedCount} selected
            </span>
            {selectedCount > 0 && (
              <Button
                size="sm"
                onClick={regenerateWithSelectedSuggestions}
                className="bg-blue-600 hover:bg-blue-700"
              >
                <RefreshCw className="w-3 h-3 mr-1" />
                Regenerate with Selected
              </Button>
            )}
          </div>
          <Button
            size="sm"
            variant="outline"
            className="text-slate-300 border-slate-600 hover:bg-slate-700"
          >
            <BookOpen className="w-3 h-3 mr-1" />
            View Guidelines
          </Button>
        </div>

        {/* Custom Suggestion Input */}
        <div className="space-y-2">
          <label className="text-sm font-medium text-slate-300">Add Custom Suggestion</label>
          <div className="flex gap-2">
            <Textarea
              placeholder="Enter your own compliance suggestion..."
              value={customSuggestion}
              onChange={(e) => setCustomSuggestion(e.target.value)}
              className="flex-1 bg-slate-700/50 border-slate-600 text-white placeholder-slate-400"
              rows={2}
            />
            <Button
              size="sm"
              disabled={!customSuggestion.trim()}
              className="bg-green-600 hover:bg-green-700"
            >
              Add
            </Button>
          </div>
        </div>

        {/* Suggestions List */}
        <div className="space-y-3 max-h-96 overflow-y-auto">
          {suggestions.map((suggestion) => {
            const isApplied = appliedSuggestions.has(suggestion.id)
            const isSelected = selectedSuggestions.has(suggestion.id)
            const categoryConfig = getCategoryColor(suggestion.category)
            const CategoryIcon = getCategoryIcon(suggestion.category)
            
            return (
              <motion.div
                key={suggestion.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`p-3 rounded-lg border transition-all ${
                  isSelected 
                    ? 'bg-blue-900/30 border-blue-500' 
                    : 'bg-slate-700/30 border-slate-600'
                } ${isApplied ? 'opacity-60' : ''}`}
              >
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <div className={`p-1 rounded ${categoryConfig}`}>
                      <CategoryIcon className="w-3 h-3" />
                    </div>
                    <Badge 
                      className={`text-xs ${getPriorityColor(suggestion.priority)} text-white`}
                    >
                      {suggestion.priority}
                    </Badge>
                    {suggestion.targetKey && (
                      <Badge variant="outline" className="text-xs">
                        {suggestion.targetKey.replace(/_/g, ' ')}
                      </Badge>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => toggleSuggestionSelection(suggestion.id)}
                      className={`p-1 ${isSelected ? 'text-blue-400' : 'text-slate-400 hover:text-white'}`}
                    >
                      <Target className={`w-3 h-3 ${isSelected ? 'fill-current' : ''}`} />
                    </Button>
                    
                    {!isApplied && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => applySuggestion(suggestion)}
                        className="p-1 text-green-400 hover:text-green-300"
                      >
                        <CheckCircle className="w-3 h-3" />
                      </Button>
                    )}
                    
                    {isApplied && (
                      <div className="flex items-center gap-1 text-green-400">
                        <CheckCircle className="w-3 h-3" />
                        <span className="text-xs">Applied</span>
                      </div>
                    )}
                  </div>
                </div>
                
                <p className="text-slate-200 text-sm leading-relaxed">
                  {suggestion.text}
                </p>
                
                {suggestion.targetKey && (
                  <div className="mt-2 pt-2 border-t border-slate-600">
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-slate-400">Target:</span>
                      <Badge variant="outline" className="text-xs">
                        {suggestion.targetKey.replace(/_/g, ' ')}
                      </Badge>
                    </div>
                  </div>
                )}
              </motion.div>
            )
          })}
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-2 gap-2 pt-4 border-t border-slate-600">
          <Button
            variant="outline"
            size="sm"
            className="text-slate-300 border-slate-600 hover:bg-slate-700"
          >
            <Copy className="w-3 h-3 mr-1" />
            Copy All Suggestions
          </Button>
          <Button
            size="sm"
            className="bg-purple-600 hover:bg-purple-700"
          >
            <ArrowRight className="w-3 h-3 mr-1" />
            Apply All High Priority
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
