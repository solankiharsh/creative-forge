import React, { useState } from 'react'
import { Play, Clock } from 'lucide-react'

interface VideoThumbnailProps {
    src: string
    alt: string
    className?: string
    duration?: number // Duration in seconds
    onPlay?: () => void
}

export const VideoThumbnailSimple: React.FC<VideoThumbnailProps> = ({
    src,
    alt,
    className = "w-full h-40 object-cover rounded-lg",
    duration,
    onPlay
}) => {
    const [isHovered, setIsHovered] = useState(false)

    const formatDuration = (seconds: number) => {
        const mins = Math.floor(seconds / 60)
        const secs = Math.floor(seconds % 60)
        return `${mins}:${secs.toString().padStart(2, '0')}`
    }

    const handlePlayClick = (e: React.MouseEvent) => {
        e.preventDefault()
        e.stopPropagation()
        if (onPlay) {
            onPlay()
        } else {
            // Default behavior: open video in new tab
            window.open(src, '_blank')
        }
    }

    return (
        <div
            className="relative group cursor-pointer"
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
        >
            {/* Use video element directly as thumbnail */}
            <video
                src={src}
                className={className}
                preload="metadata"
                muted
                playsInline
                poster="" // No poster, let video show first frame
            />

            {/* Play button overlay */}
            <div className={`absolute inset-0 flex items-center justify-center transition-opacity duration-200 ${isHovered ? 'opacity-100' : 'opacity-0'
                }`}>
                <div
                    className="bg-black/60 rounded-full p-3 group-hover:bg-black/80 transition-colors cursor-pointer"
                    onClick={handlePlayClick}
                >
                    <Play className="w-6 h-6 text-white fill-white" />
                </div>
            </div>

            {/* Duration badge */}
            {duration && (
                <div className="absolute bottom-2 right-2 bg-black/80 text-white text-xs px-2 py-1 rounded flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {formatDuration(duration)}
                </div>
            )}

            {/* Video indicator */}
            <div className="absolute top-2 left-2 bg-red-600 text-white text-xs px-2 py-1 rounded flex items-center gap-1">
                <Play className="w-3 h-3" />
                VIDEO
            </div>

            {/* Open in new tab link - only show if onPlay is provided (canvas view) */}
            {onPlay && (
                <div className={`absolute top-2 right-2 transition-opacity duration-200 ${isHovered ? 'opacity-100' : 'opacity-0'
                    }`}>
                    <a
                        href={src}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="bg-blue-600 hover:bg-blue-700 text-white text-xs px-2 py-1 rounded flex items-center gap-1 transition-colors"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                        </svg>
                        Open
                    </a>
                </div>
            )}
        </div>
    )
}

export default VideoThumbnailSimple
