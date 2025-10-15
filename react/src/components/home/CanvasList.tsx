import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { listCanvases, createCanvas, ListCanvasesResponse } from '@/api/canvas'
import { useNavigate } from '@tanstack/react-router'
import { motion, AnimatePresence } from 'motion/react'
import { memo, useState, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Plus, ArrowRight, Pen, ChevronRight } from 'lucide-react'
import { nanoid } from 'nanoid'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'
import CanvasPreview from './CanvasPreview'

const CanvasList: React.FC = () => {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showAll, setShowAll] = useState(false)

  const { data: canvases, refetch } = useQuery<ListCanvasesResponse[]>({
    queryKey: ['canvases'],
    queryFn: listCanvases,
  })

  const { mutate: createCanvasMutation } = useMutation({
    mutationFn: createCanvas,
    onSuccess: (data, variables) => {
      navigate({
        to: '/canvas/$id',
        params: { id: data.id },
        search: {
          sessionId: variables.session_id,
        },
      })
    },
  })

  // Filter out template-created canvases
  const regularCanvases = useMemo(() => {
    if (!canvases) return []
    return canvases.filter(canvas => {
      // Exclude canvases that were created from templates
      // Check both metadata and canvas ID pattern (for backwards compatibility)
      const hasTemplateMetadata = canvas.metadata?.template_id
      const hasTemplateIdPattern = canvas.id.startsWith('template_')
      
      return !hasTemplateMetadata && !hasTemplateIdPattern
    })
  }, [canvases])

  // Show limited or all canvases based on state
  const displayedCanvases = showAll ? regularCanvases : regularCanvases.slice(0, 6)
  const hasMore = regularCanvases.length > 6

  const handleCanvasClick = (canvasId: string) => {
    navigate({
      to: '/canvas/$id',
      params: { id: canvasId },
    })
  }

  const handleNewProject = () => {
    const newSessionId = nanoid()
    createCanvasMutation({
      name: t('home:newCanvas'),
      canvas_id: nanoid(),
      messages: [],
      session_id: newSessionId,
      text_model: {
        provider: 'openai',
        model: 'gpt-4o',
        url: ''
      },
      tool_list: [
        { provider: 'builtin', id: 'search' },
        { provider: 'builtin', id: 'image_generation' }
      ],
      system_prompt: localStorage.getItem('system_prompt') || DEFAULT_SYSTEM_PROMPT,
    })
  }

  return (
    <div className="flex flex-col gap-4 select-none">
      <AnimatePresence>
        {regularCanvases.length > 0 ? (
          <>
            <div className={`grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 ${showAll ? 'max-h-[600px] overflow-y-auto pr-2' : ''}`}>
              {displayedCanvases.map((canvas, index) => (
                <CanvasPreview
                  key={canvas.id}
                  canvas={canvas}
                  index={index}
                />
              ))}
            </div>

            {/* View All / Show Less Button */}
            {hasMore && (
              <div className="flex justify-center mt-2">
                <Button
                  variant="outline"
                  onClick={() => setShowAll(!showAll)}
                  className="group"
                >
                  {showAll ? 'Show Less' : `View All ${regularCanvases.length} Projects`}
                  <ChevronRight className={`w-4 h-4 ml-2 transition-transform ${showAll ? 'rotate-90' : 'group-hover:translate-x-1'}`} />
                </Button>
              </div>
            )}
          </>
        ) : (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-12"
          >
            <div className="w-20 h-20 mx-auto mb-6 rounded-full bg-gradient-to-br from-green-100 to-teal-100 flex items-center justify-center">
              <Pen className="w-10 h-10 text-green-600" />
            </div>
            <h3 className="text-lg font-semibold text-slate-900 mb-2">No projects yet</h3>
            <p className="text-slate-600 text-sm mb-6">Start creating your first creative canvas</p>
            <Button
              onClick={handleNewProject}
              className="bg-gradient-to-r from-green-600 to-teal-600 hover:from-green-700 hover:to-teal-700 text-white"
            >
              <Plus className="w-4 h-4 mr-2" />
              Create First Project
            </Button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export default memo(CanvasList)
