import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Textarea } from '@/components/ui/textarea'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { 
  Image, 
  Download, 
  RefreshCw, 
  ThumbsUp, 
  ThumbsDown,
  Eye,
  Copy,
  Share2,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Sparkles,
  FileText,
  Target,
  Lightbulb
} from 'lucide-react'

interface AdConcept {
  name: string
  description: string
  visual_style: string
  emotional_trigger: string
  target_audience: string
  inspiration: string
}

interface AdContent {
  headline: string
  subheadline: string
  disclaimer: string
  call_to_action: string
  visual_description: string
  aspect_ratio: string
}

interface GeneratedAd {
  id: string
  concept: AdConcept
  content: AdContent
  image_url?: string
  compliance_score?: number
  compliance_level?: string
  generated_at?: string
}

interface VisualAdGeneratorProps {
  onAdsGenerated?: (ads: GeneratedAd[]) => void
  className?: string
}

export default function VisualAdGenerator({ onAdsGenerated, className }: VisualAdGeneratorProps) {
  const [documentContent, setDocumentContent] = useState('')
  const [optionalText, setOptionalText] = useState('')
  const [targetAudience, setTargetAudience] = useState('beginner_traders')
  const [numAds, setNumAds] = useState(10)
  const [isGenerating, setIsGenerating] = useState(false)
  const [generatedAds, setGeneratedAds] = useState<GeneratedAd[]>([])
  const [selectedAds, setSelectedAds] = useState<Set<string>>(new Set())
  const [selectedHeadlines, setSelectedHeadlines] = useState<Set<string>>(new Set())

  const handleGenerateAds = async () => {
    if (!documentContent.trim()) {
      alert('Please provide document content or campaign description')
      return
    }

    setIsGenerating(true)
    try {
      const response = await fetch('/api/ad-generation/generate-visual-ads', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          campaign_description: documentContent,
          context: {
            optional_text: optionalText,
            target_audience: targetAudience,
            num_ads: numAds
          }
        }),
      })

      const result = await response.json()
      
      if (result.success) {
        setGeneratedAds(result.ads)
        onAdsGenerated?.(result.ads)
      } else {
        throw new Error(result.message || 'Failed to generate ads')
      }
    } catch (error) {
      console.error('Error generating visual ads:', error)
      alert('Failed to generate visual ads. Please try again.')
    } finally {
      setIsGenerating(false)
    }
  }

  const handleRegenerateVariations = async (baseAd: GeneratedAd, variationType: 'headlines' | 'concepts') => {
    try {
      const response = await fetch('/api/ad-generation/regenerate-ad-variations', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          base_ad: baseAd,
          variation_type: variationType
        }),
      })

      const result = await response.json()
      
      if (result.success) {
        setGeneratedAds(prev => [...prev, ...result.variations])
      } else {
        throw new Error(result.message || 'Failed to generate variations')
      }
    } catch (error) {
      console.error('Error generating variations:', error)
      alert('Failed to generate variations. Please try again.')
    }
  }

  const handleSelectAd = (adId: string) => {
    const newSelected = new Set(selectedAds)
    if (newSelected.has(adId)) {
      newSelected.delete(adId)
    } else {
      newSelected.add(adId)
    }
    setSelectedAds(newSelected)
  }

  const handleSelectHeadline = (adId: string) => {
    const newSelected = new Set(selectedHeadlines)
    if (newSelected.has(adId)) {
      newSelected.delete(adId)
    } else {
      newSelected.add(adId)
    }
    setSelectedHeadlines(newSelected)
  }

  const getComplianceBadge = (level?: string, score?: number) => {
    if (!level || !score) return null
    
    const badgeProps = {
      green: { variant: 'default' as const, className: 'bg-green-500 text-white' },
      yellow: { variant: 'secondary' as const, className: 'bg-yellow-500 text-white' },
      red: { variant: 'destructive' as const, className: 'bg-red-500 text-white' },
      blocked: { variant: 'destructive' as const, className: 'bg-red-700 text-white' }
    }

    const props = badgeProps[level as keyof typeof badgeProps] || badgeProps.yellow

    return (
      <Badge {...props}>
        {level.toUpperCase()} ({score}%)
      </Badge>
    )
  }

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Input Section */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <Sparkles className="w-5 h-5" />
            Visual Ad Generator
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="document" className="text-slate-300">Document Content / Campaign Description</Label>
              <Textarea
                id="document"
                placeholder="Paste your document content or describe your campaign..."
                value={documentContent}
                onChange={(e) => setDocumentContent(e.target.value)}
                className="bg-slate-700 border-slate-600 text-white min-h-[120px]"
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="optional" className="text-slate-300">Additional Context (Optional)</Label>
              <Textarea
                id="optional"
                placeholder="Any additional context, requirements, or preferences..."
                value={optionalText}
                onChange={(e) => setOptionalText(e.target.value)}
                className="bg-slate-700 border-slate-600 text-white min-h-[120px]"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="audience" className="text-slate-300">Target Audience</Label>
              <Select value={targetAudience} onValueChange={setTargetAudience}>
                <SelectTrigger className="bg-slate-700 border-slate-600 text-white">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="beginner_traders">Beginner Traders</SelectItem>
                  <SelectItem value="intermediate_traders">Intermediate Traders</SelectItem>
                  <SelectItem value="advanced_traders">Advanced Traders</SelectItem>
                  <SelectItem value="professional_traders">Professional Traders</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="numAds" className="text-slate-300">Number of Ads</Label>
              <Input
                id="numAds"
                type="number"
                min="1"
                max="20"
                value={numAds}
                onChange={(e) => setNumAds(parseInt(e.target.value) || 10)}
                className="bg-slate-700 border-slate-600 text-white"
              />
            </div>

            <div className="flex items-end">
              <Button
                onClick={handleGenerateAds}
                disabled={isGenerating || !documentContent.trim()}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white"
              >
                {isGenerating ? (
                  <>
                    <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 mr-2" />
                    Generate Visual Ads
                  </>
                )}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Generated Ads */}
      {generatedAds.length > 0 && (
        <Card className="bg-slate-800/50 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <Image className="w-5 h-5" />
              Generated Visual Ads ({generatedAds.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {generatedAds.map((ad) => (
                <motion.div
                  key={ad.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3 }}
                  className="relative"
                >
                  <Card className={`bg-slate-700 border-slate-600 overflow-hidden ${
                    selectedAds.has(ad.id) ? 'ring-2 ring-blue-500' : ''
                  }`}>
                    {/* Image */}
                    {ad.image_url ? (
                      <div className="aspect-video bg-slate-600 flex items-center justify-center">
                        <img
                          src={ad.image_url}
                          alt={ad.content.headline}
                          className="w-full h-full object-cover"
                        />
                      </div>
                    ) : (
                      <div className="aspect-video bg-slate-600 flex items-center justify-center">
                        <div className="text-center text-slate-400">
                          <Image className="w-12 h-12 mx-auto mb-2" />
                          <p>Image generating...</p>
                        </div>
                      </div>
                    )}

                    <CardContent className="p-4 space-y-3">
                      {/* Concept Badge */}
                      <Badge variant="outline" className="text-xs">
                        {ad.concept.name}
                      </Badge>

                      {/* Headlines */}
                      <div className="space-y-2">
                        <h3 className="font-semibold text-white text-sm leading-tight">
                          {ad.content.headline}
                        </h3>
                        <p className="text-slate-300 text-xs leading-relaxed">
                          {ad.content.subheadline}
                        </p>
                      </div>

                      {/* CTA */}
                      <div className="flex items-center justify-between">
                        <Badge variant="secondary" className="text-xs">
                          {ad.content.call_to_action}
                        </Badge>
                        {getComplianceBadge(ad.compliance_level, ad.compliance_score)}
                      </div>

                      {/* Actions */}
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleSelectAd(ad.id)}
                          className="flex-1 text-xs"
                        >
                          {selectedAds.has(ad.id) ? (
                            <>
                              <CheckCircle className="w-3 h-3 mr-1" />
                              Selected
                            </>
                          ) : (
                            <>
                              <Target className="w-3 h-3 mr-1" />
                              Select Ad
                            </>
                          )}
                        </Button>
                        
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleSelectHeadline(ad.id)}
                          className="flex-1 text-xs"
                        >
                          {selectedHeadlines.has(ad.id) ? (
                            <>
                              <CheckCircle className="w-3 h-3 mr-1" />
                              Selected
                            </>
                          ) : (
                            <>
                              <Lightbulb className="w-3 h-3 mr-1" />
                              Select Headline
                            </>
                          )}
                        </Button>
                      </div>

                      {/* Regeneration Options */}
                      <div className="flex gap-1">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => handleRegenerateVariations(ad, 'headlines')}
                          className="flex-1 text-xs text-slate-400 hover:text-white"
                        >
                          <RefreshCw className="w-3 h-3 mr-1" />
                          New Headlines
                        </Button>
                        
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => handleRegenerateVariations(ad, 'concepts')}
                          className="flex-1 text-xs text-slate-400 hover:text-white"
                        >
                          <RefreshCw className="w-3 h-3 mr-1" />
                          New Concept
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </div>

            {/* Summary */}
            <div className="mt-6 p-4 bg-slate-700/50 rounded-lg">
              <div className="flex items-center justify-between text-sm">
                <div className="flex gap-4">
                  <span className="text-slate-300">
                    Selected Ads: <span className="text-white font-semibold">{selectedAds.size}</span>
                  </span>
                  <span className="text-slate-300">
                    Selected Headlines: <span className="text-white font-semibold">{selectedHeadlines.size}</span>
                  </span>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" className="text-slate-300 border-slate-600">
                    <Download className="w-3 h-3 mr-1" />
                    Export Selected
                  </Button>
                  <Button size="sm" variant="outline" className="text-slate-300 border-slate-600">
                    <Share2 className="w-3 h-3 mr-1" />
                    Share
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
