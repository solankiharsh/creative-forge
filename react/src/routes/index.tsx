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
import { useState } from 'react'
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
  Users
} from 'lucide-react'

export const Route = createFileRoute('/')({
  component: Home,
})

function Home() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const { setInitCanvas } = useConfigs()
  const [showChatInput, setShowChatInput] = useState(false)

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

  const aiAgents = [
    {
      icon: Image,
      title: t('home:aiAgents.imageGenerator.title'),
      description: t('home:aiAgents.imageGenerator.description'),
      status: t('home:aiAgents.imageGenerator.status'),
      color: 'bg-gradient-to-br from-purple-500 to-blue-600'
    },
    {
      icon: Video,
      title: t('home:aiAgents.videoGenerator.title'),
      description: t('home:aiAgents.videoGenerator.description'),
      status: t('home:aiAgents.videoGenerator.status'),
      color: 'bg-gradient-to-br from-orange-500 to-red-600'
    },
    {
      icon: Palette,
      title: t('home:aiAgents.designAgent.title'),
      description: t('home:aiAgents.designAgent.description'),
      status: t('home:aiAgents.designAgent.status'),
      color: 'bg-gradient-to-br from-green-500 to-teal-600'
    },
    {
      icon: Bot,
      title: t('home:aiAgents.comfyuiAgent.title'),
      description: t('home:aiAgents.comfyuiAgent.description'),
      status: t('home:aiAgents.comfyuiAgent.status'),
      color: 'bg-gradient-to-br from-pink-500 to-purple-600'
    }
  ]

  return (
    <div className='flex flex-col h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900'>
      <ScrollArea className='h-full'>
        <TopMenu />

        {/* Hero Section */}
        <div className='relative flex flex-col items-center justify-center min-h-[80vh] px-6 text-center'>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            className='max-w-4xl mx-auto'
          >
            <div className='mb-6'>
              <Sparkles className='w-12 h-12 text-blue-400 mx-auto mb-4' />
              <h1 className='text-5xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-white via-blue-100 to-purple-100 bg-clip-text text-transparent'>
                {t('home:title')}
              </h1>
              <p className='text-xl md:text-2xl text-gray-300 mb-8 leading-relaxed'>
                {t('home:subtitle')}
              </p>
            </div>

            <div className='mb-8'>
              <h2 className='text-3xl md:text-4xl font-bold text-white mb-2'>
                {t('home:hero.tagline')}
              </h2>
              <p className='text-lg text-blue-300'>
                {t('home:hero.description')}
              </p>
            </div>

            {!showChatInput ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.5 }}
              >
                <Button
                  onClick={() => setShowChatInput(true)}
                  size='lg'
                  className='bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-8 py-4 text-lg font-semibold rounded-full shadow-lg hover:shadow-xl transition-all duration-300'
                >
                  <Play className='w-5 h-5 mr-2' />
                  {t('home:startCreating')}
                </Button>
              </motion.div>
            ) : (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className='w-full max-w-2xl mx-auto'
              >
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
              </motion.div>
            )}
          </motion.div>
        </div>

        {/* AI Agents Section */}
        <div className='px-6 py-20 bg-slate-800/50'>
          <div className='max-w-6xl mx-auto'>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
              viewport={{ once: true }}
              className='text-center mb-16'
            >
              <h2 className='text-4xl md:text-5xl font-bold text-white mb-4'>
                {t('home:aiAgents.title')}
              </h2>
              <p className='text-xl text-gray-300 mb-8'>
                {t('home:aiAgents.subtitle')}
              </p>
              <p className='text-lg text-gray-400 max-w-3xl mx-auto'>
                {t('home:aiAgents.description')}
              </p>
            </motion.div>

            <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-16'>
              {aiAgents.map((agent, index) => (
                <motion.div
                  key={agent.title}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: index * 0.1 }}
                  viewport={{ once: true }}
                  className='bg-slate-700/50 backdrop-blur-sm rounded-xl p-6 border border-slate-600/30 hover:border-slate-500/50 transition-all duration-300 hover:shadow-xl'
                >
                  <div className={`w-12 h-12 rounded-lg ${agent.color} flex items-center justify-center mb-4`}>
                    <agent.icon className='w-6 h-6 text-white' />
                  </div>
                  <h3 className='text-lg font-semibold text-white mb-2'>{agent.title}</h3>
                  <p className='text-sm text-gray-400 mb-4'>{agent.description}</p>
                  <div className='flex items-center justify-between'>
                    <span className='text-xs bg-green-500/20 text-green-400 px-2 py-1 rounded-full'>
                      {agent.status}
                    </span>
                    <ArrowRight className='w-4 h-4 text-gray-500' />
                  </div>
                </motion.div>
              ))}
            </div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
              viewport={{ once: true }}
              className='text-center'
            >
              <p className='text-lg text-gray-300 mb-8 max-w-4xl mx-auto'>
                {t('home:aiAgents.features')}
              </p>
            </motion.div>
          </div>
        </div>

        {/* Data-Driven Section */}
        <div className='px-6 py-20 bg-slate-900/50'>
          <div className='max-w-6xl mx-auto'>
            <div className='grid grid-cols-1 lg:grid-cols-2 gap-12 items-center'>
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                whileInView={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.8 }}
                viewport={{ once: true }}
              >
                <h2 className='text-4xl md:text-5xl font-bold text-white mb-6'>
                  {t('home:dataDriven.title')}
                </h2>
                <p className='text-lg text-gray-300 mb-8 leading-relaxed'>
                  {t('home:dataDriven.description')}
                </p>
                <div className='flex items-center gap-4'>
                  <div className='text-4xl font-bold text-blue-400'>
                    {t('home:dataDriven.metric')}
                  </div>
                  <div className='text-sm text-gray-400'>
                    {t('home:dataDriven.metricLabel')}
                  </div>
                </div>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, x: 20 }}
                whileInView={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.8 }}
                viewport={{ once: true }}
                className='relative'
              >
                <div className='bg-gradient-to-br from-blue-600/20 to-purple-600/20 rounded-2xl p-8 border border-slate-600/30'>
                  <div className='flex items-center justify-center w-32 h-32 mx-auto mb-6 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full'>
                    <TrendingUp className='w-16 h-16 text-white' />
                  </div>
                  <div className='text-center'>
                    <h3 className='text-xl font-semibold text-white mb-2'>Performance Analytics</h3>
                    <p className='text-gray-400'>Real-time insights and optimization</p>
                  </div>
                </div>
              </motion.div>
            </div>
          </div>
        </div>

        {/* Content Orchestration Section */}
        <div className='px-6 py-20 bg-slate-800/30'>
          <div className='max-w-6xl mx-auto text-center'>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
              viewport={{ once: true }}
            >
              <h2 className='text-4xl md:text-5xl font-bold text-white mb-6'>
                {t('home:contentOrchestration.title')}
              </h2>
              <h3 className='text-2xl text-blue-300 mb-6'>
                {t('home:contentOrchestration.subtitle')}
              </h3>
              <p className='text-lg text-gray-300 mb-8 max-w-4xl mx-auto leading-relaxed'>
                {t('home:contentOrchestration.description')}
              </p>
              <Button
                variant='outline'
                size='lg'
                className='border-blue-500 text-blue-400 hover:bg-blue-500 hover:text-white px-8 py-4 text-lg font-semibold rounded-full'
              >
                {t('home:contentOrchestration.cta')}
                <ArrowRight className='w-5 h-5 ml-2' />
              </Button>
            </motion.div>
          </div>
        </div>

        {/* AI Workforce Section */}
        <div className='px-6 py-20 bg-slate-900/50'>
          <div className='max-w-6xl mx-auto'>
            <div className='grid grid-cols-1 lg:grid-cols-2 gap-12 items-center'>
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                whileInView={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.8 }}
                viewport={{ once: true }}
                className='relative'
              >
                <div className='bg-gradient-to-br from-purple-600/20 to-pink-600/20 rounded-2xl p-8 border border-slate-600/30'>
                  <div className='flex items-center justify-center w-32 h-32 mx-auto mb-6 bg-gradient-to-br from-purple-500 to-pink-600 rounded-full'>
                    <Users className='w-16 h-16 text-white' />
                  </div>
                  <div className='text-center'>
                    <h3 className='text-xl font-semibold text-white mb-2'>AI Team Collaboration</h3>
                    <p className='text-gray-400'>Seamless workflow integration</p>
                  </div>
                </div>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, x: 20 }}
                whileInView={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.8 }}
                viewport={{ once: true }}
              >
                <h2 className='text-4xl md:text-5xl font-bold text-white mb-6'>
                  {t('home:aiWorkforce.title')}
                </h2>
                <h3 className='text-2xl text-purple-300 mb-6'>
                  {t('home:aiWorkforce.subtitle')}
                </h3>
                <p className='text-lg text-gray-300 mb-8 leading-relaxed'>
                  {t('home:aiWorkforce.description')}
                </p>
                <Button
                  variant='outline'
                  size='lg'
                  className='border-purple-500 text-purple-400 hover:bg-purple-500 hover:text-white px-8 py-4 text-lg font-semibold rounded-full'
                >
                  {t('home:aiWorkforce.cta')}
                  <ArrowRight className='w-5 h-5 ml-2' />
                </Button>
              </motion.div>
            </div>
          </div>
        </div>

        {/* Existing Components */}
        <div className='bg-slate-900'>
          <CanvasList />
          <FeaturedProjects />
        </div>
      </ScrollArea>
    </div>
  )
}
