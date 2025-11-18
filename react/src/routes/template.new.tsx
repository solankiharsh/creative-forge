import { useState, useEffect } from 'react'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { ArrowLeft, FileText, Upload, Info, CircleCheck } from 'lucide-react'
import { MiniNavbar } from '@/components/ui/mini-navbar'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { Card, CardContent } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { toast } from 'sonner'
import { useQueryClient } from '@tanstack/react-query'

export const Route = createFileRoute('/template/new')({
    component: CreateTemplatePage,
})

interface ModelInfo {
    provider: string
    model?: string
    id?: string
    type: string
}

interface Tag {
    id: string
    name: string
}

function CreateTemplatePage() {
    const navigate = useNavigate()
    const queryClient = useQueryClient()
    const [templateName, setTemplateName] = useState('')
    const [selectedModel, setSelectedModel] = useState('')
    const [promptPlaceholder, setPromptPlaceholder] = useState('')
    const [coverImage, setCoverImage] = useState<string | null>(null)
    const [visibility, setVisibility] = useState('public')
    const [tags, setTags] = useState<Tag[]>([])
    const [tagInput, setTagInput] = useState('')
    const [promptContent, setPromptContent] = useState('')
    const [isSubmitting, setIsSubmitting] = useState(false)
    const [models, setModels] = useState<ModelInfo[]>([])
    const [modelType, setModelType] = useState<'image' | 'video'>('image')

    useEffect(() => {
        // Fetch available image and video models from tools API
        const fetchModels = async () => {
            try {
                const response = await fetch('/api/list_tools')
                if (response.ok) {
                    const allModels = await response.json()
                    setModels(allModels)
                }
            } catch (error) {
                console.error('Error fetching models:', error)
            }
        }
        fetchModels()
    }, [])

    // Filter models by selected type
    const filteredModels = models.filter(m => m.type === modelType)

    const handleCoverUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0]
        if (!file) return

        if (file.size > 5 * 1024 * 1024) {
            toast.error('Cover image must be less than 5MB')
            return
        }

        const reader = new FileReader()
        reader.onloadend = () => {
            setCoverImage(reader.result as string)
        }
        reader.readAsDataURL(file)
        toast.success('Cover image uploaded')
    }

    const handleAddTag = () => {
        const trimmedTag = tagInput.trim()
        if (!trimmedTag) return

        if (tags.find(t => t.name.toLowerCase() === trimmedTag.toLowerCase())) {
            toast.error('Tag already exists')
            return
        }

        setTags([...tags, { id: Date.now().toString(), name: trimmedTag }])
        setTagInput('')
    }

    const handleRemoveTag = (tagId: string) => {
        setTags(tags.filter(t => t.id !== tagId))
    }

    const handleSubmit = async () => {
        // Validation
        if (!templateName.trim()) {
            toast.error('Please enter a template name')
            return
        }
        if (!selectedModel) {
            toast.error('Please select a model')
            return
        }
        if (!promptContent.trim()) {
            toast.error('Please enter prompt content')
            return
        }

        setIsSubmitting(true)

        try {
            // Find the selected model details
            const selectedModelInfo = models.find(m => m.id === selectedModel)
            if (!selectedModelInfo) {
                toast.error('Invalid model selection')
                return
            }

            const templateData = {
                name: templateName,
                description: promptPlaceholder || 'Custom template',
                category: tags.length > 0 ? tags[0].name : 'Custom',
                model: selectedModelInfo.id,
                provider: selectedModelInfo.provider,
                thumbnail: coverImage || undefined,
                workflow: {
                    prompt_template: promptContent,
                    prompt_placeholder: promptPlaceholder || 'Enter your prompt...',
                    negative_prompt: '',
                },
                is_public: visibility === 'public',
                tags: tags.map(t => t.name),
                model_type: modelType, // Add model type to template data
            }

            const response = await fetch('/api/templates/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(templateData),
            })

            if (!response.ok) {
                const error = await response.json()
                throw new Error(error.detail || 'Failed to create template')
            }

            const result = await response.json()

            // Invalidate the templates cache to force refetch
            queryClient.invalidateQueries({ queryKey: ['templates'] })

            toast.success('Template created successfully!')
            navigate({ to: '/templates' })
        } catch (error) {
            console.error('Error creating template:', error)
            toast.error(error instanceof Error ? error.message : 'Failed to create template')
        } finally {
            setIsSubmitting(false)
        }
    }

    return (
        <div className="min-h-screen bg-white">
            <MiniNavbar />

            <div className="flex items-start justify-center p-10 pt-32">
                <form
                    className="sm:mx-auto sm:max-w-7xl w-full"
                    onSubmit={(e) => {
                        e.preventDefault()
                        handleSubmit()
                    }}
                >
                    {/* Header */}
                    <div className="mb-8 flex items-center justify-between">
                        <h3 className="text-xl font-semibold text-foreground">
                            Create new template
                        </h3>
                        <Button
                            type="button"
                            variant="ghost"
                            onClick={() => navigate({ to: '/templates' })}
                        >
                            <ArrowLeft className="w-4 h-4 mr-2" />
                            Back
                        </Button>
                    </div>

                    <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
                        {/* Main Form Section */}
                        <div className="lg:col-span-7">
                            <div className="space-y-4 md:space-y-6">

                                {/* Template Name */}
                                <div>
                                    <Label htmlFor="template-name" className="font-medium">
                                        Template Name<span className="text-red-500">*</span>
                                    </Label>
                                    <Input
                                        id="template-name"
                                        name="template-name"
                                        placeholder="Please enter template name"
                                        value={templateName}
                                        onChange={(e) => setTemplateName(e.target.value)}
                                        className="mt-2"
                                    />
                                </div>

                                {/* Model Type Selection */}
                                <div>
                                    <Label className="font-medium">
                                        Model Type<span className="text-red-500">*</span>
                                    </Label>
                                    <div className="mt-2 flex gap-2">
                                        <Button
                                            type="button"
                                            variant={modelType === 'image' ? 'default' : 'outline'}
                                            className={`flex-1 ${modelType === 'image' ? 'bg-gray-900 hover:bg-gray-800' : ''}`}
                                            onClick={() => {
                                                setModelType('image')
                                                setSelectedModel('')
                                            }}
                                        >
                                            🖼️ Image
                                        </Button>
                                        <Button
                                            type="button"
                                            variant={modelType === 'video' ? 'default' : 'outline'}
                                            className={`flex-1 ${modelType === 'video' ? 'bg-gray-900 hover:bg-gray-800' : ''}`}
                                            onClick={() => {
                                                setModelType('video')
                                                setSelectedModel('')
                                            }}
                                        >
                                            🎥 Video
                                        </Button>
                                    </div>
                                </div>

                                {/* Model Selection */}
                                <div>
                                    <Label className="font-medium">
                                        Model<span className="text-red-500">*</span>
                                    </Label>
                                    <Select value={selectedModel} onValueChange={setSelectedModel}>
                                        <SelectTrigger className="mt-2">
                                            <SelectValue placeholder="Please select a model" />
                                        </SelectTrigger>
                                        <SelectContent>
                                            {filteredModels.length > 0 ? (
                                                filteredModels.map((model) => (
                                                    <SelectItem
                                                        key={model.id || model.provider}
                                                        value={model.id || ''}
                                                    >
                                                        {model.provider} · {model.id}
                                                    </SelectItem>
                                                ))
                                            ) : (
                                                <SelectItem value="no-models" disabled>
                                                    No {modelType} models available
                                                </SelectItem>
                                            )}
                                        </SelectContent>
                                    </Select>
                                </div>

                                {/* Prompt Placeholder */}
                                <div>
                                    <Label htmlFor="prompt-placeholder" className="font-medium">
                                        Prompt Placeholder
                                    </Label>
                                    <Input
                                        id="prompt-placeholder"
                                        name="prompt-placeholder"
                                        placeholder="Suggesting the kind of prompt the user should input"
                                        value={promptPlaceholder}
                                        onChange={(e) => setPromptPlaceholder(e.target.value)}
                                        className="mt-2"
                                    />
                                </div>

                                {/* Cover Image */}
                                <div>
                                    <Label className="font-medium">Cover</Label>
                                    <div className="mt-2 border-2 border-dashed border-border rounded-lg p-8 text-center hover:border-primary/50 transition-colors bg-background">
                                        {coverImage ? (
                                            <div className="relative inline-block">
                                                <img
                                                    src={coverImage}
                                                    alt="Cover preview"
                                                    className="max-h-48 rounded-lg"
                                                />
                                                <Button
                                                    type="button"
                                                    variant="destructive"
                                                    size="sm"
                                                    className="absolute top-2 right-2"
                                                    onClick={() => setCoverImage(null)}
                                                >
                                                    Remove
                                                </Button>
                                            </div>
                                        ) : (
                                            <label htmlFor="cover-upload" className="cursor-pointer">
                                                <Upload className="w-8 h-8 mx-auto mb-2 text-foreground/50" />
                                                <p className="text-sm text-foreground/80 mb-1 font-medium">Upload</p>
                                                <p className="text-xs text-foreground/60">Max file size: 5MB</p>
                                                <input
                                                    id="cover-upload"
                                                    type="file"
                                                    accept="image/*"
                                                    className="hidden"
                                                    onChange={handleCoverUpload}
                                                />
                                            </label>
                                        )}
                                    </div>
                                </div>

                                {/* Visibility */}
                                <div>
                                    <Label className="font-medium">Visibility</Label>
                                    <Select value={visibility} onValueChange={setVisibility}>
                                        <SelectTrigger className="mt-2">
                                            <SelectValue />
                                        </SelectTrigger>
                                        <SelectContent>
                                            <SelectItem value="public">Public - All users visible</SelectItem>
                                            <SelectItem value="private">Private - Only you</SelectItem>
                                        </SelectContent>
                                    </Select>
                                    <p className="mt-2 text-sm text-foreground/70">
                                        Free users can only create public templates, upgrade subscription to create private templates
                                    </p>
                                </div>

                                {/* Category Tags */}
                                <div>
                                    <Label className="font-medium">Category Tags</Label>
                                    <div className="mt-2 flex gap-2">
                                        <Input
                                            placeholder="Enter tag name"
                                            value={tagInput}
                                            onChange={(e) => setTagInput(e.target.value)}
                                            onKeyDown={(e) => {
                                                if (e.key === 'Enter') {
                                                    e.preventDefault()
                                                    handleAddTag()
                                                }
                                            }}
                                            className="flex-1"
                                        />
                                        <Button type="button" onClick={handleAddTag}>Add</Button>
                                    </div>
                                    {tags.length > 0 && (
                                        <div className="mt-2 flex flex-wrap gap-2">
                                            {tags.map((tag) => (
                                                <div
                                                    key={tag.id}
                                                    className="bg-muted text-foreground px-3 py-1 rounded-full flex items-center gap-2 text-sm border border-border"
                                                >
                                                    {tag.name}
                                                    <button
                                                        type="button"
                                                        onClick={() => handleRemoveTag(tag.id)}
                                                        className="text-muted-foreground hover:text-foreground"
                                                    >
                                                        ×
                                                    </button>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>

                                {/* Prompt Content */}
                                <div>
                                    <Label htmlFor="prompt-content" className="font-medium">
                                        Prompt Content<span className="text-red-500">*</span>
                                    </Label>
                                    <Textarea
                                        id="prompt-content"
                                        name="prompt-content"
                                        placeholder="Please enter prompt content..."
                                        value={promptContent}
                                        onChange={(e) => setPromptContent(e.target.value)}
                                        className="mt-2 min-h-[200px] font-mono text-sm"
                                    />
                                    {/* Prompt Template Usage Guide */}
                                    <div className="mt-4 bg-muted border border-border rounded-lg p-4">
                                        <div className="flex items-start gap-3">
                                            <Info className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
                                            <div className="flex-1">
                                                <h3 className="font-semibold text-foreground mb-2 text-sm">
                                                    Prompt Template Usage Guide:
                                                </h3>
                                                <p className="text-sm text-foreground/80 mb-3 leading-relaxed">
                                                    Use <code className="bg-background px-1.5 py-0.5 rounded border border-border font-mono text-xs text-foreground">{'{{prompt}}'}</code> as a placeholder in your prompt. User input will replace this placeholder.
                                                </p>
                                                <div className="text-sm">
                                                    <p className="font-semibold text-foreground mb-1.5">Example:</p>
                                                    <code className="block bg-background p-3 rounded text-xs border border-border text-foreground/90 font-mono leading-relaxed">
                                                        Create an image about {'{{prompt}}'} for me, with a modern minimalist style and vibrant colors
                                                    </code>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Sidebar Info Card */}
                        <div className="lg:col-span-5">
                            <Card className="bg-background border border-border sticky top-24">
                                <CardContent className="pt-6">
                                    <h4 className="text-base font-semibold text-foreground">
                                        Create powerful AI templates
                                    </h4>
                                    <p className="mt-2 text-sm leading-6 text-foreground/80">
                                        Templates help you standardize your AI workflows and make content creation faster.
                                        Define prompts, select models, and share with your team or the community.
                                    </p>

                                    <div className="mt-6 space-y-5">
                                        <div>
                                            <h5 className="text-sm font-semibold text-foreground mb-2">Template Name</h5>
                                            <p className="text-sm text-foreground/70 leading-relaxed">
                                                Give your template a descriptive name that clearly indicates its purpose.
                                            </p>
                                            <p className="text-sm text-foreground/80 mt-1.5 font-medium">
                                                Example: "Product Photography - E-commerce Style"
                                            </p>
                                        </div>

                                        <div>
                                            <h5 className="text-sm font-semibold text-foreground mb-2">Model Type & Model</h5>
                                            <p className="text-sm text-foreground/70 leading-relaxed">
                                                Choose between image or video generation, then select the specific AI model to use.
                                            </p>
                                            <p className="text-sm text-foreground/80 mt-1.5 font-medium">
                                                Example: Image → Seedream v4, Video → Runway Gen-3
                                            </p>
                                        </div>

                                        <div>
                                            <h5 className="text-sm font-semibold text-foreground mb-2">Prompt Placeholder</h5>
                                            <p className="text-sm text-foreground/70 leading-relaxed">
                                                Suggest what kind of input users should provide when using this template.
                                            </p>
                                            <p className="text-sm text-foreground/80 mt-1.5 font-medium">
                                                Example: "Describe the product you want to photograph"
                                            </p>
                                        </div>

                                        <div>
                                            <h5 className="text-sm font-semibold text-foreground mb-2">Prompt Content</h5>
                                            <p className="text-sm text-foreground/70 leading-relaxed">
                                                Define the base prompt structure. Use <code className="bg-muted px-1.5 py-0.5 rounded text-foreground font-mono text-xs border border-border">{'{{prompt}}'}</code> where user input should be inserted.
                                            </p>
                                            <p className="text-sm text-foreground/80 mt-1.5 font-medium">
                                                Example: "Professional product photo of {'{{prompt}}'}, studio lighting, white background"
                                            </p>
                                        </div>

                                        <div>
                                            <h5 className="text-sm font-semibold text-foreground mb-2">Category Tags</h5>
                                            <p className="text-sm text-foreground/70 leading-relaxed">
                                                Add tags to help users discover your template. Use relevant keywords.
                                            </p>
                                            <p className="text-sm text-foreground/80 mt-1.5 font-medium">
                                                Example: "photography", "e-commerce", "product"
                                            </p>
                                        </div>
                                    </div>

                                    <ul className="mt-6 space-y-2 border-t border-border pt-4">
                                        <li className="flex items-center space-x-2 py-1.5 text-foreground">
                                            <CircleCheck className="h-5 w-5 text-primary flex-shrink-0" />
                                            <span className="text-sm">Reusable prompt templates</span>
                                        </li>
                                        <li className="flex items-center space-x-2 py-1.5 text-foreground">
                                            <CircleCheck className="h-5 w-5 text-primary flex-shrink-0" />
                                            <span className="text-sm">Multiple model support</span>
                                        </li>
                                        <li className="flex items-center space-x-2 py-1.5 text-foreground">
                                            <CircleCheck className="h-5 w-5 text-primary flex-shrink-0" />
                                            <span className="text-sm">Share with team or community</span>
                                        </li>
                                    </ul>
                                </CardContent>
                            </Card>
                        </div>
                    </div>

                    <Separator className="my-10" />
                    <div className="flex items-center justify-end space-x-4">
                        <Button
                            type="button"
                            variant="ghost"
                            onClick={() => navigate({ to: '/templates' })}
                        >
                            Cancel
                        </Button>
                        <Button
                            type="submit"
                            disabled={isSubmitting}
                            className="bg-gray-900 hover:bg-gray-800"
                        >
                            {isSubmitting ? 'Creating...' : 'Create Template'}
                        </Button>
                    </div>
                </form>
            </div>
        </div>
    )
}
