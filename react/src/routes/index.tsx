import { createCanvas } from '@/api/canvas'
import ChatTextarea from '@/components/chat/ChatTextarea'
import CanvasList from '@/components/home/CanvasList'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useConfigs } from '@/contexts/configs'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'
import { useMutation, useQuery } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { motion, AnimatePresence } from 'motion/react'
import { nanoid } from 'nanoid'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import TopMenu from '@/components/TopMenu'
import { Sparkles, Lock } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'
import { LoginDialog } from '@/components/auth/LoginDialog'
import { SignupDialog } from '@/components/auth/SignupDialog'
import { useState } from 'react'
import { logger } from '@/lib/logger'

export const Route = createFileRoute('/')({
  component: Home,
})

interface Template {
  id: string
  name: string
  description: string
  category: string
  model: string
  provider: string
  thumbnail?: string
}

function Home() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const { setInitCanvas } = useConfigs()
  const { user, loading: authLoading } = useAuth()
  const [showLogin, setShowLogin] = useState(true)
  const [showSignup, setShowSignup] = useState(false)

  const { mutate: createCanvasMutation, isPending } = useMutation({
    mutationFn: createCanvas,
    onSuccess: (data, variables) => {
      setInitCanvas(true)
      logger.logCanvasCreate(data.id)
      navigate({
        to: '/canvas/$id',
        params: { id: data.id },
        search: {
          sessionId: variables.session_id,
        },
      })
    },
    onError: (error) => {
      logger.logError('Failed to create canvas', { error: error.message })
      toast.error(t('common:messages.error'), {
        description: error.message,
      })
    },
  })

  // Fetch templates for Explore section
  const { data: templates = [] } = useQuery({
    queryKey: ['templates'],
    queryFn: async () => {
      const response = await fetch('/api/templates/list_templates')
      if (!response.ok) return []
      return response.json() as Promise<Template[]>
    },
  })

  const handleTemplateClick = (templateId: string) => {
    navigate({ to: '/template/$id', params: { id: templateId } })
  }

  // Show landing page with centered auth dialog if not logged in
  if (!authLoading && !user) {
    return (
      <div className='flex flex-col h-screen bg-gradient-to-br from-gray-50 to-gray-100'>
        {/* Top navigation bar */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 bg-white/80 backdrop-blur-sm">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-orange-500 to-red-500 rounded-lg flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-bold text-gray-900">Creative Forge</span>
            <span className="text-xs px-2 py-1 bg-blue-100 text-blue-700 rounded-full font-medium">beta</span>
          </div>
        </div>

        {/* Centered auth dialog */}
        <div className="flex-1 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="w-full max-w-md"
          >
            <div className="bg-white rounded-2xl shadow-2xl overflow-hidden border border-gray-200">
              <div className="p-8">
                {/* Lock Icon */}
                <div className="flex justify-center mb-6">
                  <div className="bg-gray-900 rounded-2xl p-4">
                    <Lock className="w-8 h-8 text-white" />
                  </div>
                </div>

                {/* Heading */}
                <h2 className="text-2xl font-bold text-center text-gray-900 mb-2">
                  Welcome to Creative Forge
                </h2>
                <p className="text-center text-gray-600 mb-8">
                  Please sign in to continue using AI Design Assistant
                </p>

                {showLogin ? (
                  <LoginDialog
                    onClose={() => { }}
                    onSwitchToSignup={() => {
                      setShowLogin(false)
                      setShowSignup(true)
                    }}
                  />
                ) : (
                  <SignupDialog
                    onClose={() => { }}
                    onSwitchToLogin={() => {
                      setShowSignup(false)
                      setShowLogin(true)
                    }}
                  />
                )}

                {/* Secure Login Indicator */}
                <div className="mt-6 flex items-center justify-center gap-2 text-sm text-gray-500">
                  <Lock className="w-4 h-4" />
                  <span>Secure Login</span>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    )
  }

  // Logged in view
  return (
    <div className='flex flex-col h-screen'>
      <ScrollArea className='h-full'>
        <TopMenu />

        <div className='relative flex flex-col items-center justify-center h-fit min-h-[calc(100vh-460px)] pt-[60px] select-none'>
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <h1 className='text-5xl font-bold mb-2 mt-8 text-center'>
              {t('home:title', 'Hello, Creative Forge!')}
            </h1>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <p className='text-xl text-gray-500 mb-8 text-center'>
              {t('home:subtitle', 'Ready to turn your ideas into art?')}
            </p>
          </motion.div>

          <ChatTextarea
            className='w-full max-w-3xl'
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

        <CanvasList />

        {/* Explore Section - matching Jaaz layout */}
        {templates.length > 0 && (
          <div className="flex flex-col px-10 mt-10 gap-4 select-none max-w-[1200px] mx-auto">
            <motion.span
              className="text-2xl font-bold"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
            >
              {t('home:explore', 'Explore')}
            </motion.span>

            <AnimatePresence>
              <div className="grid grid-cols-4 gap-4 w-full pb-10">
                {templates.map((template, index) => (
                  <motion.div
                    key={template.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.5, delay: index * 0.1 }}
                    className="border border-primary/20 rounded-xl cursor-pointer hover:border-primary/40 transition-all duration-300 hover:shadow-md hover:bg-primary/5 active:scale-99 relative group"
                    onClick={() => handleTemplateClick(template.id)}
                  >
                    <div className="p-3 flex flex-col gap-2">
                      {template.thumbnail ? (
                        <img
                          src={template.thumbnail}
                          alt={template.name}
                          className="w-full h-40 object-cover rounded-lg"
                        />
                      ) : (
                        <div className="w-full h-40 bg-gradient-to-br from-orange-500 to-red-500 rounded-lg flex items-center justify-center">
                          <Sparkles className="w-10 h-10 text-white/90" />
                        </div>
                      )}
                      <div className="flex flex-col">
                        <h3 className="text-lg font-bold">{template.name}</h3>
                        <p className="text-sm text-gray-500 line-clamp-2">
                          {template.description}
                        </p>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </AnimatePresence>
          </div>
        )}
      </ScrollArea>
    </div>
  )
}