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

  {/* Stats Section - Only show when not in expanded states */ }
  {
    !showChatInput && !showProjects && (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.4 }}
        className='grid grid-cols-2 md:grid-cols-4 gap-8 max-w-4xl mx-auto'
      >
        {stats.map((stat, index) => (
          <div key={index} className='text-center'>
            <div className='flex items-center justify-center mb-2'>
              <stat.icon className='w-6 h-6 text-blue-600 mr-2' />
              <div className='text-3xl font-bold text-slate-900'>{stat.number}</div>
            </div>
            <div className='text-sm text-slate-600 font-medium'>{stat.label}</div>
          </div>
        ))}
      </motion.div>
    )
  }
              </div >
            </div >
          </section >

    {/* Canvas Section - Always visible */ }
    < section className = 'px-6 py-20 bg-gradient-to-br from-slate-50 to-blue-50/30' >
      <div className='max-w-7xl mx-auto'>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
          className='text-center mb-16'
        >
          <div className='inline-flex items-center gap-2 px-4 py-2 bg-green-100/50 rounded-full text-green-700 text-sm font-medium mb-6'>
            <Pen className='w-4 h-4' />
            Creative Canvas
          </div>
          <h2 className='text-4xl md:text-5xl font-bold text-slate-900 mb-6'>
            Your Creative Workspace
            <span className='bg-gradient-to-r from-green-600 to-teal-600 bg-clip-text text-transparent'> is ready</span>
          </h2>
          <p className='text-xl text-slate-600 max-w-3xl mx-auto'>
            Access your existing projects or start a new creative canvas with AI-powered collaboration.
          </p>
        </motion.div>

        <div className='grid grid-cols-1 lg:grid-cols-3 gap-8'>
          {/* Canvas List */}
          <div className='lg:col-span-2'>
            <div className='bg-white/80 backdrop-blur-sm rounded-2xl p-8 shadow-xl border border-slate-200/50'>
              <div className='flex items-center justify-between mb-6'>
                <h3 className='text-2xl font-bold text-slate-900'>Recent Projects</h3>
                <div className='flex gap-2'>
                  <Button
                    onClick={() => navigate({ to: '/library' })}
                    variant="outline"
                    size="sm"
                    className='border-slate-300 text-slate-700 hover:bg-slate-50'
                  >
                    View All
                  </Button>
                  <Button
                    onClick={handleNewProject}
                    className='bg-gradient-to-r from-green-600 to-teal-600 hover:from-green-700 hover:to-teal-700 text-white'
                  >
                    <Plus className='w-4 h-4 mr-2' />
                    New Canvas
                  </Button>
                </div>
              </div>
              <div className='max-h-96 overflow-y-auto'>
                <CanvasList />
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className='space-y-6'>
            <div className='bg-white/80 backdrop-blur-sm rounded-2xl p-6 shadow-xl border border-slate-200/50'>
              <h4 className='text-lg font-semibold text-slate-900 mb-4'>Quick Start</h4>
              <div className='space-y-3'>
                <Button
                  onClick={handleNewProject}
                  variant="outline"
                  className='w-full justify-start text-left p-4 h-auto border-slate-200 hover:border-green-300 hover:bg-green-50/50'
                >
                  <div className='w-10 h-10 rounded-lg bg-gradient-to-br from-green-500 to-teal-600 flex items-center justify-center mr-3'>
                    <Pen className='w-5 h-5 text-white' />
                  </div>
                  <div>
                    <div className='font-semibold text-slate-900'>Blank Canvas</div>
                    <div className='text-sm text-slate-600'>Start with a clean slate</div>
                  </div>
                </Button>

                <Button
                  onClick={() => setShowChatInput(true)}
                  variant="outline"
                  className='w-full justify-start text-left p-4 h-auto border-slate-200 hover:border-blue-300 hover:bg-blue-50/50'
                >
                  <div className='w-10 h-10 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mr-3'>
                    <Bot className='w-5 h-5 text-white' />
                  </div>
                  <div>
                    <div className='font-semibold text-slate-900'>AI Assistant</div>
                    <div className='text-sm text-slate-600'>Describe your vision</div>
                  </div>
                </Button>
              </div>
            </div>

            <div className='bg-white/80 backdrop-blur-sm rounded-2xl p-6 shadow-xl border border-slate-200/50'>
              <h4 className='text-lg font-semibold text-slate-900 mb-4'>Canvas Features</h4>
              <div className='space-y-3 text-sm text-slate-600'>
                <div className='flex items-center gap-2'>
                  <div className='w-2 h-2 bg-green-500 rounded-full'></div>
                  Real-time AI collaboration
                </div>
                <div className='flex items-center gap-2'>
                  <div className='w-2 h-2 bg-green-500 rounded-full'></div>
                  Interactive design tools
                </div>
                <div className='flex items-center gap-2'>
                  <div className='w-2 h-2 bg-green-500 rounded-full'></div>
                  Image generation
                </div>
                <div className='flex items-center gap-2'>
                  <div className='w-2 h-2 bg-green-500 rounded-full'></div>
                  Export to multiple formats
                </div>
              </div>
            </div>

            <div className='bg-gradient-to-br from-green-50 to-teal-50 rounded-2xl p-6 border border-green-200/50'>
              <div className='text-center'>
                <div className='w-12 h-12 mx-auto mb-3 rounded-full bg-gradient-to-br from-green-500 to-teal-600 flex items-center justify-center'>
                  <Pen className='w-6 h-6 text-white' />
                </div>
                <h4 className='font-semibold text-slate-900 mb-1'>Ready to Create?</h4>
                <p className='text-sm text-slate-600 mb-4'>Start your next creative project with AI assistance</p>
                <Button
                  onClick={handleNewProject}
                  size="sm"
                  className='w-full bg-gradient-to-r from-green-600 to-teal-600 hover:from-green-700 hover:to-teal-700 text-white'
                >
                  <Plus className='w-4 h-4 mr-2' />
                  Start Creating
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>
          </section >

    {/* Features Section - Only show when not in expanded states */ }
  {
    !showChatInput && !showProjects && (
      <section className='px-6 py-20 bg-white'>
        <div className='max-w-7xl mx-auto'>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className='text-center mb-16'
          >
            <div className='inline-flex items-center gap-2 px-4 py-2 bg-purple-100/50 rounded-full text-purple-700 text-sm font-medium mb-6'>
              <Rocket className='w-4 h-4' />
              Powerful Features
            </div>
            <h2 className='text-4xl md:text-5xl font-bold text-slate-900 mb-6'>
              Everything you need to create
              <span className='bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent'> winning campaigns</span>
            </h2>
            <p className='text-xl text-slate-600 max-w-3xl mx-auto'>
              From AI-powered ad generation to compliance monitoring, our suite of tools helps you create, optimize, and scale your messaging campaigns.
            </p>
          </motion.div>

          <div className='grid grid-cols-1 md:grid-cols-2 gap-8'>
            {features.map((feature, index) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: index * 0.1 }}
                viewport={{ once: true }}
                className='group relative bg-white rounded-2xl p-8 border border-slate-200/50 hover:border-slate-300/50 transition-all duration-300 hover:shadow-xl cursor-pointer'
                onClick={feature.action}
              >
                {feature.badge && (
                  <div className='absolute -top-3 left-6'>
                    <div className='bg-gradient-to-r from-blue-600 to-purple-600 text-white text-xs font-semibold px-3 py-1 rounded-full'>
                      {feature.badge}
                    </div>
                  </div>
                )}

                <div className={`w-14 h-14 rounded-xl bg-gradient-to-br ${feature.gradient} flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300`}>
                  <feature.icon className='w-7 h-7 text-white' />
                </div>

                <h3 className='text-xl font-bold text-slate-900 mb-3 group-hover:text-blue-600 transition-colors'>
                  {feature.title}
                </h3>

                <p className='text-slate-600 mb-4 leading-relaxed'>
                  {feature.description}
                </p>

                <div className='flex items-center text-blue-600 font-medium group-hover:gap-2 transition-all duration-300'>
                  Learn more
                  <ArrowRight className='w-4 h-4 ml-1 group-hover:translate-x-1 transition-transform duration-300' />
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>
    )
  }

  {/* Existing Ads Carousel Section - Only show when not in expanded states */ }
  {
    !showChatInput && !showProjects && (
      <section className='px-6 py-20 bg-gradient-to-br from-slate-50 to-blue-50/30'>
        <div className='max-w-7xl mx-auto'>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className='text-center mb-16'
          >
            <div className='inline-flex items-center gap-2 px-4 py-2 bg-green-100/50 rounded-full text-green-700 text-sm font-medium mb-6'>
              <Eye className='w-4 h-4' />
              Recently Created Ads
            </div>
            <h2 className='text-4xl md:text-5xl font-bold text-slate-900 mb-6'>
              See what our teams are creating
            </h2>
            <p className='text-xl text-slate-600 max-w-3xl mx-auto'>
              Browse through high-performing ads created by our internal teams using ChatAds Studio.
            </p>
          </motion.div>

          {/* Ads Carousel */}
          <div className='relative max-w-4xl mx-auto'>
            <div className='overflow-hidden rounded-2xl'>
              <motion.div
                key={currentAdIndex}
                initial={{ opacity: 0, x: 100 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -100 }}
                transition={{ duration: 0.5 }}
                className='bg-white rounded-2xl p-8 shadow-lg border border-slate-200/50'
              >
                <div className='grid grid-cols-1 lg:grid-cols-2 gap-8 items-center'>
                  {/* Ad Content */}
                  <div>
                    <div className='flex items-center gap-3 mb-4'>
                      <div className={`w-12 h-12 rounded-lg bg-gradient-to-br ${existingAds[currentAdIndex].gradient} flex items-center justify-center`}>
                        <MessageSquare className='w-6 h-6 text-white' />
                      </div>
                      <div>
                        <div className='font-semibold text-slate-900'>{existingAds[currentAdIndex].platform}</div>
                        <div className='text-sm text-slate-600'>{existingAds[currentAdIndex].performance}</div>
                      </div>
                    </div>

                    <h3 className='text-2xl font-bold text-slate-900 mb-4'>
                      {existingAds[currentAdIndex].headline}
                    </h3>

                    <p className='text-slate-600 leading-relaxed mb-6'>
                      {existingAds[currentAdIndex].preview}
                    </p>

                    <div className='flex items-center gap-4'>
                      <Button
                        onClick={() => navigate({ to: '/ad-generator' })}
                        className='bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white'
                      >
                        Create Similar Ad
                      </Button>
                      <div className='flex items-center text-sm text-slate-500'>
                        <Clock className='w-4 h-4 mr-1' />
                        Created 2 days ago
                      </div>
                    </div>
                  </div>

                  {/* Mock Phone Preview */}
                  <div className='flex justify-center'>
                    <div className='relative'>
                      <div className='w-64 h-96 bg-slate-900 rounded-3xl p-2 shadow-2xl'>
                        <div className='w-full h-full bg-white rounded-2xl overflow-hidden'>
                          {/* WhatsApp/Telegram UI Mock */}
                          <div className='bg-green-500 p-4 text-white'>
                            <div className='flex items-center gap-3'>
                              <div className='w-8 h-8 bg-white/20 rounded-full'></div>
                              <div>
                                <div className='font-semibold text-sm'>Trading Bot</div>
                                <div className='text-xs opacity-75'>Online</div>
                              </div>
                            </div>
                          </div>
                          <div className='p-4 space-y-3'>
                            <div className='bg-slate-100 rounded-lg p-3 text-sm'>
                              {existingAds[currentAdIndex].headline}
                            </div>
                            <div className='bg-slate-100 rounded-lg p-3 text-xs text-slate-600'>
                              {existingAds[currentAdIndex].preview.substring(0, 80)}...
                            </div>
                            <div className='bg-blue-500 text-white rounded-lg p-3 text-sm ml-8'>
                              Tell me more! 🚀
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>

            {/* Carousel Controls */}
            <div className='flex items-center justify-center gap-4 mt-8'>
              <Button
                variant="outline"
                size="sm"
                onClick={prevAd}
                className='w-10 h-10 p-0 rounded-full'
              >
                <ChevronLeft className='w-4 h-4' />
              </Button>

              <div className='flex gap-2'>
                {existingAds.map((_, index) => (
                  <button
                    key={index}
                    onClick={() => setCurrentAdIndex(index)}
                    className={`w-2 h-2 rounded-full transition-all duration-300 ${index === currentAdIndex ? 'bg-blue-600 w-6' : 'bg-slate-300'
                      }`}
                  />
                ))}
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
