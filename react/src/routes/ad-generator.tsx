import { createFileRoute } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { useTranslation } from 'react-i18next'
import { useState } from 'react'
import TopMenu from '@/components/TopMenu'
import { 
  CampaignInputForm,
  DocumentUpload,
  HeadlineDisplay,
  SocialAdDisplay,
  BigIdeasDisplay,
  RegenerationInterface,
  ContextMemoryDisplay,
  MemoryManagementControls,
  ABTestingInterface,
  AdGenerationSettings,
  VisualAdGenerator,
  ComplianceMonitor
} from '@/components/ad-generator'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  Sparkles, 
  FileText, 
  Brain, 
  Database, 
  TestTube, 
  Settings,
  Image,
  Shield
} from 'lucide-react'

// Types
interface Headline {
  id: string
  text: string
  emotional_trigger: string
  compliance_score: number
  compliance_level: string
}

interface SocialAd {
  id: string
  headline: string
  copy: string
  cta: string
  visual_description: string
  compliance_score: number
  compliance_level: string
}

interface BigIdea {
  id: string
  concept: string
  message: string
  visual_concept: string
  emotional_impact: string
  compliance_score: number
  compliance_level: string
}

interface ContextMemory {
  id: string
  name: string
  description: string
  content: string
  created_at: string
}

