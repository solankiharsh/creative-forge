import { useCanvas } from '@/contexts/canvas'
import { useState, useEffect } from 'react'
import type { ExcalidrawElement } from '@excalidraw/excalidraw/element/types'
import FrameControls from './FrameControls'

type FrameControlsOverlayProps = {
    canvasId: string
}

const FrameControlsOverlay = ({ canvasId }: FrameControlsOverlayProps) => {
    const { excalidrawAPI } = useCanvas()
    const [frames, setFrames] = useState<ExcalidrawElement[]>([])

    useEffect(() => {
        if (!excalidrawAPI) return

        const updateFrames = () => {
            const elements = excalidrawAPI.getSceneElements()
            const appState = excalidrawAPI.getAppState()

            // Find all frame elements
            const frameElements = elements.filter(
                (el) => el.type === 'frame' && !el.isDeleted
            )

            if (frameElements.length > 0) {
                console.log('🖼️ Detected frames:', frameElements.length)
            }

            setFrames(frameElements as ExcalidrawElement[])
        }

        // Update on canvas changes
        const unsubscribe = excalidrawAPI.onChange(() => {
            updateFrames()
        })

        // Initial update
        updateFrames()

        return () => {
            unsubscribe?.()
        }
    }, [excalidrawAPI])

    if (!excalidrawAPI) return null

    const appState = excalidrawAPI.getAppState()
    const { scrollX, scrollY, zoom } = appState

    return (
        <div className="absolute left-0 top-0 w-full h-full z-[100] pointer-events-none">
            {frames.map((frame) => {
                // Calculate screen position (matching CanvasPopbarWrapper pattern)
                const screenX = (scrollX + frame.x) * zoom.value
                const screenY = (scrollY + frame.y) * zoom.value
                const screenWidth = (frame.width || 0) * zoom.value
                const screenHeight = (frame.height || 0) * zoom.value

                return (
                    <div
                        key={frame.id}
                        className="absolute"
                        style={{
                            left: `${screenX}px`,
                            top: `${screenY}px`,
                            width: `${screenWidth}px`,
                            height: `${screenHeight}px`,
                            pointerEvents: 'none',
                        }}
                    >
                        <div className="relative w-full h-full" style={{ pointerEvents: 'auto' }}>
                            <FrameControls frame={frame} canvasId={canvasId} />
                        </div>
                    </div>
                )
            })}
        </div>
    )
}

export default FrameControlsOverlay

