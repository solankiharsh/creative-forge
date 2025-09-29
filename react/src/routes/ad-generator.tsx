import { createFileRoute } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { useTranslation } from 'react-i18next'
import { useState, useEffect } from 'react'
import TopMenu from '@/components/TopMenu'
import {
  WhatsappTelegramAdForm,
  WhatsappTelegramAdCard
} from '@/components/ad-generator'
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

  // Navigation state for different views
  const [currentView, setCurrentView] = useState<'form' | 'loading' | 'results'>('form')

  // Simplified state - only keep what we need
  const [whatsappTelegramAds, setWhatsappTelegramAds] = useState<WhatsAppTelegramAd[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null)
  const [isGeneratingEnhanced, setIsGeneratingEnhanced] = useState(false)
  const [isLoadingSession, setIsLoadingSession] = useState(false)
  const [generationProgress, setGenerationProgress] = useState<string>('Initializing...')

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
              setCurrentView('results') // Show results if we loaded ads from session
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

  const handleGenerateEnhancedWhatsappTelegram = async (productName: string, referralUrl: string, enhancedOptions: any) => {
    setIsGeneratingEnhanced(true)
    setCurrentView('loading') // Navigate to loading page
    setGenerationProgress('Preparing your ad generation...')

    try {
      const requestData = {
        product_name: productName,
        referral_url: referralUrl,
        num_ads: enhancedOptions.num_ads,
        image_aspect_ratio: enhancedOptions.image_aspect_ratio
      }

      setGenerationProgress('Generating your ads...')

      const response = await fetch('/api/ad-generation/generate-ads-enhanced', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData),
      })

      setGenerationProgress('Processing results...')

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

        // Navigate to results view
        setCurrentView('results')
      } else {
        throw new Error(result.detail || 'Failed to generate enhanced WhatsApp/Telegram ads')
      }
    } catch (error) {
      console.error('Error generating enhanced WhatsApp/Telegram ads:', error)
      alert('Failed to generate enhanced WhatsApp/Telegram ads. Please try again.')
      setCurrentView('form') // Go back to form on error
    } finally {
      setIsGeneratingEnhanced(false)
    }
  }

  const renderFormView = () => (
    <div className='max-w-2xl mx-auto px-6 py-8'>
      <div className='text-center mb-8'>
        <h1 className='text-3xl font-bold text-slate-900 mb-2'>
          WhatsApp & Telegram Ad Generator
        </h1>
        <p className='text-slate-600'>
          Create high-converting messaging ads in seconds
        </p>
      </div>
      <WhatsappTelegramAdForm
        onGenerateEnhanced={handleGenerateEnhancedWhatsappTelegram}
        isGenerating={isGeneratingEnhanced}
      />
    </div>
  )

  const renderLoadingView = () => (
    <div className='max-w-2xl mx-auto px-6 py-8'>
      <div className='text-center'>
        <div className='mb-8'>
          <div className='w-16 h-16 mx-auto mb-4'>
            <motion.div
              className='w-full h-full border-4 border-blue-200 border-t-blue-600 rounded-full'
              animate={{ rotate: 360 }}
              transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
            />
          </div>
          <h2 className='text-2xl font-bold text-slate-900 mb-2'>
            Generating Your Ads
          </h2>
          <p className='text-slate-600 mb-4'>
            Our AI is crafting your high-converting messaging ads...
          </p>
          <div className='bg-white rounded-lg p-4 border border-slate-200'>
            <p className='text-sm text-slate-700'>{generationProgress}</p>
          </div>
        </div>
        <div className='space-y-2 text-sm text-slate-500'>
          <p>🧠 Analyzing your product category</p>
          <p>📝 Writing compelling copy</p>
          <p>🎨 Generating custom visuals</p>
          <p>✅ Ensuring compliance</p>
        </div>
      </div>
    </div>
  )

  const renderResultsView = () => (
    <div className='max-w-6xl mx-auto px-6 py-8'>
      <div className='text-center mb-8'>
        <h2 className='text-3xl font-bold text-slate-900 mb-2'>
          Your Generated Ads
        </h2>
        <p className='text-slate-600 mb-6'>
          {whatsappTelegramAds.length} high-converting messaging ads ready to deploy
        </p>
        <button
          onClick={() => setCurrentView('form')}
          className='inline-flex items-center px-4 py-2 text-sm font-medium text-blue-600 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 transition-colors'
        >
          ← Generate New Ads
        </button>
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
    </div>
  )

  return (
    <div className='min-h-screen bg-slate-50'>
      <TopMenu />

      {currentView === 'form' && renderFormView()}
      {currentView === 'loading' && renderLoadingView()}
      {currentView === 'results' && renderResultsView()}
    </div>
  )
}

export const Route = createFileRoute('/ad-generator')({
  component: AdGenerator,
})
