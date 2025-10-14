import { useEffect, useState } from 'react'
import { createFileRoute, useParams, useNavigate } from '@tanstack/react-router'
import { Loader2, ArrowLeft, Image as ImageIcon, Sparkles } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { toast } from 'sonner'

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
  workflow: {
    prompt_template: string
    prompt_placeholder?: string
    negative_prompt?: string
  }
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
  const [template, setTemplate] = useState<Template | null>(null)
  const [gallery, setGallery] = useState<GalleryResponse | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isGenerating, setIsGenerating] = useState(false)
  const [prompt, setPrompt] = useState('')

  // Fetch template data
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
    const fetchGallery = async () => {
      try {
        const response = await fetch(`/api/templates/${id}/gallery?limit=50`)
        if (!response.ok) throw new Error('Failed to load gallery')
        const data = await response.json()
        setGallery(data)
      } catch (error) {
        console.error('Error fetching gallery:', error)
      }
    }

    if (template) {
      fetchGallery()
    }
  }, [id, template])

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      toast.error('Please enter a prompt')
      return
    }

    setIsGenerating(true)
    try {
      // Apply template to get formatted prompt
      const applyResponse = await fetch(`/api/templates/${id}/apply`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: prompt.trim() }),
      })

      if (!applyResponse.ok) throw new Error('Failed to apply template')
      const templateConfig = await applyResponse.json()

      toast.success('Generation started!', {
        description: 'Your 3D asset is being generated...',
      })

      // TODO: Trigger actual image generation via your image generation service
      // For now, just show success
      console.log('Template config:', templateConfig)
      
      // Refresh gallery after generation (mock for now)
      setTimeout(() => {
        setPrompt('')
        toast.success('Asset generated!', {
          description: 'Your 3D asset has been created.',
        })
        // Refresh gallery
        fetchGallery()
      }, 3000)
    } catch (error) {
      console.error('Error generating:', error)
      toast.error('Failed to generate asset')
    } finally {
      setIsGenerating(false)
    }
  }

  const fetchGallery = async () => {
    try {
      const response = await fetch(`/api/templates/${id}/gallery?limit=50`)
      if (response.ok) {
        const data = await response.json()
        setGallery(data)
      }
    } catch (error) {
      console.error('Error refreshing gallery:', error)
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
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="border-b bg-card">
        <div className="container mx-auto px-6 py-6">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate({ to: '/' })}
            className="mb-4"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Template List
          </Button>
          
          <div className="flex items-start gap-4">
            <div className="w-32 h-32 bg-gradient-to-br from-red-500 to-orange-500 rounded-lg flex items-center justify-center shadow-lg">
              <Sparkles className="w-16 h-16 text-white" />
            </div>
            
            <div className="flex-1">
              <h1 className="text-3xl font-bold mb-2">{template.name}</h1>
              <p className="text-muted-foreground text-lg mb-3">
                {template.description}
              </p>
              <div className="flex gap-2">
                <span className="px-3 py-1 bg-primary/10 text-primary text-sm font-medium rounded-full">
                  {template.category}
                </span>
                <span className="px-3 py-1 bg-secondary text-secondary-foreground text-sm font-medium rounded-full">
                  {template.provider} · {template.model}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Generation Section */}
      <div className="container mx-auto px-6 py-8">
        <Card className="mb-8">
          <CardContent className="pt-6">
            <h2 className="text-xl font-semibold mb-4">Generate New Asset</h2>
            <div className="flex gap-4">
              <Input
                placeholder={
                  template.workflow.prompt_placeholder ||
                  'Enter your prompt...'
                }
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !isGenerating) {
                    handleGenerate()
                  }
                }}
                className="flex-1"
                disabled={isGenerating}
              />
              <Button
                onClick={handleGenerate}
                disabled={isGenerating || !prompt.trim()}
                size="lg"
              >
                {isGenerating ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 mr-2" />
                    Generate
                  </>
                )}
              </Button>
            </div>
            <p className="text-sm text-muted-foreground mt-2">
              {template.workflow.prompt_placeholder}
            </p>
          </CardContent>
        </Card>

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
                  // TODO: Open full-screen view or add to canvas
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
  )
}

