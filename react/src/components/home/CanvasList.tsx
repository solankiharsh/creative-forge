import { useQuery } from '@tanstack/react-query'
import { listCanvases, ListCanvasesResponse } from '@/api/canvas'
import { useNavigate, useLocation } from '@tanstack/react-router'
import { motion, AnimatePresence } from 'motion/react'
import { memo, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import CanvasPreview from './CanvasPreview'

const CanvasList: React.FC = () => {
  const { t } = useTranslation()
  const location = useLocation()
  const isHomePage = location.pathname === '/'

  const { data: canvases, refetch } = useQuery<ListCanvasesResponse[]>({
    queryKey: ['canvases'],
    queryFn: listCanvases,
    enabled: isHomePage,
    refetchOnMount: 'always',
  })

  const navigate = useNavigate()
  const handleCanvasClick = (id: string) => {
    navigate({ to: '/canvas/$id', params: { id } })
  }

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

  return (
    <div className="flex flex-col px-10 mt-10 gap-4 select-none max-w-[1200px] mx-auto">
      {regularCanvases && regularCanvases.length > 0 && (
        <motion.span
          className="text-2xl font-bold"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          {t('home:allProjects', 'All Projects')}
        </motion.span>
      )}

      <AnimatePresence>
        <div className="grid grid-cols-4 gap-4 w-full pb-10">
          {regularCanvases?.map((canvas, index) => (
            <CanvasPreview
              key={canvas.id}
              canvas={canvas}
              index={index}
              handleCanvasClick={() => handleCanvasClick(canvas.id)}
              handleDeleteCanvas={() => refetch()}
            />
          ))}
        </div>
      </AnimatePresence>
    </div>
  )
}

export default memo(CanvasList)
