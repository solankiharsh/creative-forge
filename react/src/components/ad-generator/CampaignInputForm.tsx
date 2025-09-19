import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  FileText, 
  Upload, 
  Target, 
  TrendingUp, 
  Share2, 
  Lightbulb,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Info
} from 'lucide-react'

interface CampaignInputFormProps {
  campaignDescription: string
  setCampaignDescription: (value: string) => void
  onGenerate: (type: 'headlines' | 'ads' | 'ideas') => void
  isGenerating: boolean
  generatedContent: {
    headlines?: string[]
    ads?: any[]
    big_ideas?: any[]
  }
}

export default function CampaignInputForm({
  campaignDescription,
  setCampaignDescription,
  onGenerate,
  isGenerating,
  generatedContent
}: CampaignInputFormProps) {
  const [showAdvanced, setShowAdvanced] = useState(false)

  const getGenerationStatus = (type: 'headlines' | 'ads' | 'ideas') => {
    const content = generatedContent[type === 'ads' ? 'ads' : type === 'ideas' ? 'big_ideas' : 'headlines']
    if (content && content.length > 0) {
      return { status: 'completed', count: content.length }
    }
    return { status: 'pending', count: 0 }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-400" />
      case 'generating':
        return <div className="w-4 h-4 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
      case 'error':
        return <XCircle className="w-4 h-4 text-red-400" />
      default:
        return <div className="w-4 h-4 border border-slate-400 rounded-full" />
    }
  }

  const getButtonState = (type: 'headlines' | 'ads' | 'ideas') => {
    const hasDescription = campaignDescription.trim()
    const isDisabled = !hasDescription || isGenerating
    
    if (type === 'ads') {
      const hasHeadlines = generatedContent.headlines && generatedContent.headlines.length > 0
      return {
        disabled: isDisabled || !hasHeadlines,
        tooltip: !hasDescription 
          ? 'Enter a campaign description first'
          : !hasHeadlines 
            ? 'Generate headlines first to create social ads'
            : isGenerating 
              ? 'Please wait...'
              : 'Generate social media ads using your headlines'
      }
    }
    
    return {
      disabled: isDisabled,
      tooltip: !hasDescription 
        ? 'Enter a campaign description first'
        : isGenerating 
          ? 'Please wait...'
          : type === 'headlines' 
            ? 'Generate compelling headlines for your campaign'
            : 'Generate inspirational big ideas for your campaign'
    }
  }

  return (
    <Card className="bg-slate-800/50 border-slate-700">
      <CardHeader>
        <CardTitle className="text-white flex items-center gap-2">
          <Target className="w-5 h-5" />
          Campaign Input
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div>
          <label className="text-sm text-slate-300 mb-2 block">
            Campaign Description
          </label>
          <Textarea
            value={campaignDescription}
            onChange={(e) => setCampaignDescription(e.target.value)}
            placeholder="Describe your trading platform campaign... Include target audience, key features, and campaign goals."
            className="min-h-[120px] bg-slate-700 border-slate-600 text-white placeholder-slate-400"
          />
          <div className="flex justify-between items-center mt-2">
            <span className="text-xs text-slate-400">
              {campaignDescription.length} characters
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="text-slate-400 hover:text-white"
            >
              {showAdvanced ? 'Hide' : 'Show'} Advanced Options
            </Button>
          </div>
          
          {showAdvanced && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="space-y-3 p-3 bg-slate-700/30 rounded-lg border border-slate-600"
            >
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-sm text-slate-300 mb-1 block">Target Audience</label>
                  <select className="w-full p-2 bg-slate-600 border border-slate-500 rounded text-white text-sm">
                    <option>Beginner Traders</option>
                    <option>Experienced Traders</option>
                    <option>Day Traders</option>
                    <option>Long-term Investors</option>
                  </select>
                </div>
                <div>
                  <label className="text-sm text-slate-300 mb-1 block">Campaign Goal</label>
                  <select className="w-full p-2 bg-slate-600 border border-slate-500 rounded text-white text-sm">
                    <option>User Acquisition</option>
                    <option>Education</option>
                    <option>Engagement</option>
                    <option>Conversion</option>
                  </select>
                </div>
              </div>
            </motion.div>
          )}
        </div>

        {/* Generation buttons */}
        <div className="space-y-2">
          <div className="grid grid-cols-1 gap-2">
            {/* Headlines Button */}
            <div className="relative group">
              <Button
                onClick={() => onGenerate('headlines')}
                disabled={getButtonState('headlines').disabled}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white flex items-center justify-between disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <div className="flex items-center gap-2">
                  <TrendingUp className="w-4 h-4" />
                  Generate Headlines
                </div>
                <div className="flex items-center gap-2">
                  {getStatusIcon(getGenerationStatus('headlines').status)}
                  {getGenerationStatus('headlines').count > 0 && (
                    <Badge variant="secondary" className="text-xs">
                      {getGenerationStatus('headlines').count}
                    </Badge>
                  )}
                </div>
              </Button>
              <div className="absolute bottom-full left-0 mb-2 px-3 py-2 bg-slate-800 text-white text-sm rounded-lg shadow-lg opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none z-10 max-w-xs">
                {getButtonState('headlines').tooltip}
              </div>
            </div>
            
            {/* Social Ads Button */}
            <div className="relative group">
              <Button
                onClick={() => onGenerate('ads')}
                disabled={getButtonState('ads').disabled}
                className="w-full bg-green-600 hover:bg-green-700 text-white flex items-center justify-between disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <div className="flex items-center gap-2">
                  <Share2 className="w-4 h-4" />
                  Generate Social Ads
                  {!generatedContent.headlines && (
                    <Info className="w-3 h-3 text-slate-300" />
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {getStatusIcon(getGenerationStatus('ads').status)}
                  {getGenerationStatus('ads').count > 0 && (
                    <Badge variant="secondary" className="text-xs">
                      {getGenerationStatus('ads').count}
                    </Badge>
                  )}
                </div>
              </Button>
              <div className="absolute bottom-full left-0 mb-2 px-3 py-2 bg-slate-800 text-white text-sm rounded-lg shadow-lg opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none z-10 max-w-xs">
                {getButtonState('ads').tooltip}
              </div>
            </div>
            
            {/* Big Ideas Button */}
            <div className="relative group">
              <Button
                onClick={() => onGenerate('ideas')}
                disabled={getButtonState('ideas').disabled}
                className="w-full bg-purple-600 hover:bg-purple-700 text-white flex items-center justify-between disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <div className="flex items-center gap-2">
                  <Lightbulb className="w-4 h-4" />
                  Generate Big Ideas
                </div>
                <div className="flex items-center gap-2">
                  {getStatusIcon(getGenerationStatus('ideas').status)}
                  {getGenerationStatus('ideas').count > 0 && (
                    <Badge variant="secondary" className="text-xs">
                      {getGenerationStatus('ideas').count}
                    </Badge>
                  )}
                </div>
              </Button>
              <div className="absolute bottom-full left-0 mb-2 px-3 py-2 bg-slate-800 text-white text-sm rounded-lg shadow-lg opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none z-10 max-w-xs">
                {getButtonState('ideas').tooltip}
              </div>
            </div>
          </div>
        </div>

        {/* Workflow hint */}
        {!generatedContent.headlines && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="p-3 bg-blue-900/20 border border-blue-700/30 rounded-lg"
          >
            <div className="flex items-start gap-2">
              <Info className="w-4 h-4 text-blue-400 mt-0.5 flex-shrink-0" />
              <div className="text-sm text-blue-200">
                <p className="font-medium mb-1">Workflow Tip:</p>
                <p>Start by generating headlines, then use them to create social ads. Big ideas can be generated independently.</p>
              </div>
            </div>
          </motion.div>
        )}

        {/* Pro Tips */}
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-slate-300">
            <Lightbulb className="w-4 h-4" />
            <span className="text-sm font-medium">Pro Tips</span>
          </div>
          <ul className="text-xs text-slate-400 space-y-1 ml-6">
            <li>• Include your target audience and their experience level</li>
            <li>• Mention specific features or benefits of your platform</li>
            <li>• Focus on education and responsible trading</li>
            <li>• Avoid promises of guaranteed profits or quick wins</li>
          </ul>
        </div>
      </CardContent>
    </Card>
  )
}
