import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Separator } from '@/components/ui/separator'
import { 
  Share2, 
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
  ExternalLink
} from 'lucide-react'

interface SocialAd {
  headline: string
  copy: string
  visual_description: string
  cta: string
}

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface SocialAdDisplayProps {
  ads: SocialAd[]
  complianceResults: Record<string, ComplianceResult>
  onRegenerate: () => void
  isGenerating: boolean
}

export default function SocialAdDisplay({ 
  ads, 
  complianceResults, 
  onRegenerate, 
  isGenerating 
}: SocialAdDisplayProps) {
  const [selectedAds, setSelectedAds] = useState<Set<number>>(new Set())
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')
  const [expandedAd, setExpandedAd] = useState<number | null>(null)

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

  const toggleAdSelection = (index: number) => {
    const newSelection = new Set(selectedAds)
    if (newSelection.has(index)) {
      newSelection.delete(index)
    } else {
      newSelection.add(index)
    }
    setSelectedAds(newSelection)
  }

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

  const AdCard = ({ ad, index }: { ad: SocialAd; index: number }) => {
    const isSelected = selectedAds.has(index)
    const isCopied = copiedIndex === index
    const isExpanded = expandedAd === index
    
    // Get compliance for this ad
    const headlineCompliance = complianceResults?.[`ad_${index + 1}_headline`]
    const copyCompliance = complianceResults?.[`ad_${index + 1}_copy`]
    const visualCompliance = complianceResults?.[`ad_${index + 1}_visual`]
    const ctaCompliance = complianceResults?.[`ad_${index + 1}_cta`]

    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: index * 0.05 }}
        className={`p-4 rounded-lg border transition-all ${
          isSelected 
            ? 'bg-blue-900/30 border-blue-500' 
            : 'bg-slate-700/30 border-slate-600 hover:border-slate-500'
        }`}
      >
        {/* Header */}
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1">
            <h3 className="text-white font-medium text-lg leading-tight mb-2">
              {ad.headline}
            </h3>
            
            {headlineCompliance && (
              <div className="flex items-center gap-2 mb-2">
                <div className={`flex items-center gap-1 ${getComplianceColor(headlineCompliance.level)}`}>
                  {getComplianceIcon(headlineCompliance.level)}
                  <span className="text-sm font-medium">{headlineCompliance.score}%</span>
                </div>
                <Badge variant={getComplianceBadgeVariant(headlineCompliance.level)} className="text-xs">
                  {headlineCompliance.level.toUpperCase()}
                </Badge>
              </div>
            )}
          </div>

          <div className="flex items-center gap-1 ml-4">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => toggleAdSelection(index)}
              className={`p-1 ${isSelected ? 'text-blue-400' : 'text-slate-400 hover:text-white'}`}
            >
              <Star className={`w-4 h-4 ${isSelected ? 'fill-current' : ''}`} />
            </Button>
            
            <Button
              variant="ghost"
              size="sm"
              onClick={() => copyToClipboard(ad.headline, index)}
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

        {/* Ad Content */}
        <div className="space-y-3">
          {/* Copy */}
          <div>
            <h4 className="text-sm font-medium text-slate-300 mb-1 flex items-center gap-2">
              Copy
              {copyCompliance && (
                <Badge variant={getComplianceBadgeVariant(copyCompliance.level)} className="text-xs">
                  {copyCompliance.score}%
                </Badge>
              )}
            </h4>
            <p className="text-slate-200 text-sm leading-relaxed">{ad.copy}</p>
          </div>

          <Separator className="bg-slate-600" />

          {/* Visual Description */}
          <div>
            <h4 className="text-sm font-medium text-slate-300 mb-1 flex items-center gap-2">
              Visual Description
              {visualCompliance && (
                <Badge variant={getComplianceBadgeVariant(visualCompliance.level)} className="text-xs">
                  {visualCompliance.score}%
                </Badge>
              )}
            </h4>
            <p className="text-slate-200 text-sm leading-relaxed">{ad.visual_description}</p>
          </div>

          <Separator className="bg-slate-600" />

          {/* CTA */}
          <div>
            <h4 className="text-sm font-medium text-slate-300 mb-1 flex items-center gap-2">
              Call to Action
              {ctaCompliance && (
                <Badge variant={getComplianceBadgeVariant(ctaCompliance.level)} className="text-xs">
                  {ctaCompliance.score}%
                </Badge>
              )}
            </h4>
            <Badge variant="outline" className="text-blue-400 border-blue-400 text-sm px-3 py-1">
              {ad.cta}
            </Badge>
          </div>
        </div>

        {/* Compliance Details */}
        {((headlineCompliance?.violations || []).length > 0 || (copyCompliance?.violations || []).length > 0 || 
          (visualCompliance?.violations || []).length > 0 || (ctaCompliance?.violations || []).length > 0) && (
          <div className="mt-3 p-2 bg-red-900/20 border border-red-700/30 rounded text-xs">
            <div className="text-red-300 font-medium mb-1">Compliance Issues:</div>
            <ul className="text-red-200 space-y-1">
              {(headlineCompliance?.violations || []).map((violation, i) => (
                <li key={`headline-${i}`}>• Headline: {violation}</li>
              ))}
              {(copyCompliance?.violations || []).map((violation, i) => (
                <li key={`copy-${i}`}>• Copy: {violation}</li>
              ))}
              {(visualCompliance?.violations || []).map((violation, i) => (
                <li key={`visual-${i}`}>• Visual: {violation}</li>
              ))}
              {(ctaCompliance?.violations || []).map((violation, i) => (
                <li key={`cta-${i}`}>• CTA: {violation}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Action buttons */}
        <div className="flex items-center gap-2 mt-4 pt-3 border-t border-slate-600">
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
          <Button
            variant="ghost"
            size="sm"
            className="text-blue-400 hover:text-blue-300"
          >
            <ExternalLink className="w-3 h-3 mr-1" />
            Preview
          </Button>
        </div>
      </motion.div>
    )
  }

  return (
    <Card className="bg-slate-800/50 border-slate-700">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-white flex items-center gap-2">
            <Share2 className="w-5 h-5" />
            Social Media Ads
            <Badge variant="outline" className="text-xs">
              {(ads || []).length}
            </Badge>
          </CardTitle>
          
          <div className="flex items-center gap-2">
            <div className="flex items-center border border-slate-600 rounded">
              <Button
                variant={viewMode === 'grid' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('grid')}
                className="text-xs px-2"
              >
                Grid
              </Button>
              <Button
                variant={viewMode === 'list' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('list')}
                className="text-xs px-2"
              >
                List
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
            <div className="text-xs text-slate-400">Total Ads</div>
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
          <div className={`space-y-4 ${viewMode === 'grid' ? 'grid grid-cols-1 lg:grid-cols-2 gap-4' : ''}`}>
            {(ads || []).map((ad, index) => (
              <AdCard key={index} ad={ad} index={index} />
            ))}
          </div>
        </ScrollArea>

        {selectedAds.size > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-4 p-3 bg-blue-900/20 border border-blue-700/30 rounded-lg"
          >
            <div className="flex items-center justify-between">
              <span className="text-blue-300 text-sm">
                {selectedAds.size} ad{selectedAds.size !== 1 ? 's' : ''} selected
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
                  className="bg-blue-600 hover:bg-blue-700"
                >
                  <Eye className="w-3 h-3 mr-1" />
                  Preview Campaign
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </CardContent>
    </Card>
  )
}
