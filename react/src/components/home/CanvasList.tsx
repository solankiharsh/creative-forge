import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { listCanvases, createCanvas, ListCanvasesResponse } from '@/api/canvas'
import { useNavigate } from '@tanstack/react-router'
import { motion, AnimatePresence } from 'motion/react'
import { memo } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Plus } from 'lucide-react'
import { nanoid } from 'nanoid'
import { DEFAULT_SYSTEM_PROMPT } from '@/constants'

const CanvasList: React.FC = () => {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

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
      <div className="flex items-center justify-between">
        <motion.span
          className="text-lg font-semibold text-white"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          {t('home:allProjects')}
        </motion.span>
        <Button
          onClick={handleNewProject}
          className="flex items-center gap-2 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white border-0"
          size="sm"
        >
          <Plus className="size-3" />
          New
        </Button>
      </div>

      <AnimatePresence>
        <div className="flex flex-col gap-3 w-full">
          {canvases?.slice(0, 10).map((canvas, index) => (
            <motion.div
              key={canvas.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3, delay: index * 0.05 }}
              className="bg-slate-700/30 hover:bg-slate-700/50 rounded-lg p-3 cursor-pointer transition-all duration-200 border border-slate-600/30 hover:border-slate-500/50"
              onClick={() => handleCanvasClick(canvas.id)}
            >
              <div className="flex items-center gap-3">
                {canvas.thumbnail ? (
                  <img
                    src={canvas.thumbnail}
                    alt={canvas.name}
                    className="w-8 h-8 rounded object-cover flex-shrink-0"
                  />
                ) : (
                  <div className="w-8 h-8 rounded bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
                    <span className="text-white text-xs font-semibold">
                      {canvas.name.charAt(0).toUpperCase()}
                    </span>
                  </div>
                )}
                <div className="flex-1 min-w-0">
                  <h3 className="text-sm font-medium text-white truncate">
                    {canvas.name || t('home:newCanvas')}
                  </h3>
                  <p className="text-xs text-slate-400 truncate">
                    {new Date(canvas.created_at).toLocaleDateString()}
                  </p>
                </div>
              </div>
            </motion.div>
          ))}

          {(!canvases || canvases.length === 0) && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-8"
            >
              <p className="text-slate-400 text-sm mb-3">{t('home:noCanvases')}</p>
              <Button
                onClick={handleNewProject}
                variant="outline"
                size="sm"
                className="border-slate-600 text-slate-300 hover:bg-slate-700 hover:text-white"
              >
                <Plus className="w-4 h-4 mr-2" />
                Create First Project
              </Button>
            </motion.div>
          )}
        </div>
      </AnimatePresence>
    </div>
  )
}

export default memo(CanvasList)
