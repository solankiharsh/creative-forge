import { useCanvas } from '@/contexts/canvas'
import { TCanvasAddImagesToChatEvent } from '@/lib/event'
import { motion } from 'framer-motion'
import { memo } from 'react'
import type { ExcalidrawElement } from '@excalidraw/excalidraw/element/types'
import CanvasMagicGenerator from './CanvasMagicGenerator'
import CanvasPopbar from './CanvasPopbar'
import ImageManipulationToolbar from './ImageManipulationToolbar'

// Alias: Excalidraw does not export OrderedExcalidrawElement,
// so we define it ourselves.
type OrderedExcalidrawElement = ExcalidrawElement

type CanvasPopbarContainerProps = {
    pos: { x: number; y: number }
    selectedImages: TCanvasAddImagesToChatEvent
    selectedElements: OrderedExcalidrawElement[]
    showAddToChat: boolean
    showMagicGenerate: boolean
    showImageManipulation: boolean
}

const CanvasPopbarContainer = ({
    pos,
    selectedImages,
    selectedElements,
    showAddToChat,
    showMagicGenerate,
    showImageManipulation,
}: CanvasPopbarContainerProps) => {
    return (
        <motion.div
            initial={{ opacity: 0, y: -3 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -3 }}
            transition={{ duration: 0.2, ease: 'easeInOut' }}
            className="absolute z-20 flex items-center gap-1 -translate-x-1/2"
            style={{
                left: `${pos.x}px`,
                top: `${pos.y + 5}px`,
            }}
        >
            <div className="flex items-center gap-1 bg-primary-foreground/75 backdrop-blur-lg rounded-lg p-1 shadow-[0_5px_10px_rgba(0,0,0,0.08)] border border-primary/10 pointer-events-auto">
                {showImageManipulation && (
                    <ImageManipulationToolbar selectedImages={selectedImages} />
                )}
                {showAddToChat && (
                    <CanvasPopbar selectedImages={selectedImages} />
                )}
                {showMagicGenerate && (
                    <CanvasMagicGenerator
                        selectedImages={selectedImages}
                        selectedElements={selectedElements}
                    />
                )}
            </div>
        </motion.div>
    )
}

export default memo(CanvasPopbarContainer)