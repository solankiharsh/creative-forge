import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Textarea } from '@/components/ui/textarea'
import { 
  RotateCcw, 
  History, 
  Save, 
  Trash2, 
  Edit3,
  CheckCircle,
  AlertCircle,
  Clock
} from 'lucide-react'

interface RegenerationContext {
  id: string
  campaign_description: string
  document_analysis?: any
  previous_generations: {
    headlines?: string[]
    ads?: any[]
    big_ideas?: any[]
  }
  timestamp: string
  notes?: string
}

interface RegenerationInterfaceProps {
  currentContext: RegenerationContext | null
  onRegenerate: (type: 'headlines' | 'ads' | 'ideas', context: RegenerationContext) => void
  onSaveContext: (context: RegenerationContext) => void
  onLoadContext: (contextId: string) => void
  onDeleteContext: (contextId: string) => void
  savedContexts: RegenerationContext[]
  isGenerating: boolean
}

export default function RegenerationInterface({
  currentContext,
  onRegenerate,
  onSaveContext,
  onLoadContext,
  onDeleteContext,
  savedContexts,
  isGenerating
}: RegenerationInterfaceProps) {
  const [showNotes, setShowNotes] = useState(false)
  const [notes, setNotes] = useState(currentContext?.notes || '')

  const handleRegenerate = (type: 'headlines' | 'ads' | 'ideas') => {
    if (currentContext) {
      onRegenerate(type, currentContext)
    }
  }

  const handleSaveContext = () => {
    if (currentContext) {
      const updatedContext = {
        ...currentContext,
        notes: notes
      }
      onSaveContext(updatedContext)
    }
  }

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString()
  }

  const getContextSummary = (context: RegenerationContext) => {
    const hasDocument = context.document_analysis ? 'Yes' : 'No'
    const hasHeadlines = context.previous_generations.headlines?.length || 0
    const hasAds = context.previous_generations.ads?.length || 0
    const hasIdeas = context.previous_generations.big_ideas?.length || 0
    
    return `Document: ${hasDocument} | Headlines: ${hasHeadlines} | Ads: ${hasAds} | Ideas: ${hasIdeas}`
  }

  return (
    <div className="space-y-4">
      {/* Current Context Display */}
      {currentContext && (
        <Card className="bg-slate-800/50 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <History className="w-5 h-5" />
              Current Context
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="text-sm text-slate-300 mb-2 block">Campaign Description</label>
                <div className="p-3 bg-slate-700 rounded-lg text-sm text-slate-200 max-h-24 overflow-y-auto">
                  {currentContext.campaign_description}
                </div>
              </div>
              <div>
                <label className="text-sm text-slate-300 mb-2 block">Context Summary</label>
                <div className="p-3 bg-slate-700 rounded-lg text-sm text-slate-200">
                  {getContextSummary(currentContext)}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <Clock className="w-4 h-4" />
                Last updated: {formatTimestamp(currentContext.timestamp)}
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowNotes(!showNotes)}
                  className="text-slate-300 border-slate-600 hover:bg-slate-700"
                >
                  <Edit3 className="w-4 h-4 mr-1" />
                  {showNotes ? 'Hide' : 'Add'} Notes
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleSaveContext}
                  className="text-slate-300 border-slate-600 hover:bg-slate-700"
                >
                  <Save className="w-4 h-4 mr-1" />
                  Save Context
                </Button>
              </div>
            </div>

            {showNotes && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                className="space-y-2"
              >
                <label className="text-sm text-slate-300">Context Notes</label>
                <Textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Add notes about this context for future reference..."
                  className="bg-slate-700 border-slate-600 text-white placeholder-slate-400"
                  rows={3}
                />
              </motion.div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Regeneration Controls */}
      {currentContext && (
        <Card className="bg-slate-800/50 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <RotateCcw className="w-5 h-5" />
              Regenerate with Context
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <Button
                onClick={() => handleRegenerate('headlines')}
                disabled={isGenerating}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white disabled:opacity-50"
              >
                <RotateCcw className="w-4 h-4 mr-2" />
                Regenerate Headlines
              </Button>
              <Button
                onClick={() => handleRegenerate('ads')}
                disabled={isGenerating || !currentContext.previous_generations.headlines}
                className="w-full bg-green-600 hover:bg-green-700 text-white disabled:opacity-50"
              >
                <RotateCcw className="w-4 h-4 mr-2" />
                Regenerate Social Ads
              </Button>
              <Button
                onClick={() => handleRegenerate('ideas')}
                disabled={isGenerating}
                className="w-full bg-purple-600 hover:bg-purple-700 text-white disabled:opacity-50"
              >
                <RotateCcw className="w-4 h-4 mr-2" />
                Regenerate Big Ideas
              </Button>
            </div>
            <div className="mt-3 p-3 bg-blue-900/20 border border-blue-700/30 rounded-lg">
              <div className="flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-blue-400 mt-0.5 flex-shrink-0" />
                <div className="text-sm text-blue-200">
                  <p className="font-medium mb-1">Context-Aware Regeneration:</p>
                  <p>Regenerated content will use your current context including campaign description, document analysis, and previous generations to create more relevant and consistent content.</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Saved Contexts */}
      {savedContexts.length > 0 && (
        <Card className="bg-slate-800/50 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <History className="w-5 h-5" />
              Saved Contexts ({savedContexts.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {savedContexts.map((context) => (
                <motion.div
                  key={context.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="p-4 bg-slate-700/50 rounded-lg border border-slate-600 hover:border-slate-500 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <h4 className="text-white font-medium text-sm">
                          Context {context.id.slice(-8)}
                        </h4>
                        {context.id === currentContext?.id && (
                          <Badge variant="secondary" className="text-xs">
                            Current
                          </Badge>
                        )}
                      </div>
                      <p className="text-slate-300 text-sm mb-2 line-clamp-2">
                        {context.campaign_description}
                      </p>
                      <div className="flex items-center gap-4 text-xs text-slate-400">
                        <span>{getContextSummary(context)}</span>
                        <span>{formatTimestamp(context.timestamp)}</span>
                      </div>
                      {context.notes && (
                        <div className="mt-2 p-2 bg-slate-600/50 rounded text-xs text-slate-300">
                          <strong>Notes:</strong> {context.notes}
                        </div>
                      )}
                    </div>
                    <div className="flex gap-2 ml-4">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => onLoadContext(context.id)}
                        className="text-slate-300 border-slate-600 hover:bg-slate-700"
                      >
                        Load
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => onDeleteContext(context.id)}
                        className="text-red-300 border-red-600 hover:bg-red-900/20"
                      >
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
