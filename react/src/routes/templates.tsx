import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { Sparkles, Trash2, FileText, Plus } from 'lucide-react'
import TopMenu from '@/components/TopMenu'
import { motion, AnimatePresence } from 'motion/react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/contexts/AuthContext'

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
            const response = await fetch('/api/templates/list_templates')
            if (!response.ok) {
                throw new Error('Failed to fetch templates')
            }
            const data = await response.json()
            return data as Template[]
        },
        staleTime: 5 * 60 * 1000, // 5 minutes
        refetchOnWindowFocus: true, // Auto-refresh on window focus
        refetchOnMount: true, // Always fetch on mount
    })

    const deleteMutation = useMutation({
        mutationFn: async (templateId: string) => {
            const response = await fetch(`/api/templates/${templateId}`, {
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

    // Filter for featured and public templates
    const featuredTemplates = templates.filter(t => !t.id.startsWith('user_'))
    const publicTemplates = templates.filter(t => t.is_public && !t.id.startsWith('user_'))

    const renderTemplateCard = (template: Template, index: number) => (
        <motion.div
            key={template.id}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.5, delay: index * 0.05 }}
            whileHover={{
                scale: 1.05,
                y: -8,
                transition: { duration: 0.3, ease: "easeOut" }
            }}
            className="border border-gray-200 rounded-xl cursor-pointer hover:border-gray-300 transition-all duration-300 hover:shadow-2xl relative group overflow-hidden bg-white"
            onClick={() => handleTemplateClick(template.id)}
        >
            {/* Creator badge */}
            {template.creator && (
                <div className="absolute top-3 right-3 z-10 bg-gray-900 text-white text-xs px-3 py-1 rounded-full font-medium">
                    {template.creator}
                </div>
            )}

            {/* Delete button for user templates */}
            {template.id.startsWith('user_') && (
                <Button
                    variant="destructive"
                    size="icon"
                    className="absolute top-3 left-3 z-10 opacity-0 group-hover:opacity-100 transition-opacity h-8 w-8"
                    onClick={(e) => handleDeleteTemplate(template.id, e)}
                >
                    <Trash2 className="h-4 w-4" />
                </Button>
            )}

            {template.thumbnail ? (
                <img
                    src={template.thumbnail}
                    alt={template.name}
                    className="w-full h-56 object-cover"
                />
            ) : (
                <div className="w-full h-56 bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center">
                    <Sparkles className="w-12 h-12 text-white/90" />
                </div>
            )}

            <div className="p-4">
                <h3 className="text-lg font-bold text-gray-900">{template.name}</h3>
            </div>
        </motion.div>
    )

    return (
        <div className='flex flex-col h-screen bg-gray-50'>
            <ScrollArea className='h-full'>
                <TopMenu />

                <div className="max-w-[1400px] mx-auto px-8 py-8">
                    {/* My Templates Section */}
                    <div className="mb-12">
                        <div className="flex items-center justify-between mb-6">
                            <div className="flex items-center gap-3">
                                <FileText className="w-6 h-6" />
                                <h2 className="text-2xl font-bold">My Templates</h2>
                            </div>
                            <Button
                                onClick={handleCreateTemplate}
                                className="gap-2 bg-gray-900 hover:bg-gray-800"
                            >
                                <Plus className="h-4 w-4" />
                                Create Template
                            </Button>
                        </div>

                        {isLoading ? (
                            <div className="grid grid-cols-4 gap-6">
                                {[1, 2, 3, 4].map((i) => (
                                    <div key={i} className="h-80 animate-pulse bg-gray-200 rounded-xl" />
                                ))}
                            </div>
                        ) : myTemplates.length === 0 ? (
                            <div className="border-2 border-dashed border-gray-300 rounded-2xl py-20 flex flex-col items-center justify-center">
                                <FileText className="w-16 h-16 text-gray-400 mb-4" />
                                <h3 className="text-xl font-semibold text-gray-900 mb-2">No templates yet</h3>
                                <p className="text-gray-600 mb-6">Create your first template to start your AI journey</p>
                                <Button onClick={handleCreateTemplate} className="gap-2 bg-gray-900 hover:bg-gray-800">
                                    <Plus className="h-4 w-4" />
                                    Create Now
                                </Button>
                            </div>
                        ) : (
                            <div className="grid grid-cols-4 gap-6">
                                {myTemplates.map((template, index) => renderTemplateCard(template, index))}
                            </div>
                        )}
                    </div>

                    {/* Discover Section */}
                    <div>
                        <div className="flex items-center gap-3 mb-6">
                            <Sparkles className="w-6 h-6" />
                            <h2 className="text-2xl font-bold">Discover</h2>
                        </div>

                        <Tabs defaultValue="featured" className="w-full">
                            <div className="flex justify-center mb-8">
                                <TabsList className="inline-flex h-11 items-center justify-center rounded-lg bg-gray-100 p-1">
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
                                    <div className="grid grid-cols-4 gap-6 pb-10">
                                        {[1, 2, 3, 4].map((i) => (
                                            <div key={i} className="h-80 animate-pulse bg-gray-200 rounded-xl" />
                                        ))}
                                    </div>
                                ) : (
                                    <motion.div
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ duration: 0.3 }}
                                        className="grid grid-cols-4 gap-6 pb-10"
                                    >
                                        {featuredTemplates.map((template, index) =>
                                            renderTemplateCard(template, index)
                                        )}
                                    </motion.div>
                                )}
                            </TabsContent>

                            <TabsContent value="public" className="mt-0">
                                {isLoading ? (
                                    <div className="grid grid-cols-4 gap-6 pb-10">
                                        {[1, 2, 3, 4].map((i) => (
                                            <div key={i} className="h-80 animate-pulse bg-gray-200 rounded-xl" />
                                        ))}
                                    </div>
                                ) : (
                                    <motion.div
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ duration: 0.3 }}
                                        className="grid grid-cols-4 gap-6 pb-10"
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
