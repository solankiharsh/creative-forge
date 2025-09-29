import { motion } from 'motion/react'
import { Star } from 'lucide-react'
import { useTranslation } from 'react-i18next'

const FeaturedProjects: React.FC = () => {
    const { t } = useTranslation()

    // Featured projects data based on the images
    const featuredProjects = [
        {
            id: 1,
            title: 'Draw Pose to Video',
            description: 'Pose transfer and video generation',
            image: '/api/serve_file?file_path=path/to/draw-pose-to-video.jpg',
            timestamp: '08/28/2025, 04:10 PM',
            icons: ['✨', '🎥']
        },
        {
            id: 2,
            title: 'Zimomo Remix',
            description: 'Character fusion and remixing',
            image: '/api/serve_file?file_path=path/to/zimomo-remix.jpg',
            timestamp: '08/25/2025, 07:54 PM'
        },
        {
            id: 3,
            title: 'Draw to Video',
            description: 'Image to video transformation',
            image: '/api/serve_file?file_path=path/to/draw-to-video.jpg',
            timestamp: '08/25/2025, 07:49 PM'
        },
        {
            id: 4,
            title: 'Fashion Product Poster Blending',
            description: 'Product visualization and blending',
            image: '/api/serve_file?file_path=path/to/fashion-poster.jpg',
            timestamp: '08/25/2025, 07:00 PM'
        },
        {
            id: 5,
            title: 'moodboards',
            description: 'Interior design mood boards',
            image: '/api/serve_file?file_path=path/to/moodboards.jpg',
            timestamp: '08/21/2025, 09:24 PM'
        },
        {
            id: 6,
            title: 'Rednote style poster 小红书风活动海报',
            description: 'Social media style posters',
            image: '/api/serve_file?file_path=path/to/rednote-poster.jpg',
            timestamp: '08/20/2025, 03:52 PM'
        },
        {
            id: 7,
            title: 'Change background for Rick and Morty',
            description: 'Background replacement',
            image: '/api/serve_file?file_path=path/to/rick-morty.jpg',
            timestamp: '08/18/2025, 05:29 AM'
        },
        {
            id: 8,
            title: 'Transform GTA Style Image',
            description: 'Style transformation',
            image: '/api/serve_file?file_path=path/to/gta-style.jpg',
            timestamp: '08/14/2025, 09:04 PM'
        }
    ]

    return (
        <div className="flex flex-col px-10 mt-10 gap-4 select-none max-w-[1200px] mx-auto" style={{ display: 'none' }}>
            <motion.div
                className="flex items-center gap-2"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
            >
                <Star className="size-6 text-yellow-500" />
                <span className="text-2xl font-bold text-white">Featured Projects</span>
            </motion.div>

            <div className="grid grid-cols-4 gap-4 w-full pb-10">
                {featuredProjects.map((project, index) => (
                    <motion.div
                        key={project.id}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5, delay: index * 0.1 }}
                        className="group cursor-pointer"
                    >
                        <div className="aspect-square bg-slate-700/50 backdrop-blur-sm rounded-lg overflow-hidden relative border border-slate-600/30 hover:border-slate-500/50 transition-all duration-300">
                            <img
                                src={project.image}
                                alt={project.title}
                                className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                                onError={(e) => {
                                    // Fallback to a placeholder if image fails to load
                                    e.currentTarget.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgdmlld0JveD0iMCAwIDIwMCAyMDAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIyMDAiIGhlaWdodD0iMjAwIiBmaWxsPSIjMzM0MTU1Ii8+CjxwYXRoIGQ9Ik0xMDAgNzBDMTE2LjU2OSA3MCAxMzAgODMuNDMxIDMwIDEwMEMxMzAgMTE2LjU2OSAxMTYuNTY5IDEzMCAxMDAgMTMwQzgzLjQzMSAxMzAgNzAgMTE2LjU2OSA3MCAxMEM3MCA4My40MzEgODMuNDMxIDcwIDEwMCA3MFoiIGZpbGw9IiM0NzU1N0EiLz4KPHBhdGggZD0iTTEwMCAxMTBDMTA1LjUyMyAxMTAgMTEwIDEwNS41MjMgMTEwIDEwMEMxMTAgOTQuNDc3IDEwNS41MjMgOTAgMTAwIDkwQzk0LjQ3NyA5MCA5MCA5NC40NzcgOTAgMTAwQzkwIDEwNS41MjMgOTQuNDc3IDExMCAxMDAgMTEwWiIgZmlsbD0iIzY0NzQ4QiIvPgo8L3N2Zz4K'
                                }}
                            />
                        </div>
                        <div className="mt-2">
                            <div className="flex items-center gap-1">
                                <h3 className="font-semibold text-sm truncate text-white">{project.title}</h3>
                                {project.icons && (
                                    <div className="flex items-center gap-1">
                                        {project.icons.map((icon, i) => (
                                            <span key={i} className="text-xs">{icon}</span>
                                        ))}
                                    </div>
                                )}
                            </div>
                            <p className="text-xs text-gray-400 mt-1">{project.timestamp}</p>
                        </div>
                    </motion.div>
                ))}
            </div>
        </div>
    )
}

export default FeaturedProjects 