import { createFileRoute } from '@tanstack/react-router'
import { motion } from 'motion/react'
import { useTranslation } from 'react-i18next'
import TopMenu from '@/components/TopMenu'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { FileText } from 'lucide-react'

export const Route = createFileRoute('/template')({
    component: TemplatePage,
})

function TemplatePage() {
    const { t } = useTranslation()

    // Template data - these would typically come from an API
    const templates = [
        {
            id: 1,
            title: 'Realistic Figure',
            description: 'Generate realistic 3D figures and action figures',
            image: '/api/serve_file?file_path=path/to/realistic-figure.jpg',
            tag: 'nano-banana',
            category: '3D Generation'
        },
        {
            id: 2,
            title: 'Retro Landscape Animation',
            description: 'Create animated retro-style landscapes',
            image: '/api/serve_file?file_path=path/to/retro-landscape.jpg',
            tag: 'midjourney',
            category: 'Animation'
        },
        {
            id: 3,
            title: 'Colorful Magazine Cover',
            description: 'Design vibrant magazine covers with artistic portraits',
            image: '/api/serve_file?file_path=path/to/magazine-cover.jpg',
            tag: 'midjourney',
            category: 'Design'
        },
        {
            id: 4,
            title: 'Blue Soul',
            description: 'Create atmospheric images with specific color moods',
            image: '/api/serve_file?file_path=path/to/blue-soul.jpg',
            tag: 'midjourney',
            category: 'Art'
        },
        {
            id: 5,
            title: 'Ukiyo-e',
            description: 'Traditional Japanese art style generation',
            image: '/api/serve_file?file_path=path/to/ukiyo-e.jpg',
            tag: 'midjourney',
            category: 'Traditional Art'
        },
        {
            id: 6,
            title: 'Chalkboard Drawing',
            description: 'Create chalk-style drawings and sketches',
            image: '/api/serve_file?file_path=path/to/chalkboard.jpg',
            tag: 'midjourney',
            category: 'Sketch'
        },
        {
            id: 7,
            title: 'Colorful Lines',
            description: 'Portrait generation with abstract backgrounds',
            image: '/api/serve_file?file_path=path/to/colorful-lines.jpg',
            tag: 'midjourney',
            category: 'Portrait'
        },
        {
            id: 8,
            title: 'Contrast Color Illustration',
            description: 'High-contrast sports and character illustrations',
            image: '/api/serve_file?file_path=path/to/contrast-illustration.jpg',
            tag: 'midjourney',
            category: 'Illustration'
        }
    ]

    return (
        <div className='flex flex-col h-screen'>
            <ScrollArea className='h-full'>
                <TopMenu />

                <div className='relative flex flex-col items-center justify-center h-fit min-h-[calc(100vh-460px)] pt-[60px] select-none'>
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5 }}
                        className="flex items-center gap-2 mb-8"
                    >
                        <FileText className="h-8 w-8" />
                        <h1 className='text-4xl font-bold text-center'>Templates</h1>
                    </motion.div>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 max-w-7xl mx-auto px-6 pb-10">
                        {templates.map((template, index) => (
                            <motion.div
                                key={template.id}
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.5, delay: index * 0.1 }}
                            >
                                <Card className="overflow-hidden hover:shadow-lg transition-shadow cursor-pointer group">
                                    <div className="aspect-square bg-gray-100 relative overflow-hidden">
                                        <img
                                            src={template.image}
                                            alt={template.title}
                                            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                                            onError={(e) => {
                                                // Fallback to a placeholder if image fails to load
                                                e.currentTarget.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgdmlld0JveD0iMCAwIDIwMCAyMDAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIyMDAiIGhlaWdodD0iMjAwIiBmaWxsPSIjRjNGNEY2Ii8+CjxwYXRoIGQ9Ik0xMDAgNzBDMTE2LjU2OSA3MCAxMzAgODMuNDMxIDMwIDEwMEMxMzAgMTE2LjU2OSAxMTYuNTY5IDEzMCAxMDAgMTMwQzgzLjQzMSAxMzAgNzAgMTE2LjU2OSA3MCAxMEM3MCA4My40MzEgODMuNDMxIDcwIDEwMCA3MFoiIGZpbGw9IiNEMUQ1REIiLz4KPHBhdGggZD0iTTEwMCAxMTBDMTA1LjUyMyAxMTAgMTEwIDEwNS41MjMgMTEwIDEwMEMxMTAgOTQuNDc3IDEwNS41MjMgOTAgMTAwIDkwQzk0LjQ3NyA5MCA5MCA5NC40NzcgOTAgMTAwQzkwIDEwNS41MjMgOTQuNDc3IDExMCAxMDAgMTEwWiIgZmlsbD0iI0M3Q0ZEMiIvPgo8L3N2Zz4K'
                                            }}
                                        />
                                        <div className="absolute top-2 right-2">
                                            <Badge variant="secondary" className="text-xs">
                                                {template.tag}
                                            </Badge>
                                        </div>
                                    </div>
                                    <CardContent className="p-4">
                                        <h3 className="font-semibold text-lg mb-1">{template.title}</h3>
                                        <p className="text-sm text-gray-600 mb-2">{template.description}</p>
                                        <Badge variant="outline" className="text-xs">
                                            {template.category}
                                        </Badge>
                                    </CardContent>
                                </Card>
                            </motion.div>
                        ))}
                    </div>
                </div>
            </ScrollArea>
        </div>
    )
} 