import { useEffect, useState } from 'react'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { Plus, FileText, Sparkles, ArrowRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import TopMenu from '@/components/TopMenu'
import { motion } from 'motion/react'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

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
}

function TemplatesPage() {
    const navigate = useNavigate()
    const [templates, setTemplates] = useState<Template[]>([])
    const [isLoading, setIsLoading] = useState(true)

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
            } finally {
                setIsLoading(false)
            }
        }
        fetchTemplates()
    }, [])

    const handleTemplateClick = (templateId: string) => {
        navigate({ to: '/template/$id', params: { id: templateId } })
    }

    return (
        <div className="min-h-screen bg-slate-50">
            <TopMenu />

            <div className="container mx-auto px-6 py-8">
                {/* Header */}
                <div className="mb-8">
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                            <FileText className="w-8 h-8 text-slate-900" />
                            <h1 className="text-3xl font-bold text-slate-900">My Templates</h1>
                        </div>
                        <Button
                            onClick={() => {/* Create template dialog */ }}
                            className="bg-slate-900 text-white hover:bg-slate-800"
                        >
                            <Plus className="w-4 h-4 mr-2" />
                            Create Template
                        </Button>
                    </div>
                </div>

                {/* Tabs */}
                <Tabs defaultValue="featured" className="w-full">
                    <TabsList className="mb-8 bg-white border border-slate-200">
                        <TabsTrigger value="my" className="gap-2">
                            <FileText className="w-4 h-4" />
                            My Templates
                        </TabsTrigger>
                        <TabsTrigger value="featured" className="gap-2">
                            <Sparkles className="w-4 h-4" />
                            Featured Templates
                        </TabsTrigger>
                        <TabsTrigger value="public" className="gap-2">
                            Public Templates
                        </TabsTrigger>
                    </TabsList>

                    {/* My Templates Tab */}
                    <TabsContent value="my">
                        <div className="bg-white rounded-2xl border border-slate-200 p-12">
                            <div className="text-center max-w-md mx-auto">
                                <FileText className="w-16 h-16 mx-auto text-slate-300 mb-4" />
                                <h3 className="text-xl font-semibold text-slate-900 mb-2">
                                    No templates yet
                                </h3>
                                <p className="text-slate-600 mb-6">
                                    Create your first template to start your AI journey
                                </p>
                                <Button className="bg-slate-900 text-white hover:bg-slate-800">
                                    <Plus className="w-4 h-4 mr-2" />
                                    Create Now
                                </Button>
                            </div>
                        </div>
                    </TabsContent>

                    {/* Featured Templates Tab */}
                    <TabsContent value="featured">
                        <div className="mb-6">
                            <h2 className="text-xl font-semibold text-slate-900 mb-2 flex items-center gap-2">
                                <Sparkles className="w-5 h-5 text-yellow-500" />
                                Discover
                            </h2>
                        </div>

                        {isLoading ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                                {[1, 2, 3, 4].map((i) => (
                                    <Card key={i} className="h-64 animate-pulse bg-slate-100" />
                                ))}
                            </div>
                        ) : templates.length === 0 ? (
                            <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
                                <Sparkles className="w-16 h-16 mx-auto text-slate-300 mb-4" />
                                <p className="text-slate-600">No templates available</p>
                            </div>
                        ) : (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                                {templates.map((template, index) => (
                                    <motion.div
                                        key={template.id}
                                        initial={{ opacity: 0, y: 20 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ duration: 0.3, delay: index * 0.05 }}
                                        className="group"
                                    >
                                        <Card
                                            className="overflow-hidden cursor-pointer border-slate-200 hover:border-slate-400 hover:shadow-xl transition-all duration-300"
                                            onClick={() => handleTemplateClick(template.id)}
                                        >
                                            {/* Thumbnail with badge */}
                                            <div className="relative aspect-video bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center overflow-hidden">
                                                {template.thumbnail ? (
                                                    <img
                                                        src={template.thumbnail}
                                                        alt={template.name}
                                                        className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                                                    />
                                                ) : (
                                                    <Sparkles className="w-16 h-16 text-white/90 group-hover:scale-110 transition-transform duration-300" />
                                                )}

                                                {/* Badge */}
                                                <div className="absolute top-3 left-3 bg-slate-900 text-white text-xs font-medium px-3 py-1 rounded-full">
                                                    {template.category.split(' ')[0].toLowerCase()}
                                                </div>
                                            </div>

                                            {/* Content */}
                                            <div className="p-4">
                                                <h3 className="text-base font-bold text-slate-900 mb-2 group-hover:text-orange-600 transition-colors">
                                                    {template.name}
                                                </h3>
                                                <p className="text-sm text-slate-600 line-clamp-2 mb-4">
                                                    {template.description}
                                                </p>

                                                <div className="flex items-center justify-between">
                                                    <div className="flex items-center gap-2">
                                                        <span className="px-2 py-1 bg-slate-100 text-slate-700 text-xs font-medium rounded">
                                                            {template.provider}
                                                        </span>
                                                        <span className="text-xs text-slate-500">
                                                            {template.model}
                                                        </span>
                                                    </div>
                                                    <ArrowRight className="w-4 h-4 text-orange-600 group-hover:translate-x-1 transition-transform" />
                                                </div>
                                            </div>
                                        </Card>
                                    </motion.div>
                                ))}
                            </div>
                        )}
                    </TabsContent>

                    {/* Public Templates Tab */}
                    <TabsContent value="public">
                        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
                            <FileText className="w-16 h-16 mx-auto text-slate-300 mb-4" />
                            <h3 className="text-xl font-semibold text-slate-900 mb-2">
                                Public Templates Coming Soon
                            </h3>
                            <p className="text-slate-600">
                                Explore templates shared by the community
                            </p>
                        </div>
                    </TabsContent>
                </Tabs>
            </div>
        </div>
    )
}

