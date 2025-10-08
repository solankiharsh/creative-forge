import { createCanvas } from '@/api/canvas'
import ChatTextarea from '@/components/chat/ChatTextarea'
import CanvasList from '@/components/home/CanvasList'
import FeaturedProjects from '@/components/home/FeaturedProjects'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Button } from '@/components/ui/button'
import { useConfigs } from '@/contexts/configs'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'
import { useMutation } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { nanoid } from 'nanoid'
import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import TopMenu from '@/components/TopMenu'
import {
  Sparkles,
  Zap,
  BarChart3,
  Palette,
  Video,
  Image,
  Bot,
  ArrowRight,
  Play,
  Target,
  TrendingUp,
  Users,
  MessageSquare,
  ChevronRight,
  ChevronLeft,
  Folder,
  Pen,
  Wand2,
  CheckCircle,
  Star,
  Globe,
  Shield,
  Rocket,
  Plus,
  X,
  Eye,
  Clock
} from 'lucide-react'

export const Route = createFileRoute('/')({
  component: Home,
})

function Home() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const [showChatInput, setShowChatInput] = useState(false)
  const [showProjects, setShowProjects] = useState(false)
  const [currentAdIndex, setCurrentAdIndex] = useState(0)
  const { setInitCanvas } = useConfigs()

  const { mutate: createCanvasMutation, isPending } = useMutation({
    mutationFn: createCanvas,
    onSuccess: (data, variables) => {
      setInitCanvas(true)
      navigate({
        to: '/canvas/$id',
        params: { id: data.id },
        search: {
          sessionId: variables.session_id,
        },
      })
    },
    onError: (error) => {
      toast.error(t('common:messages.error'), {
        description: error.message,
      })
    },
  })

  // Modern feature cards for ChatAds
  const features = [
    {
      icon: MessageSquare,
      title: 'ChatAds Studio',
      description: 'Generate high-converting WhatsApp and Telegram ads with AI-powered compliance checking and psychological triggers.',
      gradient: 'from-blue-500 to-purple-600',
      action: () => navigate({ to: '/ad-generator' }),
      badge: 'Most Popular'
    },
    {
      icon: Pen,
      title: 'Creative Canvas',
      description: 'Interactive design workspace with real-time AI collaboration for visual content creation and ideation.',
      gradient: 'from-green-500 to-teal-600',
      action: () => setShowChatInput(true)
    },
    {
      icon: Image,
      title: 'Visual Generator',
      description: 'Create stunning, mobile-optimized visuals with advanced AI image generation and brand consistency.',
      gradient: 'from-purple-500 to-pink-600'
    },
    {
      icon: Wand2,
      title: 'Smart Automation',
      description: 'Automate creative workflows with intelligent A/B testing, compliance monitoring, and performance optimization.',
      gradient: 'from-orange-500 to-red-600'
    }
  ]

  // Updated stats for internal platform
  const stats = [
    { number: '2.5K+', label: 'Ads Created', icon: Target },
    { number: '98%', label: 'Compliance Rate', icon: Shield },
    { number: '4.1x', label: 'Conversion Boost', icon: TrendingUp },
    { number: '25+', label: 'Active Teams', icon: Users }
  ]

  // Sample existing ads for carousel
  const existingAds = [
    {
      id: 1,
      headline: "🚀 Ready to 10x your trading profits?",
      preview: "Join 50,000+ traders who've already discovered our secret strategy. Limited spots available!",
      platform: "WhatsApp",
      performance: "4.2x CTR",
      gradient: "from-blue-500 to-purple-600"
    },
    {
      id: 2,
      headline: "💰 Your crypto portfolio needs this",
      preview: "Stop losing money on bad trades. Our AI analyzes 1000+ signals per second to find winning opportunities.",
      platform: "Telegram",
      performance: "3.8x Conversion",
      gradient: "from-green-500 to-teal-600"
    },
    {
      id: 3,
      headline: "⚡ Market crash? We're still profitable",
      preview: "While others panic, smart traders use our system. See how Sarah made $12K last week.",
      platform: "WhatsApp",
      performance: "5.1x ROI",
      gradient: "from-purple-500 to-pink-600"
    },
    {
      id: 4,
      headline: "🎯 The trading secret banks don't want you to know",
      preview: "Institutional-grade strategies now available to retail traders. Join the revolution.",
      platform: "Telegram",
      performance: "6.3x Engagement",
      gradient: "from-orange-500 to-red-600"
    },
    {
      id: 5,
      headline: "📈 From $500 to $50K in 6 months",
      preview: "Real results from real traders. No get-rich-quick schemes, just proven strategies that work.",
      platform: "WhatsApp",
      performance: "2.9x Conversion",
      gradient: "from-indigo-500 to-blue-600"
    }
  ]

  // Auto-rotate ads carousel
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentAdIndex((prev) => (prev + 1) % existingAds.length)
    }, 4000) // Change every 4 seconds

    return () => clearInterval(interval)
  }, [existingAds.length])

  const handleStartCreating = () => {
    navigate({ to: '/ad-generator' })
  }

  const handleGetStarted = () => {
    setShowProjects(true)
  }

  const handleNewProject = () => {
    setShowChatInput(true)
    setShowProjects(false)
  }

  const nextAd = () => {
    setCurrentAdIndex((prev) => (prev + 1) % existingAds.length)
  }

  const prevAd = () => {
    setCurrentAdIndex((prev) => (prev - 1 + existingAds.length) % existingAds.length)
  }

  return (
    <div className='flex min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-50'>
      {/* Main Content */}
      <div className='flex-1 flex flex-col'>
        <ScrollArea className='h-full'>
          <TopMenu />

          {/* Hero Section */}
          <section className='relative px-6 py-20 overflow-hidden'>
            {/* Background Elements */}
            <div className='absolute inset-0 bg-gradient-to-br from-blue-50/50 via-white to-purple-50/50' />
            <div className='absolute top-0 right-0 w-96 h-96 bg-gradient-to-br from-blue-400/10 to-purple-400/10 rounded-full blur-3xl' />
            <div className='absolute bottom-0 left-0 w-96 h-96 bg-gradient-to-tr from-green-400/10 to-blue-400/10 rounded-full blur-3xl' />

            <div className='relative max-w-7xl mx-auto'>
              <div className='text-center max-w-4xl mx-auto'>
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.8 }}
                  className='mb-6'
                >
                  <div className='inline-flex items-center gap-2 px-4 py-2 bg-blue-100/50 rounded-full text-blue-700 text-sm font-medium mb-6'>
                    <Sparkles className='w-4 h-4' />
                    Internal Creative Platform
                  </div>

                  <h1 className='text-6xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-slate-900 via-blue-900 to-purple-900 bg-clip-text text-transparent leading-tight'>
                    Create Conversations That Convert
                  </h1>

                  <p className='text-xl md:text-2xl text-slate-600 mb-8 leading-relaxed max-w-3xl mx-auto'>
                    Generate high-converting WhatsApp and Telegram ads with AI-powered compliance checking.
                    Turn conversations into customers with personalized messaging that feels authentic.
                  </p>
                </motion.div>

                {!showChatInput && !showProjects ? (
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8, delay: 0.2 }}
                    className='flex flex-col sm:flex-row gap-4 justify-center items-center mb-12'
                  >
                    {/* Primary CTA */}
                    <Button
                      onClick={handleStartCreating}
                      size='lg'
                      className='bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-8 py-4 text-lg font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105'
                    >
                      <MessageSquare className='w-5 h-5 mr-2' />
                      Start Creating Ads
                      <ArrowRight className='w-5 h-5 ml-2' />
                    </Button>

                    {/* Secondary CTA */}
                    <Button
                      onClick={handleGetStarted}
                      size='lg'
                      variant='outline'
                      className='border-slate-300 text-slate-700 hover:bg-slate-50 hover:text-slate-900 px-8 py-4 text-lg font-semibold rounded-xl transition-all duration-300'
                    >
                      <Pen className='w-5 h-5 mr-2' />
                      Get Started
                    </Button>
                  </motion.div>
                ) : showProjects ? (
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5 }}
                    className='w-full max-w-4xl mx-auto mb-12'
                  >
                    <div className='bg-white/80 backdrop-blur-sm rounded-2xl p-8 shadow-xl border border-slate-200/50'>
                      <div className='flex items-center justify-between mb-6'>
                        <div className='text-center flex-1'>
                          <h3 className='text-2xl font-bold text-slate-900 mb-2'>Your Creative Projects</h3>
                          <p className='text-slate-600'>Continue working on existing projects or start a new one</p>
                        </div>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setShowProjects(false)}
                          className='text-slate-500 hover:text-slate-700'
                        >
                          <X className='w-5 h-5' />
                        </Button>
                      </div>

                      <div className='grid grid-cols-1 lg:grid-cols-2 gap-8'>
                        {/* Projects List */}
                        <div>
                          <div className='flex items-center justify-between mb-4'>
                            <h4 className='text-lg font-semibold text-slate-900'>Recent Projects</h4>
                            <Button
                              onClick={handleNewProject}
                              size="sm"
                              className='bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white'
                            >
                              <Plus className='w-4 h-4 mr-2' />
                              New Project
                            </Button>
                          </div>
                          <div className='max-h-80 overflow-y-auto'>
                            <CanvasList />
                          </div>
                        </div>

                        {/* Quick Start Options */}
                        <div>
                          <h4 className='text-lg font-semibold text-slate-900 mb-4'>Quick Start</h4>
                          <div className='space-y-3'>
                            <Button
                              onClick={handleNewProject}
                              variant="outline"
                              className='w-full justify-start text-left p-4 h-auto border-slate-200 hover:border-blue-300 hover:bg-blue-50/50'
                            >
                              <div className='w-10 h-10 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mr-3'>
                                <Pen className='w-5 h-5 text-white' />
                              </div>
                              <div>
                                <div className='font-semibold text-slate-900'>Blank Canvas</div>
                                <div className='text-sm text-slate-600'>Start with a clean slate</div>
                              </div>
                            </Button>

                            <Button
                              onClick={() => navigate({ to: '/ad-generator' })}
                              variant="outline"
                              className='w-full justify-start text-left p-4 h-auto border-slate-200 hover:border-green-300 hover:bg-green-50/50'
                            >
                              <div className='w-10 h-10 rounded-lg bg-gradient-to-br from-green-500 to-teal-600 flex items-center justify-center mr-3'>
                                <MessageSquare className='w-5 h-5 text-white' />
                              </div>
                              <div>
                                <div className='font-semibold text-slate-900'>ChatAds</div>
                                <div className='text-sm text-slate-600'>Create messaging campaigns</div>
                              </div>
                            </Button>

                            <Button
                              onClick={handleNewProject}
                              variant="outline"
                              className='w-full justify-start text-left p-4 h-auto border-slate-200 hover:border-purple-300 hover:bg-purple-50/50'
                            >
                              <div className='w-10 h-10 rounded-lg bg-gradient-to-br from-purple-500 to-pink-600 flex items-center justify-center mr-3'>
                                <Image className='w-5 h-5 text-white' />
                              </div>
                              <div>
                                <div className='font-semibold text-slate-900'>Visual Design</div>
                                <div className='text-sm text-slate-600'>Create images and graphics</div>
                              </div>
                            </Button>
                          </div>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                ) : (
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5 }}
                    className='w-full max-w-2xl mx-auto mb-12'
                  >
                    <div className='bg-white/80 backdrop-blur-sm rounded-2xl p-8 shadow-xl border border-slate-200/50'>
                      <div className='flex items-center justify-between mb-6'>
                        <div className='text-center flex-1'>
                          <h3 className='text-2xl font-bold text-slate-900 mb-2'>Creative Canvas</h3>
                          <p className='text-slate-600'>Describe what you want to create and let AI help you build it</p>
                        </div>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setShowChatInput(false)}
                          className='text-slate-500 hover:text-slate-700'
                        >
                          <X className='w-5 h-5' />
                        </Button>
                      </div>
                      <ChatTextarea
                        className='w-full'
                        messages={[]}
                        onSendMessages={(messages, configs) => {
                          createCanvasMutation({
                            name: t('home:newCanvas'),
                            canvas_id: nanoid(),
                            messages: messages,
                            session_id: nanoid(),
                            text_model: configs.textModel,
                            tool_list: configs.toolList,
                            system_prompt: localStorage.getItem('system_prompt') || DEFAULT_SYSTEM_PROMPT,
                          })
                        }}
                        pending={isPending}
                      />
                    </div>
                  </motion.div>
                )}

                {/* Stats Section - Only show when not in expanded states */}
                {!showChatInput && !showProjects && (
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
                )}
              </div>
            </div>
          </section>

          {/* Canvas Section - Always visible */}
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
          </section>

          {/* Features Section - Only show when not in expanded states */}
          {!showChatInput && !showProjects && (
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
          )}

          {/* Existing Ads Carousel Section - Only show when not in expanded states */}
          {!showChatInput && !showProjects && (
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

                    <Button
                      variant="outline"
                      size="sm"
                      onClick={nextAd}
                      className='w-10 h-10 p-0 rounded-full'
                    >
                      <ChevronRight className='w-4 h-4' />
                    </Button>
                  </div>
                </div>
              </div>
            </section>
          )}

          {/* CTA Section - Only show when not in expanded states */}
          {!showChatInput && !showProjects && (
            <section className='px-6 py-20 bg-gradient-to-r from-blue-600 to-purple-600'>
              <div className='max-w-4xl mx-auto text-center'>
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.8 }}
                  viewport={{ once: true }}
                >
                  <h2 className='text-4xl md:text-5xl font-bold text-white mb-6'>
                    Ready to create your next campaign?
                  </h2>
                  <p className='text-xl text-blue-100 mb-8 max-w-2xl mx-auto'>
                    Join your teammates in creating high-converting conversational ads with AI-powered precision.
                  </p>

                  <div className='flex flex-col sm:flex-row gap-4 justify-center items-center'>
                    <Button
                      onClick={handleStartCreating}
                      size='lg'
                      className='bg-white text-blue-600 hover:bg-blue-50 px-8 py-4 text-lg font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105'
                    >
                      <MessageSquare className='w-5 h-5 mr-2' />
                      Start Creating Now
                      <ArrowRight className='w-5 h-5 ml-2' />
                    </Button>

                    <Button
                      onClick={handleGetStarted}
                      size='lg'
                      variant='outline'
                      className='border-white/30 text-white hover:bg-white/10 px-8 py-4 text-lg font-semibold rounded-xl transition-all duration-300'
                    >
                      Try Creative Canvas
                    </Button>
                  </div>
                </motion.div>
              </div>
            </section>
          )}

          {/* Hidden Featured Projects */}
          <div className='hidden'>
            <FeaturedProjects />
          </div>
        </ScrollArea>
      </div>
    </div>
  )
}
