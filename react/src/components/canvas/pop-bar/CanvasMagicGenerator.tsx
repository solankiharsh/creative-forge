import { Button } from '@/components/ui/button'
import { Hotkey } from '@/components/ui/hotkey'
import { useCanvas } from '@/contexts/canvas'
import { eventBus, TCanvasAddImagesToChatEvent } from '@/lib/event'
import { useKeyPress } from 'ahooks'
import { motion } from 'motion/react'
import { memo } from 'react'
import { useTranslation } from 'react-i18next'
import { exportToCanvas } from "@excalidraw/excalidraw";
import type { ExcalidrawElement } from "@excalidraw/excalidraw/types/element/types"
import { toast } from 'sonner'

type CanvasMagicGeneratorProps = {
    selectedImages: TCanvasAddImagesToChatEvent
    selectedElements: ExcalidrawElement[]
}

const CanvasMagicGenerator = ({ selectedImages, selectedElements }: CanvasMagicGeneratorProps) => {
    const { t } = useTranslation()
    const { excalidrawAPI } = useCanvas()

    const handleMagicGenerate = async () => {
        if (!excalidrawAPI) return;

        // Get selected element IDs from Excalidraw
        const appState = excalidrawAPI.getAppState();
        const selectedIds = appState.selectedElementIds;
        if (Object.keys(selectedIds).length === 0) {
            console.log('No elements selected');
            return;
        }

        const files = excalidrawAPI.getFiles();

        // Use official SDK to export canvas
        const canvas = await exportToCanvas({
            elements: selectedElements,
            appState: {
                ...appState,
                selectedElementIds: selectedIds,
            },
            files,
            maxWidthOrHeight: 2048,
        });

        // Convert to base64
        const base64 = canvas.toDataURL('image/png', 0.8);

        // Send magic generation event
        eventBus.emit('Canvas::MagicGenerate', {
            fileId: `magic-${Date.now()}`,
            base64: base64,
            width: canvas.width,
            height: canvas.height,
            timestamp: new Date().toISOString(),
        });

        // Clear selection state
        excalidrawAPI?.updateScene({
            appState: { selectedElementIds: {} },
        })
    }

    useKeyPress(['meta.b', 'ctrl.b'], handleMagicGenerate)

    return (
        <Button variant="ghost" size="sm" onClick={handleMagicGenerate}>
            {t('canvas:popbar.magicGenerate')} <Hotkey keys={['⌘', 'B']} />
        </Button>
    )
}

export default memo(CanvasMagicGenerator)
