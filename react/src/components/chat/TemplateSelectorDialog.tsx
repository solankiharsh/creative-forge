import { Dialog, DialogContent, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Template } from '@/api/template'
import { Sparkles, Loader2, X } from 'lucide-react'
import { useState } from 'react'
import { cn } from '@/lib/utils'
import { motion } from 'motion/react'

interface TemplateSelectorDialogProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    templates: Template[]
    templatesLoading: boolean
    selectedTemplate: Template | null
    onSelectTemplate: (template: Template | null) => void
}

export default function TemplateSelectorDialog({
    open,
    onOpenChange,
    templates,
    templatesLoading,
    selectedTemplate,
    onSelectTemplate,
}: TemplateSelectorDialogProps) {
    const [activeTab, setActiveTab] = useState<'featured' | 'my'>('featured')

    // Filter templates by type
    const featuredTemplates = templates.filter((t) => !t.id.startsWith('user_'))
    const myTemplates = templates.filter((t) => t.id.startsWith('user_'))

    const displayTemplates = activeTab === 'featured' ? featuredTemplates : myTemplates

    const handleTemplateSelect = (template: Template) => {
        onSelectTemplate(template)
        onOpenChange(false)
    }

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="max-w-4xl max-h-[85vh] p-0 gap-0 overflow-hidden">
                {/* Header */}
                <div className="flex items-center justify-between p-6 border-b">
                    <DialogTitle className="text-xl font-semibold">Select Template</DialogTitle>
                    <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        onClick={() => onOpenChange(false)}
                    >
                        <X className="h-4 w-4" />
                    </Button>
                </div>

                {/* Tabs */}
                <div className="flex items-center gap-4 px-6 pt-4">
                    <Button
                        variant={activeTab === 'featured' ? 'default' : 'ghost'}
                        size="sm"
                        onClick={() => setActiveTab('featured')}
                        className="flex items-center gap-2"
                    >
                        <Sparkles className="h-4 w-4" />
                        Featured
                    </Button>
                    <Button
                        variant={activeTab === 'my' ? 'default' : 'ghost'}
                        size="sm"
                        onClick={() => setActiveTab('my')}
                        className="flex items-center gap-2"
                    >
                        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                        </svg>
                        My
                    </Button>
                </div>

                {/* Content */}
                <ScrollArea className="flex-1 p-6 max-h-[calc(85vh-140px)]">
                    {templatesLoading ? (
                        <div className="flex items-center justify-center h-40">
                            <Loader2 className="h-8 w-8 animate-spin text-primary" />
                        </div>
                    ) : displayTemplates.length === 0 ? (
                        <div className="flex flex-col items-center justify-center h-40 text-muted-foreground">
                            <Sparkles className="h-12 w-12 mb-2 opacity-20" />
                            <p className="text-sm">
                                {activeTab === 'my'
                                    ? 'No custom templates yet'
                                    : 'No templates available'}
                            </p>
                        </div>
                    ) : (
                        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
                            {displayTemplates.map((template, index) => (
                                <motion.div
                                    key={template.id}
                                    initial={{ opacity: 0, scale: 0.95 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    transition={{ duration: 0.2, delay: index * 0.03 }}
                                    className={cn(
                                        "group relative bg-white rounded-xl overflow-hidden border-2 cursor-pointer transition-all duration-200",
                                        selectedTemplate?.id === template.id
                                            ? "border-primary ring-2 ring-primary/20"
                                            : "border-gray-200 hover:border-gray-300 hover:shadow-lg"
                                    )}
                                    onClick={() => handleTemplateSelect(template)}
                                >
                                    {/* Template Image */}
                                    <div className="aspect-square bg-gradient-to-br from-gray-50 to-gray-100 flex items-center justify-center overflow-hidden relative">
                                        {template.thumbnail ? (
                                            <img
                                                src={template.thumbnail}
                                                alt={template.name}
                                                className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
                                                onError={(e) => {
                                                    e.currentTarget.style.display = 'none'
                                                }}
                                            />
                                        ) : (
                                            <div className="w-full h-full bg-gradient-to-br from-orange-500 via-red-500 to-pink-500 flex items-center justify-center">
                                                <Sparkles className="w-12 h-12 text-white/80" />
                                            </div>
                                        )}

                                        {/* Selected Indicator */}
                                        {selectedTemplate?.id === template.id && (
                                            <div className="absolute inset-0 bg-primary/10 flex items-center justify-center">
                                                <div className="bg-primary text-primary-foreground rounded-full p-2">
                                                    <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                                                    </svg>
                                                </div>
                                            </div>
                                        )}
                                    </div>

                                    {/* Template Info */}
                                    <div className="p-3">
                                        <h3 className="font-semibold text-sm line-clamp-1">
                                            {template.name}
                                        </h3>
                                    </div>
                                </motion.div>
                            ))}
                        </div>
                    )}
                </ScrollArea>

                {/* Footer */}
                {selectedTemplate && (
                    <div className="flex items-center justify-between p-4 border-t bg-gray-50">
                        <div className="flex flex-col">
                            <p className="text-sm font-medium">{selectedTemplate.name}</p>
                            <p className="text-xs text-muted-foreground">{selectedTemplate.description}</p>
                        </div>
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={() => {
                                onSelectTemplate(null)
                                onOpenChange(false)
                            }}
                        >
                            Clear
                        </Button>
                    </div>
                )}
            </DialogContent>
        </Dialog>
    )
}

