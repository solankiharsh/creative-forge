import { useEffect, useState } from 'react'
import { createFileRoute, useParams, useNavigate } from '@tanstack/react-router'
import {
    Loader2, ArrowLeft, Image as ImageIcon, Sparkles, Download,
    Plus, Video, Bot, Upload, Copy, RotateCw, X as CloseIcon
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { toast } from 'sonner'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from '@/components/ui/dialog'
import TopMenu from '@/components/TopMenu'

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
    }
}

interface GeneratedImage {
    asset_id: string
    filename: string
    url: string
    original_prompt: string
    final_prompt: string
}

interface TemplateAsset {
    id: string
    file_path: string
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
    const [templates, setTemplates] = useState<Template[]>([])
    const [template, setTemplate] = useState<Template | null>(null)
    const [gallery, setGallery] = useState<GalleryResponse | null>(null)
    const [isLoading, setIsLoading] = useState(true)
    const [isGenerating, setIsGenerating] = useState(false)
    const [prompt, setPrompt] = useState('')
    const [lastPrompt, setLastPrompt] = useState('')
    const [generatedImage, setGeneratedImage] = useState<GeneratedImage | null>(null)
    const [templateDialogOpen, setTemplateDialogOpen] = useState(false)
    const [selectedModel, setSelectedModel] = useState('google · imagen-4')
    const [selectedSize, setSelectedSize] = useState('16:9')
    const [inputImages, setInputImages] = useState<string[]>([])
    const [uploadedFiles, setUploadedFiles] = useState<File[]>([])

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
                setTemplate(data)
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

        if (files.length + uploadedFiles.length > 3) {
            toast.error('Maximum 3 images allowed')
            return
        }

