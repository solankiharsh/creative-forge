import { deleteCanvas, ListCanvasesResponse } from '@/api/canvas'
import { ImageIcon, Trash2 } from 'lucide-react'
import VideoThumbnailSimple from '../ui/video-thumbnail-simple'
import { motion } from 'motion/react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { Button } from '../ui/button'
import { formatDate } from '@/utils/formatDate'
import CanvasDeleteDialog from './CanvasDeleteDialog'

type CanvasCardProps = {
  index: number
  canvas: ListCanvasesResponse
  handleCanvasClick: (id: string) => void
  handleDeleteCanvas: () => void
}

const CanvasCard: React.FC<CanvasCardProps> = ({
  index,
  canvas,
  handleCanvasClick,
  handleDeleteCanvas,
}) => {
  const { t } = useTranslation()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const handleDelete = async () => {
    try {
      await deleteCanvas(canvas.id)
      handleDeleteCanvas()
      toast.success(t('canvas:messages.canvasDeleted'))
    } catch (error) {
      toast.error(t('canvas:messages.failedToDelete'))
    }
    setShowDeleteDialog(false)
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5, delay: index * 0.1 }}
      className="bg-slate-700/50 backdrop-blur-sm border border-slate-600/30 rounded-xl cursor-pointer hover:border-slate-500/50 transition-all duration-300 hover:shadow-xl hover:bg-slate-600/30 active:scale-99 relative group"
    >
      <CanvasDeleteDialog
        show={showDeleteDialog}
        setShow={setShowDeleteDialog}
        handleDeleteCanvas={handleDelete}
      >
        <Button
          variant="secondary"
          size="icon"
          className="absolute top-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity duration-300 bg-red-500/20 hover:bg-red-500/30 text-red-400 border-red-500/30"
        >
          <Trash2 className="w-4 h-4" />
        </Button>
      </CanvasDeleteDialog>

      <div
        className="p-3 flex flex-col gap-2"
        onClick={() => handleCanvasClick(canvas.id)}
      >
        {canvas.thumbnail ? (
          // Check if thumbnail is a video (check both filename and URL patterns)
          (() => {
            const isVideo = canvas.thumbnail.includes('.mp4') || canvas.thumbnail.includes('.webm') || canvas.thumbnail.includes('.ogg') ||
              canvas.thumbnail.includes('video') || canvas.thumbnail.includes('vi_')
            console.log('🎥 CanvasCard - Thumbnail URL:', canvas.thumbnail, 'Is video:', isVideo)
            return isVideo
          })() ? (
            <VideoThumbnailSimple
              src={canvas.thumbnail}
              alt={canvas.name}
              className="w-full h-40 object-cover rounded-lg"
            />
          ) : (
            <img
              src={canvas.thumbnail}
              alt={canvas.name}
              className="w-full h-40 object-cover rounded-lg"
            />
          )
        ) : (
          <div className="w-full h-40 bg-slate-600/30 rounded-lg flex items-center justify-center">
            <ImageIcon className="w-10 h-10 text-slate-400" />
          </div>
        )}
        <div className="flex flex-col">
          <h3 className="text-lg font-bold text-white">{canvas.name}</h3>
          <p className="text-sm text-gray-400">{formatDate(canvas.created_at)}</p>
        </div>
      </div>
    </motion.div>
  )
}

export default CanvasCard
