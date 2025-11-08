import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { Sparkles, Trash2, FileText, Plus, ExternalLink } from 'lucide-react'
import { MiniNavbar } from '@/components/ui/mini-navbar'
import { motion, AnimatePresence } from 'motion/react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/contexts/AuthContext'
import { BASE_API_URL } from '@/constants'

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

    // Filter user's own templates
    const myTemplates = templates.filter(t => t.id.startsWith('user_'))
    console.log('👤 My Templates:', myTemplates.length, myTemplates.map(t => t.name))

    // Filter for featured templates (predefined templates only)
    const featuredTemplates = templates.filter(t => !t.id.startsWith('user_'))
    console.log('⭐ Featured Templates:', featuredTemplates.length)

    // Filter for public templates (ALL public templates, including user-created)
    const publicTemplates = templates.filter(t => t.is_public === true)
    console.log('🌐 Public Templates:', publicTemplates.length, publicTemplates.map(t => ({ name: t.name, is_public: t.is_public })))

    const renderTemplateCard = (template: Template, index: number) => (
        <motion.div
            key={template.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2, delay: index * 0.02 }}
            whileHover={{
                scale: 1.03,
                y: -6,
                transition: { duration: 0.2, ease: [0.4, 0, 0.2, 1] }
            }}
            className="border border-gray-200 rounded-xl cursor-pointer hover:border-gray-300 transition-all duration-200 hover:shadow-2xl relative group overflow-hidden bg-white"
            onClick={() => handleTemplateClick(template.id)}
        >
            {/* Hover overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none" />

            {/* Creator badge */}
            {template.creator && (
                <div className="absolute top-2 right-2 z-10 bg-gray-900 text-white text-xs px-2 py-1 rounded-full font-medium">
                    {template.creator}
                </div>
            )}

            {/* Action buttons */}
            <div className="absolute top-2 left-2 z-10 flex gap-2">
                {/* Delete button for user templates */}
                {template.id.startsWith('user_') && (
                    <button
                        className="p-2 bg-red-500 hover:bg-red-600 text-white rounded-lg opacity-0 group-hover:opacity-100 transition-opacity shadow-lg hover:shadow-xl transform hover:scale-110"
                        onClick={(e) => handleDeleteTemplate(template.id, e)}
                        title="Delete template"
                    >
                        <Trash2 className="h-3 w-3" />
                    </button>
                )}

                {/* View template button */}
                <button
                    className="p-2 bg-white hover:bg-gray-100 text-gray-800 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity shadow-lg hover:shadow-xl transform hover:scale-110"
                    onClick={(e) => {
                        e.stopPropagation()
                        handleTemplateClick(template.id)
                    }}
                    title="View template"
                >
                    <ExternalLink className="h-3 w-3" />
                </button>
            </div>

            {template.thumbnail ? (
                <img
                    src={template.thumbnail}
                    alt={template.name}
                    className="w-full h-48 object-cover"
                />
            ) : (
                <div className="w-full h-48 bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center">
                    <Sparkles className="w-10 h-10 text-white/90" />
                </div>
            )}

            <div className="p-3">
                <h3 className="text-base font-bold text-gray-900">{template.name}</h3>
            </div>
        </motion.div>
    )

    return (
        <div className='flex flex-col h-screen bg-gray-50'>
            <ScrollArea className='h-full'>
                <MiniNavbar />

                <div className="max-w-[1400px] mx-auto px-8 py-6">
                    {/* My Templates Section - Compact */}
                    <div className="mb-8">
                        <div className="flex items-center justify-between mb-4">
                            <div className="flex items-center gap-3">
                                <FileText className="w-5 h-5" />
                                <h2 className="text-xl font-bold">My Templates</h2>
                            </div>
                            <Button
                                onClick={handleCreateTemplate}
                                size="sm"
                                className="gap-2 bg-gray-900 hover:bg-gray-800 h-9"
                            >
                                <Plus className="h-4 w-4" />
                                Create Template
                            </Button>
                        </div>

                        {isLoading ? (
                            <div className="grid grid-cols-4 gap-4">
                                {[1, 2, 3, 4].map((i) => (
                                    <div key={i} className="h-64 animate-pulse bg-gray-200 rounded-xl" />
                                ))}
                            </div>
                        ) : myTemplates.length === 0 ? (
                            <div className="border-2 border-dashed border-gray-300 rounded-2xl py-12 flex flex-col items-center justify-center">
                                <FileText className="w-12 h-12 text-gray-400 mb-3" />
                                <h3 className="text-lg font-semibold text-gray-900 mb-1">No templates yet</h3>
                                <p className="text-sm text-gray-600 mb-4">Create your first template to start your AI journey</p>
                                <Button onClick={handleCreateTemplate} size="sm" className="gap-2 bg-gray-900 hover:bg-gray-800">
                                    <Plus className="h-4 w-4" />
                                    Create Now
                                </Button>
                            </div>
                        ) : (
                            <div className="grid grid-cols-4 gap-4">
                                {myTemplates.slice(0, 4).map((template, index) => renderTemplateCard(template, index))}
                            </div>
                        )}
                    </div>

                    {/* Discover Section - Compact */}
                    <div>
                        <div className="flex items-center gap-3 mb-4">
                            <Sparkles className="w-5 h-5" />
                            <h2 className="text-xl font-bold">Discover</h2>
                        </div>

                        <Tabs defaultValue="featured" className="w-full">
                            <div className="flex justify-center mb-6">
                                <TabsList className="inline-flex h-10 items-center justify-center rounded-lg bg-gray-100 p-1">
                                    <TabsTrigger
                                        value="featured"
                                        className="inline-flex items-center justify-center whitespace-nowrap rounded-md px-6 py-2 text-sm font-medium ring-offset-background transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 data-[state=active]:bg-white data-[state=active]:text-gray-900 data-[state=active]:shadow-sm"
                                    >
                                        ⭐ Featured Templates
                                    </TabsTrigger>
                                    <TabsTrigger
                                        value="public"
                                        className="inline-flex items-center justify-center whitespace-nowrap rounded-md px-6 py-2 text-sm font-medium ring-offset-background transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 data-[state=active]:bg-white data-[state=active]:text-gray-900 data-[state=active]:shadow-sm"
                                    >
                                        🌐 Public Templates
                                    </TabsTrigger>
                                </TabsList>
                            </div>

                            <TabsContent value="featured" className="mt-0">
                                {isLoading ? (
                                    <div className="grid grid-cols-4 gap-4 pb-6">
                                        {[1, 2, 3, 4].map((i) => (
                                            <div key={i} className="h-64 animate-pulse bg-gray-200 rounded-xl" />
                                        ))}
                                    </div>
                                ) : (
                                    <motion.div
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ duration: 0.3 }}
                                        className="grid grid-cols-4 gap-4 pb-6"
                                    >
                                        {featuredTemplates.map((template, index) =>
                                            renderTemplateCard(template, index)
                                        )}
                                    </motion.div>
                                )}
                            </TabsContent>

                            <TabsContent value="public" className="mt-0">
                                {isLoading ? (
                                    <div className="grid grid-cols-4 gap-4 pb-6">
                                        {[1, 2, 3, 4].map((i) => (
                                            <div key={i} className="h-64 animate-pulse bg-gray-200 rounded-xl" />
                                        ))}
                                    </div>
                                ) : (
                                    <motion.div
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ duration: 0.3 }}
                                        className="grid grid-cols-4 gap-4 pb-6"
                                    >
                                        {publicTemplates.map((template, index) =>
                                            renderTemplateCard(template, index)
                                        )}
                                    </motion.div>
                                )}
                            </TabsContent>
                        </Tabs>
                    </div>
                </div>
            </ScrollArea>
        </div>
    )
}
