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

// Templates Section Component
function TemplatesSection({ navigate }: { navigate: any }) {
  const [templates, setTemplates] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const fetchTemplates = async () => {
      try {
        const response = await fetch('/api/list_templates')
        if (response.ok) {
          const data = await response.json()
          setTemplates(data)
        }
      } catch (error) {
        console.error('Failed to fetch templates:', error)
      } finally {
        setIsLoading(false)
      }
    }
    fetchTemplates()
  }, [])

  if (isLoading) {
    return null
  }

  if (templates.length === 0) {
    return null
  }

  return (
    <section className='px-6 py-20 bg-gradient-to-br from-slate-50 to-purple-50/30'>
      <div className='max-w-7xl mx-auto'>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
          className='text-center mb-16'
        >
          <div className='inline-flex items-center gap-2 px-4 py-2 bg-purple-100/50 rounded-full text-purple-700 text-sm font-medium mb-6'>
            <Wand2 className='w-4 h-4' />
            AI-Powered Templates
          </div>
          <h2 className='text-4xl md:text-5xl font-bold text-slate-900 mb-6'>
            Start with a
            <span className='bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent'> Template</span>
          </h2>
          <p className='text-xl text-slate-600 max-w-3xl mx-auto'>
            Pre-configured workflows for common creative tasks. Just enter your prompt and let AI do the magic.
          </p>
        </motion.div>

        <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6'>
          {templates.map((template, index) => (
            <motion.div
              key={template.id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              viewport={{ once: true }}
              onClick={() => navigate({ to: '/template/$id', params: { id: template.id } })}
              className='group relative bg-white rounded-2xl overflow-hidden border border-slate-200/50 hover:border-purple-300/50 transition-all duration-300 hover:shadow-xl cursor-pointer'
            >
              {/* Thumbnail */}
              <div className='aspect-video bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center relative overflow-hidden'>
                <Sparkles className='w-16 h-16 text-white/90 group-hover:scale-110 transition-transform duration-300' />
                <div className='absolute inset-0 bg-gradient-to-t from-black/20 to-transparent' />
              </div>

              {/* Content */}
              <div className='p-6'>
                <div className='flex items-start justify-between mb-3'>
                  <h3 className='text-xl font-bold text-slate-900 group-hover:text-purple-600 transition-colors'>
                    {template.name}
                  </h3>
                </div>

                <p className='text-slate-600 text-sm mb-4 line-clamp-2'>
                  {template.description}
                </p>

                <div className='flex items-center justify-between'>
                  <span className='px-3 py-1 bg-purple-100 text-purple-700 text-xs font-medium rounded-full'>
                    {template.category}
                  </span>
                  <div className='flex items-center text-purple-600 font-medium text-sm group-hover:gap-1 transition-all duration-300'>
                    Try now
                    <ArrowRight className='w-4 h-4 group-hover:translate-x-1 transition-transform duration-300' />
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  )
}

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

  // Modern feature cards
  const features = [
    {
      icon: Pen,
      title: 'Creative Canvas',
      description: 'Interactive design workspace with real-time AI collaboration for visual content creation and ideation.',
      gradient: 'from-green-500 to-teal-600',
      action: () => setShowChatInput(true),
      badge: 'Most Popular'
    },
    {
      icon: Image,
      title: 'Visual Generator',
      description: 'Create stunning, mobile-optimized visuals with advanced AI image generation and brand consistency.',
      gradient: 'from-purple-500 to-pink-600',
      action: () => setShowChatInput(true)
    },
    {
      icon: Wand2,
      title: 'Smart Automation',
      description: 'Automate creative workflows with intelligent A/B testing, compliance monitoring, and performance optimization.',
      gradient: 'from-orange-500 to-red-600',
      action: () => setShowChatInput(true)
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
    setShowChatInput(true)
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

          {/* Main Canvas Input Section */}
          <section className='relative px-6 py-8 bg-gradient-to-br from-slate-50/50 via-white to-blue-50/30'>
            <div className='max-w-7xl mx-auto'>
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className='text-center'
              >
                <p className='text-slate-600 mb-4 text-lg'>Ready to turn your ideas into art?</p>
                <div className='bg-white/80 backdrop-blur-sm rounded-2xl p-6 shadow-xl border border-slate-200/50 max-w-5xl mx-auto'>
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
            </div>
          </section>


          {/* All Projects Section */}
          <section className='px-6 py-12 bg-slate-50'>
            <div className='max-w-7xl mx-auto'>
              <div className='flex items-center justify-between mb-8'>
                <div>
                  <h2 className='text-3xl font-bold text-slate-900 mb-2'>All Projects</h2>
                  <p className='text-slate-600'>Your creative canvases and projects</p>
                </div>
                <Button
                  onClick={handleNewProject}
                  size="lg"
                  className='bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white shadow-lg'
                >
                  <Plus className='w-5 h-5 mr-2' />
                  New Project
                </Button>
              </div>

              {/* Canvas List */}
              <div className='bg-white rounded-2xl p-6 shadow-sm border border-slate-200'>
                <CanvasList />
              </div>
            </div>
          </section>

          {/* Hidden Featured Projects */}
          <div className='hidden'>
            <FeaturedProjects />
          </div>
        </ScrollArea>
      </div>
    </div>
  )
}