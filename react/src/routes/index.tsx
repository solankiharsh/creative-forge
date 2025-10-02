import { createFileRoute } from '@tanstack/react-router'
import TopMenu from '@/components/TopMenu'
import {
  WhatsappTelegramAdForm,
  WhatsappTelegramAdCard
} from '@/components/ad-generator'
import { WhatsAppTelegramAd } from '@/types/types'
import { useState, useEffect } from 'react'
import { motion } from 'motion/react'
import { useTranslation } from 'react-i18next'

interface EnhancedOptions {
  num_ads: number
  image_aspect_ratio: string
}

export const Route = createFileRoute('/')({
  component: AdGenerator,
})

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
        setGenerationProgress('Loading your previous session...')

        try {
          const response = await fetch(
            `/api/ad-generation/sessions/${sessionId}`
          )

          if (!response.ok) {
            throw new Error('Session not found')
          }

          const data = await response.json()

          if (data.success && data.session?.ads && data.session.ads.length > 0) {
            setWhatsappTelegramAds(data.session.ads)
            setCurrentSessionId(sessionId)
            setCurrentView('results')
          }
        } catch (error) {
          console.error('Error loading session:', error)
        } finally {
          setIsLoadingSession(false)
        }
      }
    }

    loadSessionFromUrl()
  }, [])

  const handleGenerateEnhancedWhatsappTelegram = async (
    productCategory: string,
    referralUrl: string,
    options: EnhancedOptions
  ) => {
    setIsGeneratingEnhanced(true)
    setCurrentView('loading')
    setGenerationProgress('Generating ads...')

    try {
      const response = await fetch('/api/ad-generation/generate-ads-enhanced', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          product_name: productCategory,
          referral_url: referralUrl,
          num_ads: options.num_ads,
          image_aspect_ratio: options.image_aspect_ratio,
        }),
      })

      const result = await response.json()

      if (response.ok) {
        // Backend returns array of ads
        const ads = Array.isArray(result) ? result : []
        setWhatsappTelegramAds(ads)

        // Save session ID for persistence
        if (ads.length > 0) {
          // Generate a unique session ID if not provided
          const sessionId = ads[0].session_id || `session_${Date.now()}`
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
    } catch (error: any) {
      console.error('Error generating enhanced WhatsApp/Telegram ads:', error)

      // Extract error message
      let errorMessage = 'Failed to generate ads. Please try again.'

      if (error.message) {
        errorMessage = error.message
      }

      // Show user-friendly error message
      alert(errorMessage)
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
    <div className='flex flex-col items-center justify-center min-h-[calc(100vh-4rem)] px-6'>
      <motion.div
        className='flex flex-col items-center gap-6'
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
      >
        <div className='relative'>
          <div className='w-20 h-20 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin'></div>
        </div>
        <div className='text-center'>
          <h2 className='text-2xl font-bold text-slate-900 mb-2'>
            {isLoadingSession ? 'Loading Session' : 'Generating Your Ads'}
          </h2>
          <p className='text-slate-600'>{generationProgress}</p>
        </div>
      </motion.div>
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
