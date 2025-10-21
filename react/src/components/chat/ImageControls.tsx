import React from 'react'
import { Button } from '@/components/ui/button'
import {
    Wand2,
    Maximize2,
    Expand,
    Share2,
    Download,
    ZoomIn,
    ZoomOut,
    RotateCcw,
} from 'lucide-react'

interface ImageControlsProps {
    onRemoveBg?: () => void
    onUpscale?: () => void
    onExpand?: () => void
    onShare?: () => void
    onExport?: () => void
    onZoomIn?: () => void
    onZoomOut?: () => void
    onReset?: () => void
    className?: string
}

const ImageControls: React.FC<ImageControlsProps> = ({
    onRemoveBg,
    onUpscale,
    onExpand,
    onShare,
    onExport,
    onZoomIn,
    onZoomOut,
    onReset,
    className = '',
}) => {
    return (
        <div className={`flex items-center gap-2 ${className}`}>
            {/* Share and Export buttons (left side) */}
            <div className="flex items-center gap-1">
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onShare}
                    className="h-8 w-8 p-0"
                    title="Share"
                >
                    <Share2 className="h-4 w-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onExport}
                    className="h-8 w-8 p-0"
                    title="Export"
                >
                    <Download className="h-4 w-4" />
                </Button>
            </div>

            {/* Zoom controls (center) */}
            <div className="flex items-center gap-1">
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onZoomOut}
                    className="h-8 w-8 p-0"
                    title="Zoom Out"
                >
                    <ZoomOut className="h-4 w-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onReset}
                    className="h-8 w-8 p-0"
                    title="Reset"
                >
                    <RotateCcw className="h-4 w-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onZoomIn}
                    className="h-8 w-8 p-0"
                    title="Zoom In"
                >
                    <ZoomIn className="h-4 w-4" />
                </Button>
            </div>

            {/* Image manipulation controls (right side) */}
            <div className="flex items-center gap-1">
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onRemoveBg}
                    className="h-8 w-8 p-0"
                    title="Remove Background"
                >
                    <Wand2 className="h-4 w-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onUpscale}
                    className="h-8 w-8 p-0"
                    title="Upscale"
                >
                    <Maximize2 className="h-4 w-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onExpand}
                    className="h-8 w-8 p-0"
                    title="Expand"
                >
                    <Expand className="h-4 w-4" />
                </Button>
            </div>
        </div>
    )
}

export default ImageControls
