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
    topPos: { x: number; y: number } | null // Position above image for manipulation toolbar
    bottomPos: { x: number; y: number } | null // Position below image for edit button
    selectedImages: TCanvasAddImagesToChatEvent
    selectedElements: OrderedExcalidrawElement[]
    showAddToChat: boolean
    showMagicGenerate: boolean
    showImageManipulation: boolean
}

const CanvasPopbarContainer = ({
    topPos,
    bottomPos,
    selectedImages,
    selectedElements,
    showAddToChat,
    showMagicGenerate,
    showImageManipulation,
}: CanvasPopbarContainerProps) => {
    return (
        <>
            {/* Manipulation Toolbar - Above Image */}
            {topPos && showImageManipulation && (
                <motion.div
                    initial={{ opacity: 0, y: -3 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -3 }}
                    transition={{ duration: 0.2, ease: 'easeInOut' }}
                    className="absolute z-20 flex items-center gap-1 -translate-x-1/2"
                    style={{
                        left: `${topPos.x}px`,
                        top: `${topPos.y - 5}px`,
                    }}
                >
                    <div className="flex items-center gap-1 bg-primary-foreground/75 backdrop-blur-lg rounded-lg p-1 shadow-[0_5px_10px_rgba(0,0,0,0.08)] border border-primary/10 pointer-events-auto">
                        <ImageManipulationToolbar selectedImages={selectedImages} />
                    </div>
                </motion.div>
            )}

            {/* Edit Button / Magic Generate - Below Image (only for multiple images or magic generate) */}
            {bottomPos && (showMagicGenerate || (showAddToChat && selectedImages.length > 1)) && (
                <motion.div
                    initial={{ opacity: 0, y: -3 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -3 }}
                    transition={{ duration: 0.2, ease: 'easeInOut' }}
                    className="absolute z-20 flex items-center gap-1 -translate-x-1/2"
                    style={{
                        left: `${bottomPos.x}px`,
                        top: `${bottomPos.y + 5}px`,
                    }}
                >
                    <div className="flex items-center gap-1 bg-primary-foreground/75 backdrop-blur-lg rounded-lg p-1 shadow-[0_5px_10px_rgba(0,0,0,0.08)] border border-primary/10 pointer-events-auto">
                        {showAddToChat && selectedImages.length > 1 && (
                            <CanvasPopbar selectedImages={selectedImages} position={bottomPos} />
                        )}
                        {showMagicGenerate && (
                            <CanvasMagicGenerator
                                selectedImages={selectedImages}
                                selectedElements={selectedElements}
                            />
                        )}
                    </div>
                </motion.div>
            )}
        </>
    )
}

export default memo(CanvasPopbarContainer)