function AdGenerator() {
  const { t } = useTranslation()
  const [activeView, setActiveView] = useState<'generate' | 'context' | 'memory' | 'testing' | 'settings' | 'visual' | 'compliance'>('generate')
  const [campaignDescription, setCampaignDescription] = useState('')
  const [isGenerating, setIsGenerating] = useState(false)
  const [generatedContent, setGeneratedContent] = useState<{
    headlines: Headline[]
    socialAds: SocialAd[]
    bigIdeas: BigIdea[]
  }>({
    headlines: [],
    socialAds: [],
    bigIdeas: []
  })
  const [savedContexts, setSavedContexts] = useState<ContextMemory[]>([])

  const handleGenerate = async (type: 'headlines' | 'ads' | 'ideas') => {
    if (!campaignDescription.trim()) {
      alert('Please enter a campaign description')
      return
    }

    setIsGenerating(true)
    try {
      const response = await fetch('/api/ad-generation/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          campaign_description: campaignDescription,
          content_type: type
        }),
      })

      const result = await response.json()
      
      if (result.success) {
        if (type === 'headlines') {
          setGeneratedContent(prev => ({
            ...prev,
            headlines: result.generated_content.map((item: any, index: number) => ({
              id: `headline-${index}`,
              text: item,
              emotional_trigger: 'Motivation',
              compliance_score: 85,
              compliance_level: 'green'
            }))
          }))
        } else if (type === 'ads') {
          setGeneratedContent(prev => ({
            ...prev,
            socialAds: result.generated_content.map((item: any, index: number) => ({
              id: `ad-${index}`,
              headline: item.headline || 'Learn Professional Trading',
              copy: item.description || item.copy || 'Master the markets with expert guidance',
              cta: item.cta || 'Get Started',
              visual_description: item.visual_description || 'Professional trading education visual',
              compliance_score: item.compliance_score || 85,
              compliance_level: item.compliance_level || 'green'
            }))
          }))
        } else if (type === 'ideas') {
          setGeneratedContent(prev => ({
            ...prev,
            bigIdeas: result.generated_content.map((item: any, index: number) => ({
              id: `idea-${index}`,
              concept: item.concept || 'Professional Trading',
              message: item.message || item.description || 'Transform your trading skills',
              visual_concept: item.visual_concept || item.visual_description || 'Modern, professional trading interface',
              emotional_impact: item.emotional_impact || 'Empowerment',
              compliance_score: item.compliance_score || 85,
              compliance_level: item.compliance_level || 'green'
            }))
          }))
        }
      } else {
        throw new Error(result.message || 'Failed to generate content')
      }
    } catch (error) {
      console.error('Error generating content:', error)
      alert('Failed to generate content. Please try again.')
    } finally {
      setIsGenerating(false)
    }
  }

  const handleRegenerate = async (type: 'headlines' | 'ads' | 'ideas') => {
    await handleGenerate(type)
  }

  return (
    <div className="min-h-screen bg-slate-900">
      <TopMenu />
      
      <div className="container mx-auto px-4 py-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="space-y-6"
        >
          {/* Header */}
          <div className="text-center space-y-4">
            <h1 className="text-4xl font-bold text-white">
              Trading Platform Ad Generator
            </h1>
            <p className="text-slate-300 text-lg max-w-2xl mx-auto">
              Generate compelling headlines, social ads, and big ideas for your trading platform campaigns
            </p>
          </div>

          {/* Main Content */}
          <Tabs value={activeView} onValueChange={(value) => setActiveView(value as any)} className="w-full">
            <TabsList className="grid w-full grid-cols-7 bg-slate-800 border-slate-700">
              <TabsTrigger value="generate" className="flex items-center gap-2">
                <Sparkles className="w-4 h-4" />
                Generate
              </TabsTrigger>
              <TabsTrigger value="visual" className="flex items-center gap-2">
                <Image className="w-4 h-4" />
                Visual Ads
              </TabsTrigger>
              <TabsTrigger value="context" className="flex items-center gap-2">
                <Brain className="w-4 h-4" />
                Context
              </TabsTrigger>
              <TabsTrigger value="memory" className="flex items-center gap-2">
                <Database className="w-4 h-4" />
                Memory
              </TabsTrigger>
              <TabsTrigger value="testing" className="flex items-center gap-2">
                <TestTube className="w-4 h-4" />
                A/B Testing
              </TabsTrigger>
              <TabsTrigger value="compliance" className="flex items-center gap-2">
                <Shield className="w-4 h-4" />
                Compliance
              </TabsTrigger>
              <TabsTrigger value="settings" className="flex items-center gap-2">
                <Settings className="w-4 h-4" />
                Settings
              </TabsTrigger>
            </TabsList>

            {/* Generate Tab */}
            <TabsContent value="generate" className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Input Section */}
                <div className="space-y-6">
                  <CampaignInputForm
                    campaignDescription={campaignDescription}
                    setCampaignDescription={setCampaignDescription}
                    onGenerate={handleGenerate}
                    isGenerating={isGenerating}
                    generatedContent={{
                      headlines: generatedContent.headlines.map(h => h.text),
                      ads: generatedContent.socialAds,
                      big_ideas: generatedContent.bigIdeas
                    }}
                  />
                  
                  <DocumentUpload
                    onDocumentAnalyzed={(analysis) => console.log("Document analyzed:", analysis)}
                  />
                </div>

                {/* Results Section */}
                <div className="space-y-6">
                  {generatedContent.headlines.length > 0 && (
                    <HeadlineDisplay
                      headlines={generatedContent.headlines.map((h: any) => h.text || h)}
                      complianceResults={generatedContent.headlines.reduce((acc: any, headline: any, index: number) => {
                        acc[`headline_${index + 1}`] = {
                          score: headline.compliance_score || 85,
                          is_compliant: (headline.compliance_score || 85) >= 70,
                          level: headline.compliance_level || 'green'
                        }
                        return acc
                      }, {})}
                      onRegenerate={() => handleRegenerate('headlines')}
                      isGenerating={isGenerating}
                    />
                  )}

                  {generatedContent.socialAds.length > 0 && (
                    <SocialAdDisplay
                      ads={generatedContent.socialAds}
                      complianceResults={generatedContent.socialAds.reduce((acc: any, ad: any, index: number) => {
                        acc[`ad_${index + 1}`] = {
                          score: ad.compliance_score || 85,
                          is_compliant: (ad.compliance_score || 85) >= 70,
                          level: ad.compliance_level || 'green'
                        }
                        return acc
                      }, {})}
                      onRegenerate={() => handleRegenerate('ads')}
                      isGenerating={isGenerating}
                    />
                  )}

                  {generatedContent.bigIdeas.length > 0 && (
                    <BigIdeasDisplay
                      bigIdeas={generatedContent.bigIdeas}
                      complianceResults={generatedContent.bigIdeas.reduce((acc: any, idea: any, index: number) => {
                        acc[`idea_${index + 1}`] = {
                          score: idea.compliance_score || 85,
                          is_compliant: (idea.compliance_score || 85) >= 70,
                          level: idea.compliance_level || 'green'
                        }
                        return acc
                      }, {})}
                      onRegenerate={() => handleRegenerate('ideas')}
                      isGenerating={isGenerating}
                    />
                  )}
                </div>
              </div>
            </TabsContent>

            {/* Visual Ads Tab */}
            <TabsContent value="visual" className="space-y-6">
              <VisualAdGenerator
                onAdsGenerated={(ads) => console.log("Visual ads generated:", ads)}
              />
            </TabsContent>

            {/* Context Tab */}
            <TabsContent value="context" className="space-y-6">
              <RegenerationInterface
                currentContext={null}
                onRegenerate={handleRegenerate}
                onSaveContext={(context) => console.log("Save context:", context)}
                onLoadContext={(id) => console.log("Load context:", id)}
                onDeleteContext={(id) => console.log("Delete context:", id)}
                savedContexts={[]}
                isGenerating={isGenerating}
              />
            </TabsContent>

            {/* Memory Tab */}
            <TabsContent value="memory" className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <ContextMemoryDisplay
                  contextMemory={[]}
                  onSelectContext={(id) => console.log("Select context:", id)}
                  onDeleteContext={(id) => console.log("Delete context:", id)}
                />
                
                <MemoryManagementControls
                  contextMemory={[]}
                  onDeleteContext={(id) => console.log("Delete context:", id)}
                  onDeleteAllContexts={() => setSavedContexts([])}
                  onUpdateContext={(id, updates) => console.log("Update context:", id, updates)}
                  onExportContexts={() => console.log("Export contexts")}
                  onImportContexts={(file) => { /* Handle file import */ }}
                  onSearchContexts={() => {}}
                  onSortContexts={() => {}}
                  onFilterContexts={() => {}}
                />
              </div>
            </TabsContent>

            {/* A/B Testing Tab */}
            <TabsContent value="testing" className="space-y-6">
              <ABTestingInterface
                abTests={[]}
                onStartTest={(test) => console.log("Start test:", test)}
                onEndTest={(testId) => console.log("End test:", testId)}
                onDeleteTest={(testId) => console.log("Delete test:", testId)}
                onViewResults={(testId) => console.log("View results:", testId)}
                onCreateTest={(test) => console.log("Create test:", test)}
                onPauseTest={(testId) => console.log("Pause test:", testId)}
              />
            </TabsContent>

            {/* Compliance Tab */}
            <TabsContent value="compliance" className="space-y-6">
              <ComplianceMonitor />
            </TabsContent>

            {/* Settings Tab */}
            <TabsContent value="settings" className="space-y-6">
              <AdGenerationSettings />
            </TabsContent>
          </Tabs>
        </motion.div>
      </div>
    </div>
  )
}

export const Route = createFileRoute('/ad-generator')({
  component: AdGenerator,
})
