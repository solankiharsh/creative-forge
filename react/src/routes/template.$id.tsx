import { useEffect, useState } from 'react'
import { createFileRoute, useParams, useNavigate } from '@tanstack/react-router'
import {
    Loader2, ArrowLeft, Sparkles,
    PlusIcon, Hash, Component, ChevronDown, ArrowUp, XIcon, Trash2, ExternalLink
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { toast } from 'sonner'
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { MiniNavbar } from '@/components/ui/mini-navbar'
import ModelSelectorV3 from '@/components/chat/ModelSelectorV3'
import { useConfigs } from '@/contexts/configs'
import { Model } from '@/types/types'
import { motion, AnimatePresence } from 'motion/react'
import { cn } from '@/lib/utils'
import Textarea from 'rc-textarea'

export const Route = createFileRoute('/template/$id')({
    component: TemplatePage,
})

interface Template {
    id: string
    name: string
    description: string
    category: string
    model: string
    provider: string
    thumbnail?: string
    workflow: {
        prompt_template: string
        prompt_placeholder?: string
        negative_prompt?: string
        supports_input_images?: boolean
        max_input_images?: number
        preloaded_images?: Array<{
            url: string
            description: string
        }>
    }
}

interface TemplateAsset {
    id: string
    file_path: string
    url?: string
    storage_url?: string
    original_prompt: string
    final_prompt: string
    created_at: string
    width?: number
    height?: number
}

interface GalleryResponse {
    template_id: string
    template_name: string
    total_count: number
    assets: TemplateAsset[]
    limit: number
    offset: number
}

function TemplatePage() {
    const { id } = useParams({ from: '/template/$id' })
    const navigate = useNavigate()
    const { textModel, selectedTools } = useConfigs()
    const [templates, setTemplates] = useState<Template[]>([])
    const [template, setTemplate] = useState<Template | null>(null)
    const [gallery, setGallery] = useState<GalleryResponse | null>(null)
    const [isLoading, setIsLoading] = useState(true)
    const [isGenerating, setIsGenerating] = useState(false)
    const [prompt, setPrompt] = useState('')
    const [selectedAspectRatio, setSelectedAspectRatio] = useState<string>('1:1')
    const [quantity, setQuantity] = useState<number>(1)
    const [showQuantitySlider, setShowQuantitySlider] = useState(false)
    const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null)
    const [inputImages, setInputImages] = useState<string[]>([])
    const [uploadedFiles, setUploadedFiles] = useState<File[]>([])
    const [isFocused, setIsFocused] = useState(false)

    // Fetch all templates for selector
    useEffect(() => {
        const fetchTemplates = async () => {
            try {
                const response = await fetch('/api/templates/list_templates')
                if (response.ok) {
                    const data = await response.json()
                    setTemplates(data)
                }
            } catch (error) {
                console.error('Error fetching templates:', error)
            }
        }
        fetchTemplates()
    }, [])

    // Fetch current template
    useEffect(() => {
        const fetchTemplate = async () => {
            try {
                const response = await fetch(`/api/templates/${id}`)
                if (!response.ok) throw new Error('Template not found')
                const data = await response.json()
                console.log('📦 Template loaded:', data)
                console.log('🖼️ Supports input images:', data?.workflow?.supports_input_images)
                console.log('📊 Max input images:', data?.workflow?.max_input_images)
                setTemplate(data)
                setSelectedTemplate(data)
            } catch (error) {
                console.error('Error fetching template:', error)
                toast.error('Failed to load template')
            } finally {
                setIsLoading(false)
            }
        }

        fetchTemplate()
    }, [id])

    // Fetch gallery
    useEffect(() => {
        if (template) {
            fetchGallery()
        }
    }, [id, template])

    const fetchGallery = async () => {
        try {
            const response = await fetch(`/api/templates/${id}/gallery?limit=50`)
            if (response.ok) {
                const data = await response.json()
                setGallery(data)
            }
        } catch (error) {
            console.error('Error fetching gallery:', error)
        }
    }

    const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
        const files = Array.from(event.target.files || [])
        const maxImages = template?.workflow.max_input_images || 3

        if (files.length + uploadedFiles.length > maxImages) {
            toast.error(`Maximum ${maxImages} images allowed`)
            return
        }

        const base64Images: string[] = []
        for (const file of files) {
            if (file.size > 7 * 1024 * 1024) {
                toast.error(`${file.name} is too large (max 7 MB)`)
                continue
            }

            const reader = new FileReader()
            const base64 = await new Promise<string>((resolve) => {
                reader.onload = () => resolve(reader.result as string)
                reader.readAsDataURL(file)
            })
            base64Images.push(base64)
        }

        setInputImages([...inputImages, ...base64Images])
        setUploadedFiles([...uploadedFiles, ...files])
        toast.success(`Added ${files.length} image(s)`)
    }

    const removeInputImage = (index: number) => {
        setInputImages(inputImages.filter((_, i) => i !== index))
        setUploadedFiles(uploadedFiles.filter((_, i) => i !== index))
    }

    const handleGenerate = async () => {
        const promptToUse = prompt.trim()

        // ✅ FIX: Prompt is optional when reference images are provided
        if (!promptToUse && inputImages.length === 0) {
            toast.error('Please enter a prompt or upload a reference image')
            return
        }

        setIsGenerating(true)

        try {
            const response = await fetch(`/api/templates/${id}/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    prompt: promptToUse,
                    input_images: inputImages,
                }),
            })

            if (!response.ok) {
                const error = await response.json()
                throw new Error(error.detail || 'Failed to generate image')
            }

            const result = await response.json()

            toast.success('Image generated and saved to gallery!')

            // Clear prompt and images after successful generation
            setPrompt('')
            setInputImages([])
            setUploadedFiles([])

            // Refresh gallery
            fetchGallery()

        } catch (error) {
            console.error('Error generating:', error)
            toast.error(error instanceof Error ? error.message : 'Failed to generate image')
        } finally {
            setIsGenerating(false)
        }
    }

    const handleTemplateChange = (templateId: string) => {
        navigate({ to: '/template/$id', params: { id: templateId } })
    }

    const handleDeleteAsset = async (assetId: string, event: React.MouseEvent) => {
        event.stopPropagation() // Prevent card click

        if (!window.confirm('Are you sure you want to delete this image? This action cannot be undone.')) {
            return
        }

        try {
            const response = await fetch(`/api/templates/${id}/assets/${assetId}`, {
                method: 'DELETE',
            })

            if (!response.ok) {
                throw new Error('Failed to delete image')
            }

            toast.success('Image deleted successfully')

            // Refresh gallery
            fetchGallery()
        } catch (error) {
            console.error('Error deleting image:', error)
            toast.error('Failed to delete image')
        }
    }

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-screen bg-background">
                <Loader2 className="w-8 h-8 animate-spin text-primary" />
            </div>
        )
    }

    if (!template) {
        return (
            <div className="flex items-center justify-center h-screen bg-background">
                <div className="text-center">
                    <h1 className="text-2xl font-bold text-foreground/80 mb-4">
                        Template Not Found
                    </h1>
                    <Button onClick={() => navigate({ to: '/templates' })}>
                        <ArrowLeft className="w-4 h-4 mr-2" />
                        Back to Templates
                    </Button>
                </div>
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-gray-50/30">
            <MiniNavbar />

            {/* Main Content */}
            <div className="max-w-[1400px] mx-auto px-6 py-6 pt-20">
                {/* Back Button */}
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate({ to: '/templates' })}
                    className="mb-6 hover:bg-gray-100"
                >
                    <ArrowLeft className="w-4 h-4 mr-2" />
                    Back to Template List
                </Button>

                {/* Template Header Section - Redesigned */}
                <div className="grid grid-cols-[500px_1fr] gap-8 mb-8">
                    {/* Left: Large Cover Image */}
                    <div className="relative rounded-2xl overflow-hidden shadow-2xl aspect-square">
                        {(template.thumbnail || (gallery && gallery.assets.length > 0 && gallery.assets[0]?.url)) ? (
                            <img
                                src={template.thumbnail || gallery?.assets[0]?.url || ''}
                                alt={template.name}
                                className="w-full h-full object-cover"
                                onError={(e) => {
                                    // Show gradient placeholder if image fails to load
                                    e.currentTarget.style.display = 'none'
                                }}
                            />
                        ) : null}
                        {(!template.thumbnail && (!gallery?.assets?.length || !gallery.assets[0]?.url)) && (
                            <div className="w-full h-full bg-gradient-to-br from-orange-500 via-red-500 to-pink-500 flex items-center justify-center">
                                <Sparkles className="w-32 h-32 text-white/80" />
                            </div>
                        )}
                        {gallery && gallery.total_count > 0 && (
                            <div className="absolute bottom-4 right-4 bg-black/60 backdrop-blur-sm text-white px-4 py-2 rounded-full text-sm font-medium">
                                {gallery.total_count} {gallery.total_count === 1 ? 'asset' : 'assets'}
                            </div>
                        )}
                    </div>

                    {/* Right: Template Info */}
                    <div className="flex flex-col justify-center space-y-4">
                        <div>
                            <h1 className="text-5xl font-bold text-gray-900 mb-2 leading-tight">
                                {template.name}
                            </h1>
                            <p className="text-lg text-foreground/80 leading-relaxed">
                                {template.description}
                            </p>

                            {/* Preloaded Images Info */}
                            {template.workflow?.preloaded_images && template.workflow.preloaded_images.length > 0 && (
                                <div className="mt-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                                    <div className="flex items-center gap-2 mb-2">
                                        <span className="text-blue-600 font-semibold text-sm">🎨 Pre-loaded Assets</span>
                                    </div>
                                    <p className="text-sm text-blue-700">
                                        This template uses pre-loaded reference images to maintain style consistency.
                                        No need to upload your own images - just describe what you want to create!
                                    </p>
                                </div>
                            )}
                        </div>

                        <div className="flex gap-3 flex-wrap pt-2">
                            <span className="px-4 py-2 bg-gradient-to-r from-purple-100 to-pink-100 text-purple-700 text-sm font-semibold rounded-xl border border-purple-200">
                                {template.category}
                            </span>
                            <span className="px-4 py-2 bg-muted text-foreground/90 text-sm font-medium rounded-xl border border-border">
                                {template.provider} · {template.model}
                            </span>
                            {template.workflow.supports_input_images && (
                                <span className="px-4 py-2 bg-blue-100 text-blue-700 text-sm font-medium rounded-xl border border-blue-200">
                                    📷 Supports Reference Images
                                </span>
                            )}
                        </div>

                        {/* Prompt Display */}
                        <Card className="bg-muted/50 border-border">
                            <CardContent className="p-4">
                                <p className="text-xs text-foreground/70 mb-1 font-semibold uppercase tracking-wide">
                                    Template Prompt
                                </p>
                                <p className="text-sm text-foreground/90 leading-relaxed">
                                    {template.workflow.prompt_template}
                                </p>
                            </CardContent>
                        </Card>
                    </div>
                </div>

                {/* Design Input Section - Inspired by Home Page */}
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3 }}
                    className="mb-8"
                >
                    <Card className={cn(
                        "relative transition-all duration-200 overflow-visible",
                        isFocused && "ring-2 ring-purple-500 shadow-lg"
                    )}>
                        <CardContent className="p-0">
                            {/* Top Toolbar */}
                            <div className="flex items-center gap-2 px-4 pt-4 pb-2 border-b border-gray-100">
                                {/* Add Button - Only show if template supports input images */}
                                {template?.workflow?.supports_input_images && (
                                    <>
                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            className="h-9 w-9 rounded-lg hover:bg-gray-100"
                                            onClick={() => {
                                                console.log('Plus button clicked')
                                                const input = document.getElementById('template-image-upload')
                                                console.log('File input found:', input)
                                                input?.click()
                                            }}
                                            disabled={uploadedFiles.length >= (template?.workflow?.max_input_images || 3)}
                                        >
                                            <PlusIcon className="h-4 w-4" />
                                        </Button>
                                        <input
                                            id="template-image-upload"
                                            type="file"
                                            accept="image/*"
                                            multiple
                                            className="hidden"
                                            onChange={handleFileUpload}
                                            disabled={uploadedFiles.length >= (template?.workflow?.max_input_images || 3)}
                                        />
                                        <div className="h-6 w-px bg-gray-200" />
                                    </>
                                )}


                                {/* Model Selector */}
                                <ModelSelectorV3 />

                                {/* Template Selector */}
                                <DropdownMenu>
                                    <DropdownMenuTrigger asChild>
                                        <div
                                            className="inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 h-9 rounded-lg hover:bg-gray-100 gap-2 px-3 py-2 cursor-pointer"
                                        >
                                            <Component className="h-4 w-4" />
                                            <span className="text-sm font-medium">
                                                {selectedTemplate?.name || 'Template'}
                                            </span>
                                            <ChevronDown className="h-3 w-3 opacity-50" />
                                        </div>
                                    </DropdownMenuTrigger>
                                    <DropdownMenuContent align="start" className="w-64 max-h-96 overflow-y-auto">
                                        {templates.map((t) => (
                                            <DropdownMenuItem
                                                key={t.id}
                                                onClick={() => handleTemplateChange(t.id)}
                                                className={cn(
                                                    "cursor-pointer",
                                                    t.id === id && "bg-purple-50 text-purple-700"
                                                )}
                                            >
                                                <div className="flex flex-col">
                                                    <span className="font-medium">{t.name}</span>
                                                    <span className="text-xs text-muted-foreground line-clamp-1">
                                                        {t.category}
                                                    </span>
                                                </div>
                                            </DropdownMenuItem>
                                        ))}
                                    </DropdownMenuContent>
                                </DropdownMenu>

                                {/* Aspect Ratio Selector */}
                                <DropdownMenu>
                                    <DropdownMenuTrigger asChild>
                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            className="h-9 rounded-lg hover:bg-gray-100 gap-1 font-mono"
                                        >
                                            <span className="text-sm">{selectedAspectRatio}</span>
                                            <ChevronDown className="h-3 w-3 opacity-50" />
                                        </Button>
                                    </DropdownMenuTrigger>
                                    <DropdownMenuContent align="start">
                                        {['1:1', '16:9', '9:16', '4:3', '3:4'].map((ratio) => (
                                            <DropdownMenuItem
                                                key={ratio}
                                                onClick={() => setSelectedAspectRatio(ratio)}
                                                className={cn(
                                                    "cursor-pointer font-mono",
                                                    selectedAspectRatio === ratio && "bg-purple-50"
                                                )}
                                            >
                                                {ratio}
                                            </DropdownMenuItem>
                                        ))}
                                    </DropdownMenuContent>
                                </DropdownMenu>

                                {/* Quantity Selector */}
                                <div className="relative">
                                    <Button
                                        variant="ghost"
                                        size="sm"
                                        className="h-9 rounded-lg hover:bg-gray-100 gap-1"
                                        onClick={() => setShowQuantitySlider(!showQuantitySlider)}
                                    >
                                        <Hash className="h-4 w-4" />
                                        <span className="text-sm font-medium">{quantity}</span>
                                        <ChevronDown className="h-3 w-3 opacity-50" />
                                    </Button>

                                    <AnimatePresence>
                                        {showQuantitySlider && (
                                            <motion.div
                                                initial={{ opacity: 0, y: -10 }}
                                                animate={{ opacity: 1, y: 0 }}
                                                exit={{ opacity: 0, y: -10 }}
                                                className="absolute top-full mt-2 left-0 bg-white rounded-lg shadow-lg border p-4 w-64 z-50"
                                            >
                                                <label className="text-sm font-medium mb-2 block">
                                                    Quantity: {quantity}
                                                </label>
                                                <input
                                                    type="range"
                                                    min="1"
                                                    max="10"
                                                    value={quantity}
                                                    onChange={(e) => setQuantity(Number(e.target.value))}
                                                    className="w-full"
                                                />
                                            </motion.div>
                                        )}
                                    </AnimatePresence>
                                </div>
                            </div>

                            {/* Reference Images Preview */}
                            {uploadedFiles.length > 0 && (
                                <div className="px-4 py-3 border-b border-gray-100">
                                    <p className="text-sm text-foreground/80 mb-2 font-medium">
                                        Reference Images ({uploadedFiles.length}/{template.workflow.max_input_images || 3})
                                    </p>
                                    <div className="flex gap-2">
                                        {uploadedFiles.map((file, index) => (
                                            <div key={index} className="relative group">
                                                <img
                                                    src={inputImages[index]}
                                                    alt={file.name}
                                                    className="w-16 h-16 object-cover rounded-lg border-2 border-gray-200"
                                                />
                                                <button
                                                    onClick={() => removeInputImage(index)}
                                                    className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-1 opacity-0 group-hover:opacity-100 transition-opacity shadow-lg"
                                                >
                                                    <XIcon className="w-3 h-3" />
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* Prompt Input */}
                            <div className="relative">
                                <Textarea
                                    placeholder={template.workflow.prompt_placeholder || "Enter your design requirements..."}
                                    value={prompt}
                                    onChange={(e) => setPrompt(e.target.value)}
                                    onFocus={() => setIsFocused(true)}
                                    onBlur={() => setIsFocused(false)}
                                    onKeyDown={(e) => {
                                        if (e.key === 'Enter' && !e.shiftKey && !isGenerating) {
                                            e.preventDefault()
                                            handleGenerate()
                                        }
                                    }}
                                    autoSize={{ minRows: 1, maxRows: 6 }}
                                    className="w-full resize-none border-0 px-4 py-4 text-base focus:outline-none focus:ring-0 bg-transparent"
                                    disabled={isGenerating}
                                />

                                {/* Send Button */}
                                <div className="absolute bottom-3 right-3">
                                    <Button
                                        onClick={handleGenerate}
                                        disabled={isGenerating || (!prompt.trim() && inputImages.length === 0)}
                                        size="icon"
                                        className={cn(
                                            "h-9 w-9 rounded-lg transition-all",
                                            (prompt.trim() || inputImages.length > 0) && !isGenerating
                                                ? "bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 shadow-lg"
                                                : "bg-gray-200 text-gray-400"
                                        )}
                                    >
                                        {isGenerating ? (
                                            <Loader2 className="h-4 w-4 animate-spin" />
                                        ) : (
                                            <ArrowUp className="h-4 w-4" />
                                        )}
                                    </Button>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                </motion.div>

                {/* Gallery Section - Masonry Layout */}
                <div className="mb-6">
                    <h2 className="text-2xl font-bold text-gray-900 mb-1">
                        Gallery
                    </h2>
                    <p className="text-foreground/80 text-sm mb-6">
                        {gallery && gallery.total_count > 0
                            ? `${gallery.total_count} ${gallery.total_count === 1 ? 'image' : 'images'} generated`
                            : 'No images yet - start generating!'}
                    </p>
                </div>

                {gallery && gallery.assets.length > 0 ? (
                    <div className="columns-1 sm:columns-2 md:columns-3 lg:columns-4 gap-4 space-y-4">
                        {gallery.assets.map((asset, index) => (
                            <motion.div
                                key={asset.id}
                                initial={{ opacity: 0, scale: 0.95 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ duration: 0.2, delay: index * 0.02 }}
                                className="break-inside-avoid mb-4"
                            >
                                <Card className="overflow-hidden hover:shadow-2xl transition-all duration-300 group cursor-pointer border-gray-200">
                                    <div className="relative aspect-auto">
                                        {asset.url || asset.storage_url ? (
                                            <img
                                                src={asset.url || asset.storage_url}
                                                alt={asset.original_prompt}
                                                className="w-full h-auto object-cover group-hover:scale-105 transition-transform duration-300"
                                                loading="lazy"
                                                onError={(e) => {
                                                    // Show placeholder if image fails to load
                                                    e.currentTarget.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="400" height="400"%3E%3Crect fill="%23f0f0f0" width="400" height="400"/%3E%3Ctext fill="%23999" font-family="sans-serif" font-size="24" text-anchor="middle" x="200" y="200"%3EImage unavailable%3C/text%3E%3C/svg%3E'
                                                }}
                                            />
                                        ) : (
                                            <div className="w-full h-64 bg-gray-100 flex items-center justify-center">
                                                <p className="text-gray-400">Image unavailable</p>
                                            </div>
                                        )}
                                        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />

                                        {/* Action Buttons */}
                                        <div className="absolute top-2 right-2 flex gap-2">
                                            <button
                                                onClick={(e) => {
                                                    e.stopPropagation()
                                                    window.open(asset.url || asset.storage_url, '_blank')
                                                }}
                                                className="p-2 bg-white hover:bg-gray-100 text-gray-800 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity shadow-lg hover:shadow-xl transform hover:scale-110"
                                                title="Go to image"
                                            >
                                                <ExternalLink className="w-4 h-4" />
                                            </button>
                                            <button
                                                onClick={(e) => handleDeleteAsset(asset.id, e)}
                                                className="p-2 bg-red-500 hover:bg-red-600 text-white rounded-lg opacity-0 group-hover:opacity-100 transition-opacity shadow-lg hover:shadow-xl transform hover:scale-110"
                                                title="Delete image"
                                            >
                                                <Trash2 className="w-4 h-4" />
                                            </button>
                                        </div>

                                        <div className="absolute bottom-0 left-0 right-0 p-4 text-white transform translate-y-full group-hover:translate-y-0 transition-transform duration-300">
                                            <p className="text-sm font-medium line-clamp-2">
                                                {asset.original_prompt}
                                            </p>
                                            <p className="text-xs opacity-75 mt-1">
                                                {new Date(asset.created_at).toLocaleDateString()}
                                            </p>
                                        </div>
                                    </div>
                                </Card>
                            </motion.div>
                        ))}
                    </div>
                ) : (
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="text-center py-20"
                    >
                        <Card className="max-w-md mx-auto border-dashed border-2 border-gray-300">
                            <CardContent className="p-12">
                                <div className="w-20 h-20 bg-gradient-to-br from-purple-100 to-pink-100 rounded-full flex items-center justify-center mx-auto mb-4">
                                    <Sparkles className="w-10 h-10 text-purple-600" />
                                </div>
                                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                                    No images yet
                                </h3>
                                <p className="text-foreground/80 mb-4">
                                    Start by entering a prompt above and generate your first {template.name} image!
                                </p>
                            </CardContent>
                        </Card>
                    </motion.div>
                )}
            </div>
        </div>
    )
}
