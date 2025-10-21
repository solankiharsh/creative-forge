import React, { useState, useRef, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { useConfigs } from '@/contexts/configs'
import { useTranslation } from 'react-i18next'
import { motion, AnimatePresence } from 'motion/react'
import {
    MessageCircle,
    Sparkles,
    Image as ImageIcon,
    Video,
    Bot,
    X,
    Send,
    Upload,
    Component,
    ChevronDown,
} from 'lucide-react'
import ModelSelectorV3 from './ModelSelectorV3'
import TemplateSelectorDialog from './TemplateSelectorDialog'
import ImageControls from './ImageControls'
import { Template } from '@/api/template'
import { useQuery } from '@tanstack/react-query'
import { listTemplates } from '@/api/template'
import { uploadImage } from '@/api/upload'
import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

interface ImageInteractionBoxProps {
    imageUrl: string
    imageId?: string
    onClose: () => void
    onSendMessage?: (message: string, images: any[]) => void
    onMagicImage?: (imageUrl: string) => void
    position?: { x: number; y: number }
    selectedMode?: 'image' | 'video' | 'agent'
    onModeChange?: (mode: 'image' | 'video' | 'agent') => void
    showImageControls?: boolean
    onRemoveBg?: () => void
    onUpscale?: () => void
    onExpand?: () => void
    onShare?: () => void
    onExport?: () => void
}

const ImageInteractionBox: React.FC<ImageInteractionBoxProps> = ({
    imageUrl,
    imageId,
    onClose,
    onSendMessage,
    onMagicImage,
    position,
    selectedMode = 'image',
    onModeChange,
    showImageControls = true,
    onRemoveBg,
    onUpscale,
    onExpand,
    onShare,
    onExport,
}) => {
    const { t } = useTranslation()
    const { textModel, selectedTools } = useConfigs()
    const [isExpanded, setIsExpanded] = useState(false)
    const [prompt, setPrompt] = useState('')
    const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null)
    const [showTemplateDialog, setShowTemplateDialog] = useState(false)
    const [images, setImages] = useState<any[]>([])
    const [isFocused, setIsFocused] = useState(false)
    const [selectedAspectRatio, setSelectedAspectRatio] = useState<string>('auto')
    const [quantity, setQuantity] = useState<number>(1)
    const [showQuantitySlider, setShowQuantitySlider] = useState(false)

    const boxRef = useRef<HTMLDivElement>(null)
    const textareaRef = useRef<HTMLTextAreaElement>(null)
    const imageInputRef = useRef<HTMLInputElement>(null)

    // Fetch templates
    const { data: templates = [], isLoading: templatesLoading } = useQuery({
        queryKey: ['templates'],
        queryFn: listTemplates,
        staleTime: 5 * 60 * 1000,
    }) as { data: Template[], isLoading: boolean }

    // Image upload mutation
    const { mutate: uploadImageMutation } = useMutation({
        mutationFn: uploadImage,
        onSuccess: (data) => {
            setImages(prev => [...prev, data])
            toast.success('Image uploaded successfully')
        },
        onError: (error) => {
            toast.error('Failed to upload image')
            console.error('Upload error:', error)
        },
    })

    // Handle file upload
    const handleFileUpload = (files: FileList | null) => {
        if (files) {
            for (const file of files) {
                uploadImageMutation(file)
            }
        }
    }

    // Handle send message
    const handleSendMessage = () => {
        if (!prompt.trim() && images.length === 0) return

        onSendMessage?.(prompt, images)
        setPrompt('')
        setImages([])
        setIsExpanded(false)
    }

    // Handle magic image
    const handleMagicImage = () => {
        onMagicImage?.(imageUrl)
    }

    // Handle mode change
    const handleModeChange = (mode: 'image' | 'video' | 'text' | 'agent') => {
        const mappedMode = mode === 'text' ? 'agent' : mode
        onModeChange?.(mappedMode as 'image' | 'video' | 'agent')
    }

    // Close on outside click
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (boxRef.current && !boxRef.current.contains(event.target as Node)) {
                onClose()
            }
        }

        document.addEventListener('mousedown', handleClickOutside)
        return () => document.removeEventListener('mousedown', handleClickOutside)
    }, [onClose])

    // Auto-focus textarea when expanded
    useEffect(() => {
        if (isExpanded && textareaRef.current) {
            textareaRef.current.focus()
        }
    }, [isExpanded])

    const aspectRatios = [
        { value: 'auto', label: 'Auto' },
        { value: '1:1', label: '1:1' },
        { value: '16:9', label: '16:9' },
        { value: '9:16', label: '9:16' },
        { value: '4:3', label: '4:3' },
        { value: '3:4', label: '3:4' },
    ]

    return (
        <motion.div
            ref={boxRef}
            initial={{ opacity: 0, scale: 0.95, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 10 }}
            transition={{ duration: 0.2, ease: 'easeOut' }}
            className="fixed z-50 bg-background border border-border rounded-lg shadow-lg p-4 max-w-md"
            style={{
                left: position?.x || '50%',
                top: position?.y || '50%',
                transform: position ? 'none' : 'translate(-50%, -50%)',
            }}
            onMouseEnter={() => setIsExpanded(true)}
            onMouseLeave={() => setIsExpanded(false)}
        >
            {/* Image Controls at Top */}
            {showImageControls && (
                <div className="mb-4">
                    <ImageControls
                        onRemoveBg={onRemoveBg}
                        onUpscale={onUpscale}
                        onExpand={onExpand}
                        onShare={onShare}
                        onExport={onExport}
                        className="justify-center"
                    />
                </div>
            )}

            {/* Header */}
            <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-md overflow-hidden">
                        <img
                            src={imageUrl}
                            alt="Selected image"
                            className="w-full h-full object-cover"
                        />
                    </div>
                    <span className="text-sm font-medium">Image Interaction</span>
                </div>
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onClose}
                    className="h-6 w-6 p-0"
                >
                    <X className="h-4 w-4" />
                </Button>
            </div>

            {/* Compact View - Chat and Magic Image buttons */}
            {!isExpanded && (
                <div className="flex gap-2">
                    <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setIsExpanded(true)}
                        className="flex-1 flex items-center gap-2"
                    >
                        <MessageCircle className="h-4 w-4" />
                        Chat
                    </Button>
                    <Button
                        variant="default"
                        size="sm"
                        onClick={handleMagicImage}
                        className="flex-1 flex items-center gap-2"
                    >
                        <Sparkles className="h-4 w-4" />
                        Magic Image
                    </Button>
                </div>
            )}

            {/* Expanded View - Full chat interface */}
            <AnimatePresence>
                {isExpanded && (
                    <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        transition={{ duration: 0.2 }}
                        className="space-y-3"
                    >
                        {/* Mode Selector */}
                        <div className="flex items-center gap-1 border rounded-lg p-1">
                            <Button
                                variant={selectedMode === 'image' ? 'default' : 'ghost'}
                                size="sm"
                                className="h-8 w-8 p-0"
                                onClick={() => onModeChange?.('image')}
                                title="Image mode"
                            >
                                <ImageIcon className="size-4" />
                            </Button>
                            <Button
                                variant={selectedMode === 'video' ? 'default' : 'ghost'}
                                size="sm"
                                className="h-8 w-8 p-0"
                                onClick={() => onModeChange?.('video')}
                                title="Video mode"
                            >
                                <Video className="size-4" />
                            </Button>
                            <Button
                                variant={selectedMode === 'agent' ? 'default' : 'ghost'}
                                size="sm"
                                className="h-8 w-8 p-0"
                                onClick={() => onModeChange?.('agent')}
                                title="Agent mode"
                            >
                                <Bot className="size-4" />
                            </Button>
                        </div>

                        {/* Model Selector */}
                        <ModelSelectorV3
                            selectedMode={selectedMode}
                            onModeChange={handleModeChange}
                        />

                        {/* Template Selector */}
                        <Button
                            variant={selectedTemplate ? "default" : "outline"}
                            className="flex items-center gap-1 w-full"
                            size={'sm'}
                            onClick={() => setShowTemplateDialog(true)}
                        >
                            <Component className="size-4" />
                            <span className="text-sm">
                                {selectedTemplate ? selectedTemplate.name : 'Template'}
                            </span>
                        </Button>

                        {/* Aspect Ratio Selector */}
                        <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                                <Button variant="outline" size="sm" className="w-full justify-between">
                                    <span>{aspectRatios.find(r => r.value === selectedAspectRatio)?.label}</span>
                                    <ChevronDown className="size-4" />
                                </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="start" className="w-full">
                                {aspectRatios.map((ratio) => (
                                    <DropdownMenuItem
                                        key={ratio.value}
                                        onClick={() => setSelectedAspectRatio(ratio.value)}
                                    >
                                        {ratio.label}
                                    </DropdownMenuItem>
                                ))}
                            </DropdownMenuContent>
                        </DropdownMenu>

                        {/* Uploaded Images */}
                        <AnimatePresence>
                            {images.length > 0 && (
                                <motion.div
                                    className="flex items-center gap-2 w-full"
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ duration: 0.2, ease: 'easeInOut' }}
                                >
                                    {images.map((image) => (
                                        <motion.div
                                            key={image.file_id}
                                            className="relative size-10"
                                            initial={{ opacity: 0, scale: 0.95 }}
                                            animate={{ opacity: 1, scale: 1 }}
                                            exit={{ opacity: 0, scale: 0.95 }}
                                            transition={{ duration: 0.2, ease: 'easeInOut' }}
                                        >
                                            <img
                                                key={image.file_id}
                                                src={`/api/file/${image.file_id}`}
                                                alt="Uploaded image"
                                                className="w-full h-full object-cover rounded-md"
                                                draggable={false}
                                            />
                                            <Button
                                                variant="secondary"
                                                size="icon"
                                                className="absolute -top-1 -right-1 size-4"
                                                onClick={() =>
                                                    setImages((prev) =>
                                                        prev.filter((i) => i.file_id !== image.file_id)
                                                    )
                                                }
                                            >
                                                <X className="size-3" />
                                            </Button>
                                        </motion.div>
                                    ))}
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Text Input */}
                        <div className="relative">
                            <Textarea
                                ref={textareaRef}
                                value={prompt}
                                onChange={(e) => setPrompt(e.target.value)}
                                onFocus={() => setIsFocused(true)}
                                onBlur={() => setIsFocused(false)}
                                placeholder="Enter prompt to edit image or generate video"
                                className="min-h-[80px] resize-none pr-12"
                                onKeyDown={(e) => {
                                    if (e.key === 'Enter' && !e.shiftKey) {
                                        e.preventDefault()
                                        handleSendMessage()
                                    }
                                }}
                            />
                            <div className="absolute bottom-2 right-2 flex gap-1">
                                <input
                                    ref={imageInputRef}
                                    type="file"
                                    accept="image/*"
                                    onChange={(e) => handleFileUpload(e.target.files)}
                                    className="hidden"
                                />
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => imageInputRef.current?.click()}
                                    className="h-6 w-6 p-0"
                                >
                                    <Upload className="h-4 w-4" />
                                </Button>
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={handleSendMessage}
                                    className="h-6 w-6 p-0"
                                >
                                    <Send className="h-4 w-4" />
                                </Button>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Template Selector Dialog */}
            <TemplateSelectorDialog
                open={showTemplateDialog}
                onOpenChange={setShowTemplateDialog}
                templates={templates}
                templatesLoading={templatesLoading}
                selectedTemplate={selectedTemplate}
                onSelectTemplate={setSelectedTemplate}
            />
        </motion.div>
    )
}

export default ImageInteractionBox
