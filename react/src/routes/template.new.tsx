import { useState, useEffect } from 'react'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { ArrowLeft, FileText, Upload, Info } from 'lucide-react'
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
        <div className="min-h-screen bg-gray-50">
            <MiniNavbar />

            <div className="max-w-4xl mx-auto px-8 py-8">
                {/* Header */}
                <div className="mb-8 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <FileText className="w-8 h-8" />
                        <h1 className="text-3xl font-bold">Create Template</h1>
                    </div>
                    <Button
                        variant="ghost"
                        onClick={() => navigate({ to: '/templates' })}
                    >
                        <ArrowLeft className="w-4 h-4 mr-2" />
                        Back to Template List
                    </Button>
                </div>

                {/* Basic Information Section */}
                <Card className="mb-6">
                    <CardContent className="p-6">
                        <h2 className="text-xl font-bold mb-6">Basic Information</h2>

                        {/* Template Name */}
                        <div className="mb-4">
                            <Label htmlFor="template-name" className="text-sm font-medium mb-2 block">
                                Template Name <span className="text-red-500">*</span>
                            </Label>
                            <Input
                                id="template-name"
                                placeholder="Please enter template name"
                                value={templateName}
                                onChange={(e) => setTemplateName(e.target.value)}
                                className="w-full"
                            />
                        </div>

                        {/* Model Type Selection */}
                        <div className="mb-4">
                            <Label className="text-sm font-medium mb-2 block">
                                Model Type <span className="text-red-500">*</span>
                            </Label>
                            <div className="flex gap-2">
                                <Button
                                    type="button"
                                    variant={modelType === 'image' ? 'default' : 'outline'}
                                    className={`flex-1 ${modelType === 'image' ? 'bg-gray-900 hover:bg-gray-800' : ''}`}
                                    onClick={() => {
                                        setModelType('image')
                                        setSelectedModel('') // Reset model selection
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
                                        setSelectedModel('') // Reset model selection
                                    }}
                                >
                                    🎥 Video
                                </Button>
                            </div>
                        </div>

                        {/* Model Selection */}
                        <div className="mb-4">
                            <Label className="text-sm font-medium mb-2 block">
                                Model <span className="text-red-500">*</span>
                            </Label>
                            <Select value={selectedModel} onValueChange={setSelectedModel}>
                                <SelectTrigger className="w-full">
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
                        <div className="mb-4">
                            <Label htmlFor="prompt-placeholder" className="text-sm font-medium mb-2 block">
                                Prompt Placeholder
                            </Label>
                            <Input
                                id="prompt-placeholder"
                                placeholder="Suggesting the kind of prompt the user should input"
                                value={promptPlaceholder}
                                onChange={(e) => setPromptPlaceholder(e.target.value)}
                                className="w-full"
                            />
                        </div>

                        {/* Cover */}
                        <div className="mb-4">
                            <Label className="text-sm font-medium mb-2 block">Cover</Label>
                            <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-gray-400 transition-colors">
                                {coverImage ? (
                                    <div className="relative inline-block">
                                        <img
                                            src={coverImage}
                                            alt="Cover preview"
                                            className="max-h-48 rounded-lg"
                                        />
                                        <Button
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
                                        <Upload className="w-8 h-8 mx-auto mb-2 text-gray-400" />
                                        <p className="text-sm text-gray-600 mb-1">Upload</p>
                                        <p className="text-xs text-gray-400">Max file size: 5MB</p>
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
                        <div className="mb-4">
                            <Label className="text-sm font-medium mb-2 block">Visibility</Label>
                            <Select value={visibility} onValueChange={setVisibility}>
                                <SelectTrigger className="w-full">
                                    <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="public">Public - All users visible</SelectItem>
                                    <SelectItem value="private">Private - Only you</SelectItem>
                                </SelectContent>
                            </Select>
                            <p className="text-xs text-gray-500 mt-2">
                                Free users can only create public templates, upgrade subscription to create private templates
                            </p>
                        </div>
                    </CardContent>
                </Card>

                {/* Category Tags Section */}
                <Card className="mb-6">
                    <CardContent className="p-6">
                        <h2 className="text-xl font-bold mb-6 flex items-center gap-2">
                            <span>🏷️</span> Category Tags
                        </h2>

                        <div className="flex gap-2 mb-4">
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
                            <Button onClick={handleAddTag}>Add</Button>
                        </div>

                        {tags.length > 0 && (
                            <div className="flex flex-wrap gap-2">
                                {tags.map((tag) => (
                                    <div
                                        key={tag.id}
                                        className="bg-gray-100 text-gray-700 px-3 py-1 rounded-full flex items-center gap-2 text-sm"
                                    >
                                        {tag.name}
                                        <button
                                            onClick={() => handleRemoveTag(tag.id)}
                                            className="text-gray-500 hover:text-gray-700"
                                        >
                                            ×
                                        </button>
                                    </div>
                                ))}
                            </div>
                        )}
                    </CardContent>
                </Card>

                {/* Prompt Content Section */}
                <Card className="mb-6">
                    <CardContent className="p-6">
                        <h2 className="text-xl font-bold mb-6 flex items-center gap-2">
                            <span>⚡</span> Prompt Content
                        </h2>

                        <div className="mb-4">
                            <Label htmlFor="prompt-content" className="text-sm font-medium mb-2 block">
                                Prompt <span className="text-red-500">*</span>
                            </Label>
                            <Textarea
                                id="prompt-content"
                                placeholder="Please enter prompt content..."
                                value={promptContent}
                                onChange={(e) => setPromptContent(e.target.value)}
                                className="w-full min-h-[200px] font-mono text-sm"
                            />
                        </div>

                        {/* Prompt Template Usage Guide */}
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                            <div className="flex items-start gap-2">
                                <Info className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                                <div>
                                    <h3 className="font-semibold text-blue-900 mb-1">
                                        Prompt Template Usage Guide:
                                    </h3>
                                    <p className="text-sm text-blue-800 mb-2">
                                        Use <code className="bg-blue-100 px-1 py-0.5 rounded">{'{{prompt}}'}</code> as a placeholder in your prompt. User input will replace this placeholder.
                                    </p>
                                    <div className="text-sm text-blue-800">
                                        <p className="font-medium mb-1">Example:</p>
                                        <code className="block bg-blue-100 p-2 rounded text-xs">
                                            Create an image about {'{{prompt}}'} for me, with a modern minimalist style and vibrant colors
                                        </code>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </CardContent>
                </Card>

                {/* Submit Button */}
                <div className="flex justify-end">
                    <Button
                        onClick={handleSubmit}
                        disabled={isSubmitting}
                        size="lg"
                        className="bg-gray-900 hover:bg-gray-800 px-8"
                    >
                        {isSubmitting ? 'Creating...' : 'Create Template'}
                    </Button>
                </div>
            </div>
        </div>
    )
}
