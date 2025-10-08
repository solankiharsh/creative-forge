import { ListCanvasesResponse } from '@/api/canvas'
import { useNavigate } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { Pen, ImageIcon, Calendar, ArrowRight } from 'lucide-react'
import { formatDate } from '@/utils/formatDate'

type CanvasPreviewProps = {
    canvas: ListCanvasesResponse
    index: number
}

const CanvasPreview: React.FC<CanvasPreviewProps> = ({ canvas, index }) => {
    const navigate = useNavigate()

    const handleCanvasClick = () => {
        navigate({
            to: '/canvas/$id',
            params: { id: canvas.id },
        })
    }

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: index * 0.05 }}
            className="group bg-white rounded-xl border border-slate-200 hover:border-slate-300 transition-all duration-300 hover:shadow-lg cursor-pointer overflow-hidden"
            onClick={handleCanvasClick}
        >
            {/* Thumbnail */}
            <div className="relative h-32 bg-gradient-to-br from-slate-50 to-slate-100">
                {canvas.thumbnail ? (
                    <img
                        src={canvas.thumbnail}
                        alt={canvas.name}
                        className="w-full h-full object-cover"
                    />
                ) : (
                    <div className="w-full h-full flex items-center justify-center">
                        <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-green-500 to-teal-600 flex items-center justify-center">
                            <Pen className="w-6 h-6 text-white" />
                        </div>
                    </div>
                )}

                {/* Hover overlay */}
                <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-all duration-300 flex items-center justify-center">
                    <div className="opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                        <div className="w-8 h-8 rounded-full bg-white/90 flex items-center justify-center">
                            <ArrowRight className="w-4 h-4 text-slate-700" />
                        </div>
                    </div>
                </div>
            </div>

            {/* Content */}
            <div className="p-4">
                <div className="flex items-start justify-between mb-2">
                    <h3 className="font-semibold text-slate-900 text-sm truncate flex-1">
                        {canvas.name}
                    </h3>
                </div>

                <div className="flex items-center gap-2 text-xs text-slate-500">
                    <Calendar className="w-3 h-3" />
                    <span>{formatDate(canvas.created_at)}</span>
                </div>
            </div>
        </motion.div>
    )
}

export default CanvasPreview
