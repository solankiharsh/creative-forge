import { createCanvas, listCanvases, ListCanvasesResponse } from '@/api/canvas'
import ChatTextarea from '@/components/chat/ChatTextarea'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useConfigs } from '@/contexts/configs'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'
import { useMutation, useQuery } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { nanoid } from 'nanoid'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { MiniNavbar } from '@/components/ui/mini-navbar'
import { useAuth } from '@/contexts/AuthContext'
import { logger } from '@/lib/logger'
import { SignInPage } from '@/components/ui/sign-in-flow-1'
import { GLSLHills } from '@/components/ui/glsl-hills'
import InteractiveImageBentoGallery from '@/components/ui/bento-gallery'
import { useMemo } from 'react'
import { BASE_API_URL } from '@/constants'
import { formatDate } from '@/utils/formatDate'

export const Route = createFileRoute('/')({
  component: Home,
})

function Home() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const { setInitCanvas } = useConfigs()
  const { user, loading: authLoading } = useAuth()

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

  // Fetch canvases for the bento gallery
  const { data: canvases = [] } = useQuery<ListCanvasesResponse[]>({
    queryKey: ['canvases'],
    queryFn: listCanvases,
    enabled: !!user && !authLoading,
  })

  // Filter out template-created canvases and prepare images for gallery
  const galleryItems = useMemo(() => {
    if (!canvases) return []

    const regularCanvases = canvases.filter(canvas => {
      const hasTemplateMetadata = canvas.metadata?.template_id
      const hasTemplateIdPattern = canvas.id.startsWith('template_')
      return !hasTemplateMetadata && !hasTemplateIdPattern && canvas.thumbnail
    })

    // Map canvases to gallery items - all items will be displayed in horizontal scroll
    return regularCanvases.map((canvas) => {
      const thumbnailUrl = canvas.thumbnail?.startsWith('http')
        ? canvas.thumbnail
        : `${BASE_API_URL}${canvas.thumbnail}`

      return {
        id: canvas.id,
        title: canvas.name || 'Untitled',
        desc: formatDate(canvas.created_at),
        url: thumbnailUrl,
        span: "", // Not used in horizontal layout
        canvasId: canvas.id,
      }
    })
  }, [canvases])

  // Handle gallery item click - navigate to canvas
  const handleGalleryItemClick = (item: { canvasId?: string }) => {
    if (item.canvasId) {
      navigate({ to: '/canvas/$id', params: { id: item.canvasId } })
    }
  }


  // Show landing page with sign-in flow if not logged in
  if (!authLoading && !user) {
    return <SignInPage />
  }

  // Logged in view
  return (
    <div className='flex flex-col h-screen relative overflow-hidden'>
      {/* GLSL Hills Background - Fixed behind everything */}
      <div className='fixed inset-0 z-0 pointer-events-none'>
        <GLSLHills width="100vw" height="100vh" speed={0.3} />
      </div>

      {/* Gradient overlay for better text readability */}
      <div className='fixed inset-0 z-[1] bg-gradient-to-b from-background/60 via-background/40 to-background/80 pointer-events-none' />

      <div className='relative z-10 flex flex-col h-full overflow-y-auto'>
        <MiniNavbar />

        {/* Hero Section - Centered vertically */}
        <div className='relative w-full flex flex-col items-center justify-center min-h-screen select-none'>
          <div className='flex flex-col items-center w-full'>
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="relative z-10"
            >
              <h1 className='text-5xl font-bold mb-2 mt-8 text-center bg-background/80 backdrop-blur-sm px-6 py-3 rounded-2xl'>
                <span className="italic text-4xl font-thin">AI-powered digital experiences</span>
                <br />
                <span className="font-semibold">that convert quickly</span>
              </h1>
            </motion.div>
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="relative z-10"
            >
              <p className='text-xl text-gray-500 mb-8 text-center bg-background/80 backdrop-blur-sm px-6 py-3 rounded-2xl'>
                Create content fast. Personalize with ease. Test, analyze, and repeat. Then scale it all with AI.
              </p>
            </motion.div>

            {/* Chatbox - Centered in viewport */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className="relative z-10 w-full max-w-3xl"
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
          </div>
        </div>

        {/* Bento Gallery Section - 3/4th visible to prompt scrolling */}
        {galleryItems.length > 0 && (
          <div className='relative z-10 w-full -mt-[25vh] pb-20'>
            <InteractiveImageBentoGallery
              imageItems={galleryItems}
              title="Curated Moments"
              description="A collection of your creative projects. Drag to explore, click to expand."
              onItemClick={handleGalleryItemClick}
            />
          </div>
        )}
      </div>
    </div>
  )
}