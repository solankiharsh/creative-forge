import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { FileText, Plus } from 'lucide-react'
import { MiniNavbar } from '@/components/ui/mini-navbar'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/contexts/AuthContext'
import { BASE_API_URL } from '@/constants'
import { Hero } from '@/components/ui/animated-hero'
import GenerativeArtGallery from '@/components/ui/generative-art-gallery'
import { FilterBadge } from '@/components/ui/filter-badge'
import { useState, useMemo } from 'react'

export const Route = createFileRoute('/templates')({
    component: TemplatesPage,
})

interface Template {
    id: string
    name: string
    description: string
    category: string
    model: string
    provider: string
    thumbnail?: string
    creator?: string
    is_public?: boolean
}

function TemplatesPage() {
    const navigate = useNavigate()
    const { t } = useTranslation()
    const queryClient = useQueryClient()
    const { user } = useAuth()
    const [activeTab, setActiveTab] = useState<'my' | 'featured' | 'public'>('my')
    const [selectedCategories, setSelectedCategories] = useState<string[]>([])

    const { data: templates = [], isLoading } = useQuery({
        queryKey: ['templates'],
        queryFn: async () => {
            console.log('🔄 Fetching templates...')
            const response = await fetch(`${BASE_API_URL}/api/templates/list_templates`)
            if (!response.ok) {
                throw new Error('Failed to fetch templates')
            }
            const data = await response.json()
            console.log('✅ Templates fetched:', data.length, 'templates')
            console.log('📋 Template IDs:', data.map((t: Template) => ({ id: t.id, name: t.name, is_public: t.is_public })))
            return data as Template[]
        },
        staleTime: 5 * 60 * 1000, // 5 minutes
        refetchOnWindowFocus: true, // Auto-refresh on window focus
        refetchOnMount: true, // Always fetch on mount
    })

    const deleteMutation = useMutation({
        mutationFn: async (templateId: string) => {
            const response = await fetch(`${BASE_API_URL}/api/templates/${templateId}`, {
                method: 'DELETE',
            })
            if (!response.ok) throw new Error('Failed to delete template')
            return response.json()
        },
        onSuccess: () => {
            toast.success(t('templates:deleteSuccess', 'Template deleted successfully'))
            queryClient.invalidateQueries({ queryKey: ['templates'] })
        },
        onError: (error: Error) => {
            toast.error(t('templates:deleteError', 'Failed to delete template'), {
                description: error.message,
            })
        },
    })

    const handleTemplateClick = (templateId: string) => {
        navigate({ to: '/template/$id', params: { id: templateId } })
    }

    const handleDeleteTemplate = (templateId: string, e: React.MouseEvent) => {
        e.stopPropagation()
        if (window.confirm(t('templates:deleteConfirm', 'Are you sure you want to delete this template?'))) {
            deleteMutation.mutate(templateId)
        }
    }

    const handleCreateTemplate = () => {
        navigate({ to: '/template/new' })
    }

    // Get all unique categories from templates
    const allCategories = useMemo(() => {
        const categories = new Set<string>()
        templates.forEach(t => {
            if (t.category) categories.add(t.category)
            if (t.provider) categories.add(t.provider)
        })
        return Array.from(categories).sort()
    }, [templates])

    // Filter user's own templates
    const myTemplates = templates.filter(t => t.id.startsWith('user_'))
    console.log('👤 My Templates:', myTemplates.length, myTemplates.map(t => t.name))

    // Filter for featured templates (predefined templates only)
    const featuredTemplates = templates.filter(t => !t.id.startsWith('user_'))
    console.log('⭐ Featured Templates:', featuredTemplates.length)

    // Filter for public templates (ALL public templates, including user-created)
    const publicTemplates = templates.filter(t => t.is_public === true)
    console.log('🌐 Public Templates:', publicTemplates.length, publicTemplates.map(t => ({ name: t.name, is_public: t.is_public })))

    // Get templates based on active tab
    const getTemplatesByTab = (tab: 'my' | 'featured' | 'public') => {
        switch (tab) {
            case 'my':
                return myTemplates
            case 'featured':
                return featuredTemplates
            case 'public':
                return publicTemplates
            default:
                return []
        }
    }

    // Apply category filters
    const applyFilters = (templateList: Template[]) => {
        if (selectedCategories.length === 0) return templateList
        return templateList.filter(t =>
            selectedCategories.includes(t.category) || selectedCategories.includes(t.provider)
        )
    }

    const filteredMyTemplates = applyFilters(myTemplates)
    const filteredFeaturedTemplates = applyFilters(featuredTemplates)
    const filteredPublicTemplates = applyFilters(publicTemplates)

    const handleRemoveCategoryFilter = (category: string) => {
        setSelectedCategories(prev => prev.filter(c => c !== category))
    }

    // Convert templates to gallery items format
    const convertToGalleryItems = (templateList: Template[]) => {
        return templateList.map(template => ({
            id: template.id,
            title: template.name,
            category: template.category || template.provider,
            image: template.thumbnail || 'https://images.unsplash.com/photo-1551288049-bebda4e38f71?q=80&w=400&auto=format&fit=crop',
        }))
    }

    const myTemplatesGallery = convertToGalleryItems(filteredMyTemplates)
    const featuredTemplatesGallery = convertToGalleryItems(filteredFeaturedTemplates)
    const publicTemplatesGallery = convertToGalleryItems(filteredPublicTemplates)

    return (
        <div className='flex flex-col h-screen bg-background'>
            <ScrollArea className='h-full'>
                <MiniNavbar />

                {/* Hero Section with Animated Hero */}
                <div className="w-full pt-32 pb-8 px-8 bg-background">
                    <Hero
                        titles={["collaborative", "intelligent", "powerful", "flexible", "scalable"]}
                        description="Build with infinite canvas. Test with multiple AI models. Collaborate in real-time. Create templates that scale your workflow."
                        onCreateTemplateClick={handleCreateTemplate}
                        onBrowseClick={() => {
                            // Scroll to templates section
                            const templatesSection = document.getElementById('templates-section')
                            if (templatesSection) {
                                templatesSection.scrollIntoView({ behavior: 'smooth' })
                            }
                        }}
                    />
                </div>

                <div className="w-full -mt-[15vh]" id="templates-section">
                    <div className="w-full">
                        {/* Filter Badges as Primary Navigation - Replaces Tabs */}
                        <div className="flex flex-col items-center gap-6 mb-8 pt-16 px-4">
                            <div className="flex flex-wrap items-center gap-2 justify-center max-w-4xl px-4 w-full">
                                {/* View Filter Badges - Clickable to change view */}
                                {/* Active badge: no X icon, just clickable */}
                                {/* Non-active badges: X icon to switch to that view */}
                                <FilterBadge
                                    variant="pill"
                                    label="View"
                                    value="My Templates"
                                    onRemove={activeTab === 'my' ? undefined : () => setActiveTab('my')}
                                    onClick={() => setActiveTab('my')}
                                    className={`cursor-pointer transition-all ${activeTab === 'my'
                                        ? 'bg-primary !text-white border-primary [&_span]:!text-white'
                                        : 'hover:bg-muted !text-foreground [&_span]:!text-foreground'
                                        }`}
                                />
                                <FilterBadge
                                    variant="pill"
                                    label="View"
                                    value="Featured Templates"
                                    onRemove={activeTab === 'featured' ? undefined : () => setActiveTab('featured')}
                                    onClick={() => setActiveTab('featured')}
                                    className={`cursor-pointer transition-all ${activeTab === 'featured'
                                        ? 'bg-primary !text-white border-primary [&_span]:!text-white'
                                        : 'hover:bg-muted !text-foreground [&_span]:!text-foreground'
                                        }`}
                                />
                                <FilterBadge
                                    variant="pill"
                                    label="View"
                                    value="Public Templates"
                                    onRemove={activeTab === 'public' ? undefined : () => setActiveTab('public')}
                                    onClick={() => setActiveTab('public')}
                                    className={`cursor-pointer transition-all ${activeTab === 'public'
                                        ? 'bg-primary !text-white border-primary [&_span]:!text-white'
                                        : 'hover:bg-muted !text-foreground [&_span]:!text-foreground'
                                        }`}
                                />

                                {/* Category Filters */}
                                {selectedCategories.map(category => (
                                    <FilterBadge
                                        key={category}
                                        variant="pill"
                                        label="Category"
                                        value={category}
                                        onRemove={() => handleRemoveCategoryFilter(category)}
                                    />
                                ))}
                            </div>
                        </div>

                        {/* Content based on activeTab */}
                        {activeTab === 'my' && (
                            <div className="mt-8 w-full">
                                {isLoading ? (
                                    <div className="flex items-center justify-center py-32">
                                        <div className="w-8 h-8 border-2 border-muted-foreground/30 border-t-foreground rounded-full animate-spin" />
                                    </div>
                                ) : filteredMyTemplates.length === 0 ? (
                                    <div className="flex flex-col items-center justify-center py-32 text-center">
                                        <FileText className="w-16 h-16 text-muted-foreground mb-4" />
                                        <h3 className="text-xl font-semibold text-foreground mb-2">No templates yet</h3>
                                        <p className="text-muted-foreground mb-6">Create your first template to start your AI journey</p>
                                        <Button onClick={handleCreateTemplate} size="lg" className="gap-2">
                                            <Plus className="h-4 w-4" />
                                            Create Template
                                        </Button>
                                    </div>
                                ) : (
                                    <GenerativeArtGallery
                                        items={myTemplatesGallery}
                                        title="My Templates"
                                        description="Your personal collection of AI-driven templates"
                                        onItemClick={(item) => handleTemplateClick(item.id)}
                                        className="min-h-[60vh]"
                                    />
                                )}
                            </div>
                        )}

                        {activeTab === 'featured' && (
                            <div className="mt-8 w-full">
                                {isLoading ? (
                                    <div className="flex items-center justify-center py-32">
                                        <div className="w-8 h-8 border-2 border-muted-foreground/30 border-t-foreground rounded-full animate-spin" />
                                    </div>
                                ) : filteredFeaturedTemplates.length === 0 ? (
                                    <div className="flex flex-col items-center justify-center py-32 text-center">
                                        <p className="text-muted-foreground text-lg">No featured templates available</p>
                                    </div>
                                ) : (
                                    <GenerativeArtGallery
                                        items={featuredTemplatesGallery}
                                        title="Featured Templates"
                                        description="Handpicked templates to inspire your next project"
                                        onItemClick={(item) => handleTemplateClick(item.id)}
                                        className="min-h-[60vh]"
                                    />
                                )}
                            </div>
                        )}

                        {activeTab === 'public' && (
                            <div className="mt-8 w-full">
                                {isLoading ? (
                                    <div className="flex items-center justify-center py-32">
                                        <div className="w-8 h-8 border-2 border-muted-foreground/30 border-t-foreground rounded-full animate-spin" />
                                    </div>
                                ) : filteredPublicTemplates.length === 0 ? (
                                    <div className="flex flex-col items-center justify-center py-32 text-center">
                                        <p className="text-muted-foreground text-lg">No public templates available</p>
                                    </div>
                                ) : (
                                    <GenerativeArtGallery
                                        items={publicTemplatesGallery}
                                        title="Public Templates"
                                        description="Community-shared templates for everyone to use"
                                        onItemClick={(item) => handleTemplateClick(item.id)}
                                        className="min-h-[60vh]"
                                    />
                                )}
                            </div>
                        )}
                    </div>
                </div>
            </ScrollArea>
        </div>
    )
}
