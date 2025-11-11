import { ListCanvasesResponse, deleteCanvas } from '@/api/canvas'
import { motion } from 'motion/react'
import { Pen, ImageIcon, Calendar, Trash2 } from 'lucide-react'
import VideoThumbnailSimple from '../ui/video-thumbnail-simple'
import { formatDate } from '@/utils/formatDate'
import { Button } from '@/components/ui/button'
import { useState } from 'react'
import { toast } from 'sonner'
import { useTranslation } from 'react-i18next'

type CanvasPreviewProps = {
    canvas: ListCanvasesResponse
    index: number
    handleCanvasClick: () => void
    handleDeleteCanvas: () => void
}

const CanvasPreview: React.FC<CanvasPreviewProps> = ({
    canvas,
    index,
    handleCanvasClick,
    handleDeleteCanvas
}) => {
    const { t } = useTranslation()
    const [isDeleting, setIsDeleting] = useState(false)

    const handleDelete = async (e: React.MouseEvent) => {
        e.stopPropagation()
        if (!confirm('Are you sure you want to delete this canvas?')) return

        setIsDeleting(true)
        try {
            await deleteCanvas(canvas.id)
            handleDeleteCanvas()
            toast.success(t('canvas:messages.canvasDeleted', 'Canvas deleted'))
        } catch (error) {
            toast.error(t('canvas:messages.failedToDelete', 'Failed to delete canvas'))
        } finally {
            setIsDeleting(false)
        }
    }

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.5, delay: index * 0.1 }}
            className="border border-primary/20 rounded-xl cursor-pointer hover:border-primary/40 transition-all duration-300 hover:shadow-md hover:bg-primary/5 active:scale-99 relative group"
        >
            <Button
                variant="secondary"
                size="icon"
                className="absolute top-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity duration-300 z-10"
                onClick={handleDelete}
                disabled={isDeleting}
            >
                <Trash2 className="w-4 h-4" />
            </Button>

            <div
                className="p-3 flex flex-col gap-2"
                onClick={handleCanvasClick}
            >
                {canvas.thumbnail ? (
                    // Check if thumbnail is a video (check both filename and URL patterns)
                    (() => {
                        const isVideo = canvas.thumbnail.includes('.mp4') || canvas.thumbnail.includes('.webm') || canvas.thumbnail.includes('.ogg') ||
                            canvas.thumbnail.includes('video') || canvas.thumbnail.includes('vi_')
                        console.log('🎥 CanvasPreview - Thumbnail URL:', canvas.thumbnail, 'Is video:', isVideo)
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
                    <div className="w-full h-40 bg-primary/10 rounded-lg flex items-center justify-center">
                        <ImageIcon className="w-10 h-10 opacity-10" />
                    </div>
                )}
                <div className="flex flex-col">
                    <h3 className="text-lg font-bold">{canvas.name}</h3>
                    <p className="text-sm text-gray-500">{formatDate(canvas.created_at)}</p>
                </div>
            </div>
        </motion.div>
    )
}

export default CanvasPreview
