import { Button } from '@/components/ui/button'
import { useCanvas } from '@/contexts/canvas'
import { TCanvasAddImagesToChatEvent } from '@/lib/event'
import { motion } from 'motion/react'
import { memo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
    Eraser,
    Maximize2,
    Expand,
    Loader2
} from 'lucide-react'
import { toast } from 'sonner'
import { imageManipulationService } from '@/services/imageManipulationService'

type ImageManipulationToolbarProps = {
    selectedImages: TCanvasAddImagesToChatEvent
}

type ManipulationType = 'remove-bg' | 'upscale' | 'expand'

const ImageManipulationToolbar = ({ selectedImages }: ImageManipulationToolbarProps) => {
    const { t } = useTranslation()
    const { excalidrawAPI } = useCanvas()
    const [loading, setLoading] = useState<ManipulationType | null>(null)

    const updateCanvasWithProcessedImage = async (resultUrl: string, originalImage: any) => {
        if (!excalidrawAPI) return

        try {
            // Get current elements and files
            const currentElements = excalidrawAPI.getSceneElements()
            const currentFiles = excalidrawAPI.getFiles()

            // Find the selected image element
            console.log('Looking for element with fileId:', originalImage.fileId)
            console.log('Available image elements:', currentElements.filter(el => el.type === 'image').map(el => ({ id: el.id, fileId: el.fileId })))

            const selectedElement = currentElements.find(
                (element) => element.type === 'image' && element.fileId === originalImage.fileId
            )

            if (!selectedElement) {
                console.error('Selected image element not found')
                console.error('Available elements:', currentElements.filter(el => el.type === 'image'))
                return
            }

            console.log('Found selected element:', selectedElement)

            // Download the processed image
            console.log('Downloading processed image from:', resultUrl)
            const response = await fetch(resultUrl)
            console.log('Download response status:', response.status)
            const blob = await response.blob()
            console.log('Downloaded blob size:', blob.size, 'type:', blob.type)

            // Normalize to PNG data URL so Excalidraw renders it reliably
            const toPngDataUrl = (inputBlob: Blob): Promise<string> => {
                return new Promise((resolve, reject) => {
                    // If it's already an image and reported as image/*, we can still force PNG for consistency
                    const img = new Image()
                    const objectUrl = URL.createObjectURL(inputBlob)
                    img.onload = () => {
                        try {
                            const canvas = document.createElement('canvas')
                            canvas.width = img.naturalWidth || img.width
                            canvas.height = img.naturalHeight || img.height
                            const ctx = canvas.getContext('2d')
                            if (!ctx) {
                                URL.revokeObjectURL(objectUrl)
                                reject(new Error('Canvas context not available'))
                                return
                            }
                            ctx.drawImage(img, 0, 0)
                            const pngUrl = canvas.toDataURL('image/png')
                            URL.revokeObjectURL(objectUrl)
                            resolve(pngUrl)
                        } catch (e) {
                            URL.revokeObjectURL(objectUrl)
                            reject(e)
                        }
                    }
                    img.onerror = (e) => {
                        URL.revokeObjectURL(objectUrl)
                        reject(new Error('Failed to load image for normalization'))
                    }
                    img.src = objectUrl
                })
            }

            const dataUrl = await toPngDataUrl(blob)
            console.log('Normalized PNG data URL length:', dataUrl.length)

            // Create new file data
            const newFileId = `processed_${Date.now()}_${originalImage.fileId}` as any
            const newFile = {
                id: newFileId,
                dataURL: dataUrl,
                mimeType: 'image/png' as any, // Ensure mimeType is image/png
                created: Date.now(),
            } as any

            // Add the new file to Excalidraw
            console.log('Adding new file to Excalidraw:', newFileId)
            excalidrawAPI.addFiles([newFile])

            // Wait for the file to be processed by Excalidraw
            await new Promise(resolve => setTimeout(resolve, 1000))

            // Check if the file was actually added
            const files = excalidrawAPI.getFiles()
            console.log('Files in Excalidraw after addition:', Object.keys(files))
            console.log('New file exists:', files[newFileId] ? 'YES' : 'NO')

            // Replace existing element's fileId in-place and ensure visibility
            const freshElements = excalidrawAPI.getSceneElements()
            const updatedElement = {
                ...selectedElement,
                fileId: newFileId as any,
                updated: Date.now(),
                locked: false,
                isDeleted: false,
            }
            const updatedElements = freshElements.map((el) =>
                el.id === selectedElement.id ? updatedElement : el
            )
            console.log('Updated elements count:', updatedElements.length)
            excalidrawAPI.updateScene({ elements: updatedElements })
                ; (excalidrawAPI as any).scrollToContent?.([updatedElement], { fitToViewport: false, animate: true })

            console.log('Canvas updated with processed image (in-place)')
        } catch (error) {
            console.error('Error updating canvas with processed image:', error)
            toast.error('Failed to update canvas with processed image')
        }
    }

    const handleManipulation = async (type: ManipulationType) => {
        if (selectedImages.length === 0) return

        const selectedImage = selectedImages[0] // Only work with first selected image
        setLoading(type)

        try {
            console.log(`Starting ${type} manipulation for image:`, selectedImage)
            console.log('Selected image base64 length:', selectedImage.base64?.length || 0)
            console.log('Selected image base64 starts with:', selectedImage.base64?.substring(0, 50) || 'undefined')

            let resultUrl: string

            switch (type) {
                case 'remove-bg':
                    resultUrl = await imageManipulationService.removeBackground(selectedImage.base64 || '')
                    break
                case 'upscale':
                    resultUrl = await imageManipulationService.upscaleImage(selectedImage.base64 || '')
                    break
                case 'expand':
                    // Downscale large images before sending to expand to prevent API failures
                    resultUrl = await imageManipulationService.expandImage(selectedImage.base64 || '')
                    break
                default:
                    throw new Error(`Unknown manipulation type: ${type}`)
            }

            toast.success(`${type} completed successfully!`)

            // Update canvas with processed image
            console.log('About to update canvas with result URL:', resultUrl)
            await updateCanvasWithProcessedImage(resultUrl, selectedImage)

        } catch (error) {
            console.error(`Error during ${type}:`, error)
            toast.error(`Failed to ${type} image. Please try again.`)
        } finally {
            setLoading(null)
        }
    }

    const handleRemoveBackground = () => handleManipulation('remove-bg')
    const handleUpscale = () => handleManipulation('upscale')
    const handleExpand = () => handleManipulation('expand')

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.2, ease: 'easeInOut' }}
            className="flex items-center gap-1"
        >
            {/* Remove Background Button */}
            <Button
                variant="ghost"
                size="sm"
                onClick={handleRemoveBackground}
                disabled={loading !== null}
                className="flex items-center gap-1.5 px-3 py-2 text-xs hover:bg-primary/10 transition-colors"
                title="Remove Background"
            >
                {loading === 'remove-bg' ? (
                    <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                    <Eraser className="w-3 h-3" />
                )}
                <span className="hidden sm:inline">Remove BG</span>
            </Button>

            {/* Upscale Button */}
            <Button
                variant="ghost"
                size="sm"
                onClick={handleUpscale}
                disabled={loading !== null}
                className="flex items-center gap-1.5 px-3 py-2 text-xs hover:bg-primary/10 transition-colors"
                title="Upscale Image"
            >
                {loading === 'upscale' ? (
                    <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                    <Maximize2 className="w-3 h-3" />
                )}
                <span className="hidden sm:inline">Upscale</span>
            </Button>

            {/* Expand Button */}
            <Button
                variant="ghost"
                size="sm"
                onClick={handleExpand}
                disabled={loading !== null}
                className="flex items-center gap-1.5 px-3 py-2 text-xs hover:bg-primary/10 transition-colors"
                title="Expand Image"
            >
                {loading === 'expand' ? (
                    <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                    <Expand className="w-3 h-3" />
                )}
                <span className="hidden sm:inline">Expand</span>
            </Button>
        </motion.div>
    )
}

export default memo(ImageManipulationToolbar)
