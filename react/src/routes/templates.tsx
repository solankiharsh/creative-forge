import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { Sparkles, Trash2, RefreshCcw } from 'lucide-react'
import TopMenu from '@/components/TopMenu'
import { motion, AnimatePresence } from 'motion/react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'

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
    const { t } = useTranslation()
    const queryClient = useQueryClient()

    const { data: templates = [], isLoading, refetch } = useQuery({
        queryKey: ['templates'],
        queryFn: async () => {
            console.log('🔍 Fetching templates...')
            const response = await fetch('/api/templates/list_templates')
            console.log('📡 Response status:', response.status)
            if (!response.ok) {
                console.error('❌ Failed to fetch templates:', response.status)
                throw new Error('Failed to fetch templates')
            }
            const data = await response.json()
            console.log('✅ Templates received:', data)
            return data as Template[]
        },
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
            refetch()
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
        e.stopPropagation() // Prevent triggering the card click

        if (window.confirm(t('templates:deleteConfirm', 'Are you sure you want to delete this template?'))) {
            deleteMutation.mutate(templateId)
        }
    }

    return (
        <div className='flex flex-col h-screen'>
            <ScrollArea className='h-full'>
                <TopMenu />

                {/* Explore Section - matching Jaaz layout */}
                <div className="flex flex-col px-10 mt-10 gap-4 select-none max-w-[1200px] mx-auto">
                    <div className="flex items-center justify-between">
                        <motion.span
                            className="text-2xl font-bold"
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5 }}
                        >
                            {t('templates:explore', 'Explore')}
                        </motion.span>
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={() => {
                                queryClient.invalidateQueries({ queryKey: ['templates'] })
                                refetch()
                                toast.info('Refreshing templates...')
                            }}
                            className="gap-2"
                        >
                            <RefreshCcw className="h-4 w-4" />
                            Refresh
                        </Button>
                    </div>

                    <AnimatePresence>
                        {isLoading ? (
                            <div className="grid grid-cols-4 gap-4 w-full pb-10">
                                {[1, 2, 3, 4].map((i) => (
                                    <div key={i} className="h-64 animate-pulse bg-primary/10 rounded-xl" />
                                ))}
                            </div>
                        ) : templates.length === 0 ? (
                            <div className="flex items-center justify-center h-64 text-muted-foreground">
                                {t('templates:noTemplates', 'No templates available')}
                            </div>
                        ) : (
                            <div className="grid grid-cols-4 gap-4 w-full pb-10">
                                {templates.map((template, index) => (
                                    <motion.div
                                        key={template.id}
                                        initial={{ opacity: 0 }}
                                        animate={{ opacity: 1 }}
                                        transition={{ duration: 0.5, delay: index * 0.1 }}
                                        className="border border-primary/20 rounded-xl cursor-pointer hover:border-primary/40 transition-all duration-300 hover:shadow-md hover:bg-primary/5 active:scale-99 relative group"
                                        onClick={() => handleTemplateClick(template.id)}
                                    >
                                        {/* Delete button for user-created templates */}
                                        {template.id.startsWith('user_') && (
                                            <Button
                                                variant="destructive"
                                                size="icon"
                                                className="absolute top-2 right-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity h-8 w-8"
                                                onClick={(e) => handleDeleteTemplate(template.id, e)}
                                            >
                                                <Trash2 className="h-4 w-4" />
                                            </Button>
                                        )}

                                        <div className="p-3 flex flex-col gap-2">
                                            {template.thumbnail ? (
                                                <img
                                                    src={template.thumbnail}
                                                    alt={template.name}
                                                    className="w-full h-40 object-cover rounded-lg"
                                                />
                                            ) : (
                                                <div className="w-full h-40 bg-gradient-to-br from-orange-500 to-red-500 rounded-lg flex items-center justify-center">
                                                    <Sparkles className="w-10 h-10 text-white/90" />
                                                </div>
                                            )}
                                            <div className="flex flex-col">
                                                <h3 className="text-lg font-bold">{template.name}</h3>
                                                <p className="text-sm text-gray-500 line-clamp-2">
                                                    {template.description || t('templates:noDescription', 'No description')}
                                                </p>
                                                {template.category && (
                                                    <span className="text-xs text-muted-foreground mt-1">
                                                        {template.category}
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                    </motion.div>
                                ))}
                            </div>
                        )}
                    </AnimatePresence>
                </div>
            </ScrollArea>
        </div>
    )
}
