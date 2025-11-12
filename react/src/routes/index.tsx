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
    console.log('📊 Gallery Debug - Total canvases:', canvases?.length || 0)
    console.log('📊 Gallery Debug - BASE_API_URL:', BASE_API_URL)

    if (!canvases) return []

    const regularCanvases = canvases.filter(canvas => {
      const hasTemplateMetadata = canvas.metadata?.template_id
      const hasTemplateIdPattern = canvas.id.startsWith('template_')
      const hasThumbnail = !!canvas.thumbnail

      console.log('📊 Canvas:', canvas.id, {
        hasTemplateMetadata,
        hasTemplateIdPattern,
        hasThumbnail,
        thumbnail: canvas.thumbnail?.substring(0, 50)
      })

      return !hasTemplateMetadata && !hasTemplateIdPattern && hasThumbnail
    })

    console.log('📊 Gallery Debug - Regular canvases after filter:', regularCanvases.length)

    // Map canvases to gallery items - all items will be displayed in horizontal scroll
    return regularCanvases
      .map((canvas) => {
        // Construct thumbnail URL - handle HTTPS pages and relative URLs
        if (!canvas.thumbnail) {
          return null
        }

        let thumbnailUrl = canvas.thumbnail

        // If already a full HTTPS URL, verify it's a valid Supabase URL
        if (thumbnailUrl.startsWith('https://')) {
          // Check if it's a Supabase URL that might have wrong bucket name
          // Supabase URLs format: https://{project}.supabase.co/storage/v1/object/public/{bucket}/{path}
          const supabaseUrlMatch = thumbnailUrl.match(/https:\/\/([^.]+)\.supabase\.co\/storage\/v1\/object\/public\/([^/]+)\/(.+)/)
          if (supabaseUrlMatch) {
            const [, project, bucket, path] = supabaseUrlMatch
            console.log('📊 Supabase URL detected:', { project, bucket, path: path.substring(0, 100) })

            // Check if path contains literal {filename} placeholder - this is an error
            if (path.includes('{filename}')) {
              console.error('❌ ERROR: Supabase URL path contains literal {filename} placeholder:', path)
              // Skip this canvas - invalid URL
              return null
            }

            // Check if bucket might be wrong - try 'creative-forge-images' if it's 'images'
            // Based on template_router.py, the correct bucket is 'creative-forge-images'
            if (bucket === 'images' && path.startsWith('canvases/')) {
              // Try the correct bucket name
              const correctedUrl = `https://${project}.supabase.co/storage/v1/object/public/creative-forge-images/${path}`
              console.log('🔄 Correcting bucket name from "images" to "creative-forge-images"')
              console.log('   Original:', thumbnailUrl.substring(0, 100))
              console.log('   Corrected:', correctedUrl.substring(0, 100))
              thumbnailUrl = correctedUrl
            }
          }
        }
        // If it's a localhost HTTP URL and we're on HTTPS, convert to relative URL
        else if (thumbnailUrl.startsWith('http://localhost') || thumbnailUrl.startsWith('http://127.0.0.1')) {
          // Extract the path part (e.g., /api/file/...)
          const urlMatch = thumbnailUrl.match(/\/api\/file\/[^?]+/)
          if (urlMatch) {
            thumbnailUrl = urlMatch[0]
          } else {
            // Fallback: use relative URL from BASE_API_URL if available
            thumbnailUrl = BASE_API_URL ? `${BASE_API_URL}${canvas.thumbnail}` : canvas.thumbnail
          }
        }
        // If it's a relative URL (starts with /), use as-is (works with HTTPS)
        else if (thumbnailUrl.startsWith('/')) {
          // Relative URL is fine - use as-is
        }
        // Otherwise, prepend BASE_API_URL if available, or use as relative
        else {
          thumbnailUrl = BASE_API_URL && !BASE_API_URL.includes('localhost')
            ? `${BASE_API_URL}${canvas.thumbnail}`
            : `/${canvas.thumbnail.replace(/^\//, '')}` // Ensure it starts with /
        }

        // Check if URL contains literal {filename} placeholder - this is an error
        if (thumbnailUrl.includes('{filename}')) {
          console.error('❌ ERROR: Thumbnail URL contains literal {filename} placeholder:', thumbnailUrl)
          // Skip this canvas - invalid URL
          return null
        }

        // Log the full URL for debugging (truncated for long URLs)
        const urlPreview = thumbnailUrl.length > 150 ? thumbnailUrl.substring(0, 150) + '...' : thumbnailUrl
        console.log('📊 Gallery Debug - Final thumbnail URL:', {
          canvasId: canvas.id,
          canvasName: canvas.name,
          originalThumbnail: canvas.thumbnail?.substring(0, 150),
          finalUrl: urlPreview,
          isHttps: thumbnailUrl.startsWith('https://'),
          isRelative: thumbnailUrl.startsWith('/'),
          urlLength: thumbnailUrl.length,
        })

        // Test URL format - check if it's a valid Supabase URL structure
        if (thumbnailUrl.startsWith('https://') && thumbnailUrl.includes('supabase.co')) {
          const testMatch = thumbnailUrl.match(/https:\/\/([^.]+)\.supabase\.co\/storage\/v1\/object\/public\/([^/]+)\/(.+)/)
          if (testMatch) {
            const [, testProject, testBucket, testPath] = testMatch
            console.log('✅ URL Structure Valid:', {
              project: testProject,
              bucket: testBucket,
              path: testPath.substring(0, 80),
              pathLength: testPath.length,
            })
          } else {
            console.warn('⚠️ URL Structure Invalid - does not match Supabase pattern')
          }
        }

        return {
          id: canvas.id,
          title: canvas.name || 'Untitled',
          desc: formatDate(canvas.created_at),
          url: thumbnailUrl,
          span: "", // Not used in horizontal layout
          canvasId: canvas.id,
        }
      })
      .filter((item): item is NonNullable<typeof item> => item !== null) // Remove null entries with proper type guard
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