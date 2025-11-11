import { createCanvas, listCanvases, ListCanvasesResponse, deleteCanvas } from '@/api/canvas'
import ChatTextarea from '@/components/chat/ChatTextarea'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useConfigs } from '@/contexts/configs'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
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
import { useMemo, useState, useEffect } from 'react'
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
  const queryClient = useQueryClient()
  const [activeWord, setActiveWord] = useState(0)
  const rotatingWords = ["intelligent", "multimodal", "unlimited", "privacy-first", "collaborative", "template-driven"]

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      setActiveWord((prev) => (prev === rotatingWords.length - 1 ? 0 : prev + 1))
    }, 2000)
    return () => clearTimeout(timeoutId)
  }, [activeWord, rotatingWords.length])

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

  // Handle gallery item delete
  const handleGalleryItemDelete = async (item: { canvasId?: string; id?: string | number }) => {
    if (!item.canvasId && !item.id) return

    const canvasId = item.canvasId || String(item.id)
    try {
      await deleteCanvas(canvasId)
      // Refetch canvases to update the gallery
      queryClient.invalidateQueries({ queryKey: ['canvases'] })
      toast.success(t('canvas:messages.canvasDeleted', 'Canvas deleted'))
    } catch (error) {
      toast.error(t('canvas:messages.failedToDelete', 'Failed to delete canvas'))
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
                <span className="italic text-4xl font-thin">AI-powered digital design agent</span>
                <br />
                <span className="relative inline-flex w-full justify-center overflow-hidden text-center">
                  &nbsp;
                  {rotatingWords.map((word, index) => (
                    <motion.span
                      key={index}
                      className="absolute font-semibold"
                      initial={{ opacity: 0, y: "-100" }}
                      transition={{ type: "spring", stiffness: 50 }}
                      animate={
                        activeWord === index
                          ? {
                            y: 0,
                            opacity: 1,
                          }
                          : {
                            y: activeWord > index ? -150 : 150,
                            opacity: 0,
                          }
                      }
                    >
                      {word}
                    </motion.span>
                  ))}
                </span>
              </h1>
            </motion.div>
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="relative z-10"
            >
              <p className='text-xl text-gray-500 mb-8 text-center bg-background/80 backdrop-blur-sm px-6 py-3 rounded-2xl'>
                Powerful multimodal generation. Unlimited creative canvas. Collaboration with real-time feedback.
                <br />
                Template creation for repeated image generations. Your intelligent creative partner.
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
              onDeleteItem={handleGalleryItemDelete}
            />
          </div>
        )}
      </div>
    </div>
  )
}