        // Convert files to base64
        const base64Images: string[] = []
        for (const file of files) {
            if (file.size > 7 * 1024 * 1024) { // 7 MB limit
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

    const handleGenerate = async (useLastPrompt = false) => {
        const promptToUse = useLastPrompt ? lastPrompt : prompt.trim()

        if (!promptToUse) {
            toast.error('Please enter a prompt')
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

            setGeneratedImage({
                asset_id: result.asset_id,
                filename: result.filename,
                url: result.url,
                original_prompt: result.original_prompt,
                final_prompt: result.final_prompt,
            })
            setLastPrompt(promptToUse)

            toast.success('Image generated and saved to gallery!')

            // Refresh gallery
            fetchGallery()

        } catch (error) {
            console.error('Error generating:', error)
            toast.error(error instanceof Error ? error.message : 'Failed to generate image')
        } finally {
            setIsGenerating(false)
        }
    }

    const handleRegenerate = () => {
        handleGenerate(true)
    }

    const handleDownload = () => {
        if (!generatedImage) return

        const link = document.createElement('a')
        link.href = generatedImage.url

        const sanitizedPrompt = generatedImage.original_prompt
            .toLowerCase()
            .replace(/[^a-z0-9\s-]/g, '')
            .replace(/\s+/g, '-')
            .slice(0, 50)

        link.download = `3d-icon-${sanitizedPrompt || 'generated'}.jpg`
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)

        toast.success('Image downloaded!')
    }

    const handleTemplateChange = (templateId: string) => {
        setTemplateDialogOpen(false)
        navigate({ to: '/template/$id', params: { id: templateId } })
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
                    <h1 className="text-2xl font-bold text-gray-600 mb-4">
                        Template Not Found
                    </h1>
                    <Button onClick={() => navigate({ to: '/' })}>
                        <ArrowLeft className="w-4 h-4 mr-2" />
                        Back to Home
                    </Button>
                </div>
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-gray-50">
            <TopMenu />

            {/* Main Content */}
            <div className="max-w-[1400px] mx-auto px-8 py-6">
                {/* Back Button */}
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate({ to: '/templates' })}
                    className="mb-4"
                >
                    <ArrowLeft className="w-4 h-4 mr-2" />
                    Back to Template List
                </Button>

                {/* Template Header Section */}
                <div className="grid grid-cols-[400px_1fr] gap-8 mb-8">
                    {/* Left: Sample Image */}
                    <div className="aspect-square bg-gradient-to-br from-orange-500 to-red-500 rounded-2xl flex items-center justify-center shadow-lg overflow-hidden">
                        {template.thumbnail ? (
                            <img
                                src={template.thumbnail}
                                alt={template.name}
                                className="w-full h-full object-cover"
                            />
                        ) : (
                            <Sparkles className="w-24 h-24 text-white/90" />
                        )}
                    </div>

                    {/* Right: Template Info */}
                    <div className="flex flex-col justify-center">
                        <h1 className="text-4xl font-bold text-gray-900 mb-3">
                            {template.name}
                        </h1>
                        <p className="text-lg text-gray-600 mb-6 leading-relaxed">
                            {template.description}
                        </p>

                        {/* Template Chip */}
                        <div className="inline-flex items-center gap-2 bg-gray-100 px-4 py-2 rounded-lg w-fit mb-4">
                            <span className="text-sm font-medium">Template:</span>
                            <div className="flex items-center gap-2 bg-gray-900 text-white px-3 py-1 rounded-md text-sm">
                                <Sparkles className="w-4 h-4" />
                                {template.name}
                            </div>
                        </div>

                        {/* Tags */}
                        <div className="flex gap-2 flex-wrap">
                            <span className="px-3 py-1.5 bg-purple-100 text-purple-700 text-sm font-medium rounded-lg">
                                {template.category}
                            </span>
                            <span className="px-3 py-1.5 bg-gray-100 text-gray-700 text-sm font-medium rounded-lg">
                                {template.provider} · {template.model}
                            </span>
                        </div>
                    </div>
                </div>

                {/* Input Toolbar Section */}
                <div className="container mx-auto px-6 py-8">
                    <Card className="mb-6">
                        <CardContent className="p-6">
                            {/* Toolbar Row */}
                            <div className="flex items-center gap-3 mb-4">
                                {/* Icon Buttons */}
                                <Button variant="outline" size="icon" className="h-10 w-10">
                                    <Plus className="h-5 w-5" />
                                </Button>

                                {/* Image Upload Button */}
                                <label htmlFor="image-upload">
                                    <Button
                                        variant="outline"
                                        size="icon"
                                        className="h-10 w-10 cursor-pointer"
                                        asChild
                                    >
                                        <div>
                                            <Upload className="h-5 w-5" />
                                            <input
                                                id="image-upload"
                                                type="file"
                                                accept="image/*"
                                                multiple
                                                className="hidden"
                                                onChange={handleFileUpload}
                                                disabled={uploadedFiles.length >= 3}
                                            />
                                        </div>
                                    </Button>
                                </label>

                                <Button variant="outline" size="icon" className="h-10 w-10">
                                    <Video className="h-5 w-5" />
                                </Button>
                                <Button variant="outline" size="icon" className="h-10 w-10">
                                    <Bot className="h-5 w-5" />
                                </Button>

                                <div className="w-px h-8 bg-slate-200 mx-2" />

                                {/* Model Selector */}
                                <Select value={selectedModel} onValueChange={setSelectedModel}>
                                    <SelectTrigger className="w-[180px] h-10">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent>
                                        <SelectItem value="google · imagen-4">google · imagen-4</SelectItem>
                                        <SelectItem value="openai · dall-e-3">openai · dall-e-3</SelectItem>
                                    </SelectContent>
                                </Select>

                                {/* Template Selector as Dialog */}
                                <Dialog open={templateDialogOpen} onOpenChange={setTemplateDialogOpen}>
                                    <DialogTrigger asChild>
                                        <Button variant="outline" className="h-10">
                                            <Sparkles className="h-4 w-4 mr-2" />
                                            Template
                                        </Button>
                                    </DialogTrigger>
                                    <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
                                        <DialogHeader>
                                            <DialogTitle>Select Template</DialogTitle>
                                        </DialogHeader>
                                        <div className="grid grid-cols-3 gap-4 mt-4">
                                            {templates.map((t) => (
                                                <Card
                                                    key={t.id}
                                                    className={`cursor-pointer transition-all hover:shadow-lg ${t.id === id ? 'ring-2 ring-blue-500' : ''
                                                        }`}
                                                    onClick={() => handleTemplateChange(t.id)}
                                                >
                                                    <div className="aspect-video bg-gradient-to-br from-orange-500 to-red-500 rounded-t-lg flex items-center justify-center overflow-hidden">
                                                        {t.thumbnail ? (
                                                            <img
                                                                src={t.thumbnail}
                                                                alt={t.name}
                                                                className="w-full h-full object-cover"
                                                            />
                                                        ) : (
                                                            <Sparkles className="w-12 h-12 text-white/90" />
                                                        )}
                                                    </div>
                                                    <CardContent className="p-3">
                                                        <h3 className="font-semibold text-sm mb-1">{t.name}</h3>
                                                        <p className="text-xs text-muted-foreground line-clamp-2">
                                                            {t.description}
                                                        </p>
                                                    </CardContent>
                                                </Card>
                                            ))}
                                        </div>
                                    </DialogContent>
                                </Dialog>

                                {/* Size Selector */}
                                <Select value={selectedSize} onValueChange={setSelectedSize}>
                                    <SelectTrigger className="w-[100px] h-10">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent>
                                        <SelectItem value="1:1">1:1</SelectItem>
                                        <SelectItem value="16:9">16:9</SelectItem>
                                        <SelectItem value="9:16">9:16</SelectItem>
                                        <SelectItem value="4:3">4:3</SelectItem>
                                    </SelectContent>
                                </Select>

                                <Button
                                    onClick={() => handleGenerate(false)}
                                    disabled={isGenerating || !prompt.trim()}
                                    size="default"
                                    className="ml-auto"
                                >
                                    {isGenerating ? (
                                        <>
                                            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                                            Creating...
                                        </>
                                    ) : (
                                        <>
                                            <Sparkles className="w-4 h-4 mr-2" />
                                            Create
                                        </>
                                    )}
                                </Button>
                            </div>

                            {/* Uploaded Images Preview */}
                            {uploadedFiles.length > 0 && (
                                <div className="mb-4">
                                    <p className="text-sm text-slate-600 mb-2">
                                        Reference Images ({uploadedFiles.length}/3)
                                    </p>
                                    <div className="flex gap-2">
                                        {uploadedFiles.map((file, index) => (
                                            <div key={index} className="relative group">
                                                <img
                                                    src={inputImages[index]}
                                                    alt={file.name}
                                                    className="w-20 h-20 object-cover rounded-lg border-2 border-slate-200"
                                                />
                                                <button
                                                    onClick={() => removeInputImage(index)}
                                                    className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-1 opacity-0 group-hover:opacity-100 transition-opacity"
                                                >
                                                    <CloseIcon className="w-3 h-3" />
                                                </button>
                                                <p className="text-xs text-slate-500 mt-1 truncate w-20">
                                                    {file.name}
                                                </p>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* Prompt Input */}
                            <Input
                                placeholder={
                                    template.workflow.prompt_placeholder ||
                                    'Enter your prompt...'
                                }
                                value={prompt}
                                onChange={(e) => setPrompt(e.target.value)}
                                onKeyDown={(e) => {
                                    if (e.key === 'Enter' && !isGenerating) {
                                        handleGenerate(false)
                                    }
                                }}
                                className="w-full"
                                disabled={isGenerating}
                            />
                        </CardContent>
                    </Card>

                    {/* Template Prompt Display */}
                    <Card className="mb-6">
                        <CardContent className="p-4">
                            <div className="flex items-start justify-between gap-4">
                                <div className="flex-1">
                                    <div className="flex items-center gap-2 mb-2">
                                        <Copy className="h-4 w-4 text-muted-foreground" />
                                        <span className="text-sm font-semibold text-slate-700">Prompt</span>
                                    </div>
                                    <p className="text-sm text-slate-600 leading-relaxed">
                                        {template.workflow.prompt_template}
                                    </p>
                                </div>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => {
                                        navigator.clipboard.writeText(template.workflow.prompt_template)
                                        toast.success('Prompt copied to clipboard!')
                                    }}
                                >
                                    <Copy className="h-4 w-4" />
                                </Button>
                            </div>
                        </CardContent>
                    </Card>

                    {/* Generated Image Preview */}
                    {generatedImage && (
                        <Card className="mb-8">
                            <CardContent className="pt-6">
                                <div className="max-w-2xl mx-auto">
                                    <div className="aspect-square bg-gradient-to-br from-gray-100 to-gray-200 dark:from-gray-800 dark:to-gray-900 rounded-lg overflow-hidden mb-4">
                                        <img
                                            src={generatedImage.url}
                                            alt={generatedImage.original_prompt}
                                            className="w-full h-full object-cover"
                                        />
                                    </div>

                                    {/* Action Buttons */}
                                    <div className="grid grid-cols-2 gap-3">
                                        <Button
                                            onClick={handleRegenerate}
                                            disabled={isGenerating}
                                            variant="outline"
                                            size="lg"
                                        >
                                            <RotateCw className="w-4 h-4 mr-2" />
                                            Regenerate
                                        </Button>
                                        <Button
                                            onClick={handleDownload}
                                            disabled={isGenerating}
                                            size="lg"
                                        >
                                            <Download className="w-4 h-4 mr-2" />
                                            Download
                                        </Button>
                                    </div>

                                    <p className="text-sm text-muted-foreground text-center mt-4">
                                        {generatedImage.original_prompt}
                                    </p>
                                </div>
                            </CardContent>
                        </Card>
                    )}

                    {/* Gallery Section */}
                    <div className="mb-4 flex items-center justify-between">
                        <h2 className="text-2xl font-semibold flex items-center gap-2">
                            <ImageIcon className="w-6 h-6" />
                            Gallery
                            {gallery && gallery.total_count > 0 && (
                                <span className="text-muted-foreground text-lg">
                                    ({gallery.total_count} assets)
                                </span>
                            )}
                        </h2>
                    </div>

                    {gallery && gallery.assets.length > 0 ? (
                        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                            {gallery.assets.map((asset) => (
                                <Card
                                    key={asset.id}
                                    className="overflow-hidden hover:shadow-lg transition-shadow cursor-pointer"
                                    onClick={() => {
                                        toast.info('Asset details', {
                                            description: asset.original_prompt,
                                        })
                                    }}
                                >
                                    <div className="aspect-square bg-gradient-to-br from-gray-100 to-gray-200 dark:from-gray-800 dark:to-gray-900 relative">
                                        <img
                                            src={`/api/serve_file?file_path=${asset.file_path}`}
                                            alt={asset.original_prompt}
                                            className="w-full h-full object-cover"
                                            loading="lazy"
                                        />
                                    </div>
                                    <CardContent className="p-3">
                                        <p className="text-sm text-muted-foreground line-clamp-2">
                                            {asset.original_prompt}
                                        </p>
                                        <p className="text-xs text-muted-foreground mt-1">
                                            {new Date(asset.created_at).toLocaleDateString()}
                                        </p>
                                    </CardContent>
                                </Card>
                            ))}
                        </div>
                    ) : (
                        <Card className="p-12 text-center">
                            <ImageIcon className="w-16 h-16 mx-auto text-muted-foreground mb-4 opacity-50" />
                            <h3 className="text-xl font-semibold mb-2">No assets yet</h3>
                            <p className="text-muted-foreground mb-6">
                                Start by generating your first 3D asset above!
                            </p>
                        </Card>
                    )}
                </div>
            </div>
        </div>
    )
}
