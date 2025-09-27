import { createFileRoute } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { useTranslation } from 'react-i18next'
import { useState, useEffect } from 'react'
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
  ComplianceMonitor,
  WhatsappTelegramAdForm,
  WhatsappTelegramAdCard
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
  Shield,
  MessageSquare,
  ArrowRight,
  Zap,
  Target,
  TrendingUp,
  CheckCircle,
  Users,
  Globe
} from 'lucide-react'
import { WhatsAppTelegramAd } from '@/types/types'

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
  emotional_trigger: string
  compliance_score: number
  compliance_level: string
}

interface BigIdea {
  id: string
  title: string
  description: string
  emotional_trigger: string
  compliance_score: number
  compliance_level: string
}

interface ContextMemory {
  id: string
  campaign_description: string
  content: string
  created_at: string
}

function AdGenerator() {
  const { t } = useTranslation()
  const [activeView, setActiveView] = useState<'whatsapp-telegram' | 'compliance' | 'settings'>('whatsapp-telegram')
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
  const [whatsappTelegramAds, setWhatsappTelegramAds] = useState<WhatsAppTelegramAd[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null)
  const [isGeneratingWhatsappTelegram, setIsGeneratingWhatsappTelegram] = useState(false)
  const [isGeneratingEnhanced, setIsGeneratingEnhanced] = useState(false)
  const [isLoadingSession, setIsLoadingSession] = useState(false)

  // Load session on page load (like canvas)
  useEffect(() => {
    const loadSessionFromUrl = async () => {
      const urlParams = new URLSearchParams(window.location.search)
      const sessionId = urlParams.get('session')

      if (sessionId) {
        setIsLoadingSession(true)
        try {
          const response = await fetch(`/api/ad-generation/sessions/${sessionId}`)
          const result = await response.json()

          if (result.success && result.session) {
            const sessionData = result.session.ads_data
            console.log('📊 Session data structure:', sessionData)

            if (sessionData.ads) {
              // Transform the ads data to match frontend expectations
              const transformedAds = sessionData.ads.map((ad: Record<string, any>) => {
                // Log the original ad structure to debug
                console.log('🔍 Original ad data:', {
                  headline: ad.headline,
                  hasDisplayImgUrl: !!ad.display_img_url,
                  hasImageUrl: !!ad.image_url,
                  displayImgUrlType: ad.display_img_url?.startsWith('data:') ? 'base64' : 'url',
                  imageUrlType: ad.image_url?.startsWith('data:') ? 'base64' : 'url',
                  complianceResult: ad.compliance_result,
                  complianceStatus: ad.compliance_result?.status,
                  allKeys: Object.keys(ad)
                })

                return {
                  ...ad,
                  // Ensure image_url is properly set for display
                  image_url: ad.display_img_url || ad.image_url,
                  // Add any missing fields that the frontend expects
                  session_id: sessionId
                }
              })

              console.log('🖼️ Transformed ads with images:', transformedAds.map((ad: Record<string, any>) => ({
                headline: ad.headline,
                hasImage: !!ad.image_url,
                imageType: ad.image_url?.startsWith('data:') ? 'base64' : 'url'
              })))

              setWhatsappTelegramAds(transformedAds)
              setCurrentSessionId(sessionId)
              console.log(`✅ Loaded ad session: ${sessionId} with ${transformedAds.length} ads`)
            }
          }
        } catch (error) {
          console.error('Error loading ad session:', error)
        } finally {
          setIsLoadingSession(false)
        }
      }
    }

    loadSessionFromUrl()
  }, [])

  const handleGenerate = async (type: 'headlines' | 'ads' | 'ideas') => {
    if (!campaignDescription.trim()) return

    setIsGenerating(true)
    try {
      const response = await fetch(`/api/ad-generation/generate-${type}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ campaign_description: campaignDescription }),
      })

      const result = await response.json()

      if (result.success) {
        const content = result.content || []
        setGeneratedContent(prev => ({
          ...prev,
          [type === 'headlines' ? 'headlines' : type === 'ads' ? 'socialAds' : 'bigIdeas']: content
        }))
      }
    } catch (error) {
      console.error(`Error generating ${type}:`, error)
    } finally {
      setIsGenerating(false)
    }
  }

  const handleGenerateEnhancedWhatsappTelegram = async (productName: string, referralUrl: string, enhancedOptions: any) => {
    setIsGeneratingEnhanced(true)
    try {
      const requestData = {
        product_name: productName,
        referral_url: referralUrl,
        num_ads: enhancedOptions.num_ads,
        image_aspect_ratio: enhancedOptions.image_aspect_ratio
      }

      const response = await fetch('/api/ad-generation/generate-ads-enhanced', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData),
      })

      const result = await response.json()

      if (response.ok) {
        // Backend returns array of ads directly, not wrapped in success object
        const ads = Array.isArray(result) ? result : []
        setWhatsappTelegramAds(ads)

        // Save session ID for persistence (like canvas sessions)
        if (ads.length > 0 && ads[0].session_id) {
          const sessionId = ads[0].session_id
          // Update URL to include session ID for persistence
          const currentUrl = new URL(window.location.href)
          currentUrl.searchParams.set('session', sessionId)
          window.history.replaceState({}, '', currentUrl.toString())

          console.log(`✅ Ad session saved: ${sessionId}`)
        }
      } else {
        throw new Error(result.detail || 'Failed to generate enhanced WhatsApp/Telegram ads')
      }
    } catch (error) {
      console.error('Error generating enhanced WhatsApp/Telegram ads:', error)
      alert('Failed to generate enhanced WhatsApp/Telegram ads. Please try again.')
    } finally {
      setIsGeneratingEnhanced(false)
    }
  }

  const handleGenerateWhatsappTelegram = async (productName: string, referralUrl: string) => {
    setIsGeneratingWhatsappTelegram(true)
    try {
      const response = await fetch('/api/ad-generation/generate-whatsapp-telegram', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          product_name: productName,
          referral_url: referralUrl
        }),
      })

      const result = await response.json()

      if (result.success) {
        setWhatsappTelegramAds(result.ads || [])
      }
    } catch (error) {
      console.error('Error generating WhatsApp/Telegram ads:', error)
    } finally {
      setIsGeneratingWhatsappTelegram(false)
    }
  }

  return (
    <div className='min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-50'>
      <TopMenu />

      {/* Hero Section */}
      <section className='relative px-6 py-16 overflow-hidden'>
        {/* Background Elements */}
        <div className='absolute inset-0 bg-gradient-to-br from-blue-50/50 via-white to-purple-50/50' />
        <div className='absolute top-0 right-0 w-96 h-96 bg-gradient-to-br from-blue-400/10 to-purple-400/10 rounded-full blur-3xl' />
        <div className='absolute bottom-0 left-0 w-96 h-96 bg-gradient-to-tr from-green-400/10 to-blue-400/10 rounded-full blur-3xl' />

        <div className='relative max-w-7xl mx-auto'>
          <div className='text-center max-w-4xl mx-auto mb-12'>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
            >
              <div className='inline-flex items-center gap-2 px-4 py-2 bg-green-100/50 rounded-full text-green-700 text-sm font-medium mb-6'>
                <MessageSquare className='w-4 h-4' />
                ChatAds Studio
              </div>

              <h1 className='text-5xl md:text-6xl font-bold mb-6 bg-gradient-to-r from-slate-900 via-blue-900 to-purple-900 bg-clip-text text-transparent leading-tight'>
                Create Conversations That Convert
              </h1>

              <p className='text-xl text-slate-600 mb-8 leading-relaxed max-w-3xl mx-auto'>
                Generate high-converting WhatsApp and Telegram ads that drive engagement with minimal friction.
                Perfect for direct messaging campaigns that feel personal and authentic.
              </p>

              {/* Key Benefits */}
              <div className='flex flex-wrap justify-center gap-6 mb-8'>
                <div className='flex items-center gap-2 text-slate-700'>
                  <Zap className='w-5 h-5 text-blue-600' />
                  <span className='font-medium'>Instant Generation</span>
                </div>
                <div className='flex items-center gap-2 text-slate-700'>
                  <Target className='w-5 h-5 text-green-600' />
                  <span className='font-medium'>High Conversion</span>
                </div>
                <div className='flex items-center gap-2 text-slate-700'>
                  <TrendingUp className='w-5 h-5 text-purple-600' />
                  <span className='font-medium'>Engagement Focused</span>
                </div>
              </div>
            </motion.div>
          </div>

          {/* Stats */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className='grid grid-cols-2 md:grid-cols-4 gap-8 max-w-3xl mx-auto mb-12'
          >
            {[
              { number: '2.5K+', label: 'Ads Created', icon: Target },
              { number: '98%', label: 'Compliance Rate', icon: Shield },
              { number: '4.1x', label: 'Conversion Boost', icon: TrendingUp },
              { number: '25+', label: 'Active Partners', icon: Users }
            ].map((stat, index) => (
              <div key={index} className='text-center'>
                <div className='flex items-center justify-center mb-2'>
                  <stat.icon className='w-5 h-5 text-blue-600 mr-2' />
                  <div className='text-2xl font-bold text-slate-900'>{stat.number}</div>
                </div>
                <div className='text-sm text-slate-600 font-medium'>{stat.label}</div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Main Content */}
      <div className='max-w-7xl mx-auto px-6 pb-20'>
        {isLoadingSession && (
          <div className='text-center py-8'>
            <div className='inline-flex items-center gap-2 text-slate-600'>
              <div className='animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600'></div>
              Loading session...
            </div>
          </div>
        )}

        <Tabs value={activeView} onValueChange={(value) => setActiveView(value as any)} className='w-full'>
          <TabsList className='grid w-full grid-cols-3 mb-8 bg-white/80 backdrop-blur-sm border border-slate-200/50 rounded-xl p-1'>
            <TabsTrigger
              value='whatsapp-telegram'
              className='flex items-center gap-2 text-base font-semibold data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-600 data-[state=active]:to-purple-600 data-[state=active]:text-white rounded-lg'
            >
              <MessageSquare className='w-5 h-5' />
              Ad Studio
            </TabsTrigger>
            <TabsTrigger
              value='compliance'
              className='flex items-center gap-2 text-sm data-[state=active]:bg-slate-100 rounded-lg'
            >
              <Shield className='w-4 h-4' />
              Compliance
            </TabsTrigger>
            <TabsTrigger
              value='settings'
              className='flex items-center gap-2 text-sm data-[state=active]:bg-slate-100 rounded-lg'
            >
              <Settings className='w-4 h-4' />
              Settings
            </TabsTrigger>
          </TabsList>

          {/* Chat Ad Studio Tab */}
          <TabsContent value='whatsapp-telegram' className='mt-0 block' style={{ display: activeView === 'whatsapp-telegram' ? 'block' : 'none' }}>
            <div className='space-y-8'>
              {/* Hero Section for Ad Studio */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6 }}
                className='text-center py-12 bg-gradient-to-br from-blue-50/50 to-purple-50/50 rounded-2xl border border-slate-200/50'
              >
                <div className='max-w-3xl mx-auto px-6'>
                  <div className='w-16 h-16 bg-gradient-to-br from-blue-600 to-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-6'>
                    <MessageSquare className='w-8 h-8 text-white' />
                  </div>
                  <h2 className='text-3xl font-bold text-slate-900 mb-4'>
                    Generate High-Converting Messaging Ads
                  </h2>
                  <p className='text-lg text-slate-600 mb-8'>
                    Create personalized WhatsApp and Telegram campaigns that feel authentic and drive real engagement.
                  </p>
                </div>
              </motion.div>

              {/* Input Form */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.1 }}
                className='bg-white/80 backdrop-blur-sm rounded-2xl p-8 border border-slate-200/50 shadow-lg'
              >
                <WhatsappTelegramAdForm
                  onGenerate={handleGenerateWhatsappTelegram}
                  onGenerateEnhanced={handleGenerateEnhancedWhatsappTelegram}
                  isGenerating={isGeneratingEnhanced || isGeneratingWhatsappTelegram}
                />
              </motion.div>

              {/* Results */}
              {whatsappTelegramAds.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.6, delay: 0.2 }}
                  className='bg-gradient-to-br from-slate-50/50 to-blue-50/30 rounded-2xl p-8 border border-slate-200/50'
                >
                  <div className='text-center mb-8'>
                    <h3 className='text-2xl font-bold text-slate-900 mb-2'>
                      Your Generated Ads
                    </h3>
                    <p className='text-slate-600'>
                      {whatsappTelegramAds.length} high-converting messaging ads ready to deploy
                    </p>
                  </div>

                  <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6'>
                    {whatsappTelegramAds.map((ad, index) => (
                      <motion.div
                        key={index}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.4, delay: index * 0.1 }}
                      >
                        <WhatsappTelegramAdCard ad={ad} index={index} />
                      </motion.div>
                    ))}
                  </div>
                </motion.div>
              )}
            </div>
          </TabsContent>

          {/* Compliance Tab */}
          <TabsContent value='compliance' className='mt-0 block' style={{ display: activeView === 'compliance' ? 'block' : 'none' }}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
              className='bg-white/80 backdrop-blur-sm rounded-2xl p-8 border border-slate-200/50'
            >
              <div className='text-center mb-6'>
                <div className='w-12 h-12 bg-gradient-to-br from-green-500 to-teal-600 rounded-xl flex items-center justify-center mx-auto mb-4'>
                  <Shield className='w-6 h-6 text-white' />
                </div>
                <h3 className='text-xl font-semibold text-slate-900 mb-2'>Compliance Monitoring</h3>
                <p className='text-slate-600'>Ensure your ads meet regulatory requirements and platform policies</p>
              </div>
              <ComplianceMonitor />
            </motion.div>
          </TabsContent>

          {/* Settings Tab */}
          <TabsContent value='settings' className='mt-0 block' style={{ display: activeView === 'settings' ? 'block' : 'none' }}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
              className='bg-white/80 backdrop-blur-sm rounded-2xl p-8 border border-slate-200/50'
            >
              <div className='text-center mb-6'>
                <div className='w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-600 rounded-xl flex items-center justify-center mx-auto mb-4'>
                  <Settings className='w-6 h-6 text-white' />
                </div>
                <h3 className='text-xl font-semibold text-slate-900 mb-2'>Generation Settings</h3>
                <p className='text-slate-600'>Configure AI parameters and output preferences for optimal results</p>
              </div>
              <AdGenerationSettings />
            </motion.div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}

export const Route = createFileRoute('/ad-generator')({
  component: AdGenerator,
})
