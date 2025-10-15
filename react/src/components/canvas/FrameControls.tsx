import { useState, useCallback, useRef } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useConfigs } from '@/contexts/configs'
import { Image, Video, ChevronDown, Sparkles, Upload } from 'lucide-react'
import { eventBus } from '@/lib/event'
import { toast } from 'sonner'
import { uploadImage } from '@/api/upload'
import type { ExcalidrawElement } from '@excalidraw/excalidraw/element/types'

type FrameControlsProps = {
    frame: ExcalidrawElement
    canvasId: string
}

// All supported aspect ratios
const ASPECT_RATIOS = [
    'auto',
    '1:1',
    '16:9',
    '9:16',
    '4:3',
    '3:4',
    '2:3',
    '3:2',
    '4:5',
    '5:4',
    '21:9'
] as const

const FrameControls = ({ frame, canvasId }: FrameControlsProps) => {
    const { textModel, allTools } = useConfigs()
    const fileInputRef = useRef<HTMLInputElement>(null)

    const [contentType, setContentType] = useState<'image' | 'video'>('image')
    const [prompt, setPrompt] = useState('')
    const [selectedModel, setSelectedModel] = useState<string>('')
    const [aspectRatio, setAspectRatio] = useState<string>('auto')
    const [generating, setGenerating] = useState(false)
    const [uploadedImages, setUploadedImages] = useState<string[]>([])

    // Filter tools by type
    const imageModels = allTools.filter((tool) => tool.type === 'image')
    const videoModels = allTools.filter((tool) => tool.type === 'video')

    // Get current model list based on content type
    const currentModels = contentType === 'image' ? imageModels : videoModels

    // Set default model when switching content type
    const handleContentTypeChange = (type: 'image' | 'video') => {
        setContentType(type)
        setSelectedModel('') // Reset selection
    }

    // Handle image upload
    const handleImageUpload = useCallback(async (event: React.ChangeEvent<HTMLInputElement>) => {
        const files = event.target.files
        if (!files || files.length === 0) return

        try {
            const file = files[0]

            // Show uploading toast
            toast.loading('Uploading image...', { id: 'upload-image' })

            // Upload image
            const result = await uploadImage(file)

            // Store the file_id for later use in generation
            setUploadedImages(prev => [...prev, result.file_id])

            toast.success('Image uploaded successfully', { id: 'upload-image' })
        } catch (error) {
            console.error('Failed to upload image:', error)
            toast.error('Failed to upload image', { id: 'upload-image' })
        }

        // Reset file input
        if (fileInputRef.current) {
            fileInputRef.current.value = ''
        }
    }, [])

    const handleGenerate = useCallback(async () => {
        if (!prompt.trim()) {
            toast.error('Please enter a prompt')
            return
        }

        if (!selectedModel) {
            toast.error('Please select a model')
            return
        }

        if (!textModel) {
            toast.error('Please select a text model in the chat')
            return
        }

        setGenerating(true)

        try {
            // Find the selected tool
            const tool = allTools.find((t) => t.id === selectedModel)
            if (!tool) {
                toast.error('Invalid model selected')
                return
            }

            // Emit frame generation event
            eventBus.emit('Canvas::FrameGenerate', {
                frameId: frame.id,
                frameX: frame.x,
                frameY: frame.y,
                frameWidth: (frame.width as number) || 0,
                frameHeight: (frame.height as number) || 0,
                prompt: prompt,
                aspectRatio: aspectRatio,
                duration: contentType === 'video' ? 5 : 0,
                models: [tool],
                textModel: textModel,
                inputImages: uploadedImages.length > 0 ? uploadedImages : undefined,
            })

            toast.success('Generation started!', {
                description: 'Your content will appear in the frame when ready.',
            })

            // Clear prompt and uploaded images after generation
            setPrompt('')
            setUploadedImages([])
        } catch (error) {
            console.error('Failed to start generation:', error)
            toast.error('Failed to start generation')
        } finally {
            setGenerating(false)
        }
    }, [prompt, selectedModel, textModel, frame, aspectRatio, contentType, allTools, uploadedImages])

    // Debug: Log when controls render
    console.log('📐 Rendering FrameControls for frame:', frame.id)

    return (
        <div className="absolute bottom-2 left-2 right-2 bg-background/95 backdrop-blur-sm border border-border rounded-lg p-3 shadow-lg z-[200]">
            <div className="flex items-center gap-2">
                {/* Upload Image Button */}
                <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    className="hidden"
                />
                <Button
                    variant="outline"
                    size="sm"
                    className="shrink-0"
                    onClick={() => fileInputRef.current?.click()}
                    title="Upload image"
                >
                    <Upload className="size-4" />
                    {uploadedImages.length > 0 && (
                        <span className="ml-1 text-xs">({uploadedImages.length})</span>
                    )}
                </Button>

                {/* Content Type Toggle */}
                <div className="flex items-center border border-border rounded-md overflow-hidden">
                    <Button
                        variant={contentType === 'image' ? 'default' : 'ghost'}
                        size="sm"
                        onClick={() => handleContentTypeChange('image')}
                        className="rounded-none border-0"
                    >
                        <Image className="size-4" />
                    </Button>
                    <Button
                        variant={contentType === 'video' ? 'default' : 'ghost'}
                        size="sm"
                        onClick={() => handleContentTypeChange('video')}
                        className="rounded-none border-0"
                    >
                        <Video className="size-4" />
                    </Button>
                </div>

                {/* Model Selector */}
                <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                        <Button variant="outline" size="sm" className="min-w-[140px] justify-between">
                            <span className="truncate">
                                {selectedModel
                                    ? currentModels.find((m) => m.id === selectedModel)?.display_name || 'Select model'
                                    : contentType === 'image'
                                        ? 'Select Image Model'
                                        : 'Select Video Model'}
                            </span>
                            <ChevronDown className="size-4 ml-1 shrink-0" />
                        </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start" className="max-h-[300px] overflow-y-auto">
                        {currentModels.length === 0 ? (
                            <DropdownMenuItem disabled>
                                No {contentType} models available
                            </DropdownMenuItem>
                        ) : (
                            currentModels.map((model) => (
                                <DropdownMenuItem
                                    key={model.id}
                                    onClick={() => setSelectedModel(model.id)}
                                    className="flex items-center justify-between"
                                >
                                    <span>{model.display_name || model.id}</span>
                                    {selectedModel === model.id && (
                                        <div className="size-2 rounded-full bg-primary ml-2" />
                                    )}
                                </DropdownMenuItem>
                            ))
                        )}
                    </DropdownMenuContent>
                </DropdownMenu>

                {/* Aspect Ratio */}
                <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                        <Button variant="outline" size="sm" className="min-w-[80px] justify-between">
                            <span>{aspectRatio}</span>
                            <ChevronDown className="size-3 ml-1 shrink-0" />
                        </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start" className="max-h-[300px] overflow-y-auto">
                        {ASPECT_RATIOS.map((ratio) => (
                            <DropdownMenuItem
                                key={ratio}
                                onClick={() => setAspectRatio(ratio)}
                                className="flex items-center justify-between"
                            >
                                <span>{ratio}</span>
                                {aspectRatio === ratio && (
                                    <div className="size-2 rounded-full bg-primary ml-2" />
                                )}
                            </DropdownMenuItem>
                        ))}
                    </DropdownMenuContent>
                </DropdownMenu>

                {/* Prompt Input */}
                <Input
                    placeholder="Describe what you want to create"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                            e.preventDefault()
                            handleGenerate()
                        }
                    }}
                    disabled={generating}
                    className="flex-1 h-8"
                />

                {/* Generate Button */}
                <Button
                    onClick={handleGenerate}
                    disabled={generating || !prompt.trim() || !selectedModel}
                    size="sm"
                    className="shrink-0"
                >
                    {generating ? (
                        <>Generating...</>
                    ) : (
                        <>
                            <Sparkles className="size-4 mr-1" />
                            Generate
                        </>
                    )}
                </Button>
            </div>
        </div>
    )
}

export default FrameControls

