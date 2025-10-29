import React, { useState, useRef, useEffect } from 'react'
import { Play, Clock } from 'lucide-react'

interface VideoThumbnailProps {
    src: string
    alt: string
    className?: string
    duration?: number // Duration in seconds
    onPlay?: () => void
}

export const VideoThumbnail: React.FC<VideoThumbnailProps> = ({
    src,
    alt,
    className = "w-full h-40 object-cover rounded-lg",
    duration,
    onPlay
}) => {
    const [isHovered, setIsHovered] = useState(false)
    const [thumbnailSrc, setThumbnailSrc] = useState<string | null>(null)
    const [thumbnailError, setThumbnailError] = useState(false)
    const videoRef = useRef<HTMLVideoElement>(null)

    // Debug thumbnailSrc state changes
    useEffect(() => {
        console.log('🎥 thumbnailSrc state changed:', thumbnailSrc ? 'HAS VALUE' : 'NULL')
    }, [thumbnailSrc])

    // Generate thumbnail from video
    const generateThumbnail = () => {
        if (videoRef.current) {
            const video = videoRef.current
            console.log('🎥 Generating thumbnail for video:', src, 'Video dimensions:', video.videoWidth, 'x', video.videoHeight)

            // Wait a bit for video to be ready
            setTimeout(() => {
                if (videoRef.current && videoRef.current.readyState >= 2) { // HAVE_CURRENT_DATA
                    const canvas = document.createElement('canvas')
                    const ctx = canvas.getContext('2d')

                    canvas.width = video.videoWidth || 1280
                    canvas.height = video.videoHeight || 720

                    if (ctx) {
                        ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
                        const thumbnail = canvas.toDataURL('image/jpeg', 0.8)
                        console.log('🎥 Generated thumbnail:', thumbnail.substring(0, 50) + '...')
                        console.log('🎥 Setting thumbnailSrc state...')
                        setThumbnailSrc(thumbnail)
                        console.log('🎥 ThumbnailSrc state set to:', thumbnail.substring(0, 50) + '...')
                    } else {
                        console.error('🎥 Failed to get canvas context')
                    }
                } else {
                    console.log('🎥 Video not ready yet, retrying...')
                    generateThumbnail() // Retry
                }
            }, 100)
        } else {
            console.error('🎥 Video ref is null')
        }
    }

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
            {/* Hidden video element for thumbnail generation */}
            <video
                ref={videoRef}
                src={src}
                preload="metadata"
                onLoadedMetadata={generateThumbnail}
                onError={(e) => {
                    console.error('🎥 Video load error:', e, 'Source:', src)
                    setThumbnailError(true)
                }}
                className="hidden"
            />

            {/* Thumbnail image */}
            <div className="relative" style={{ width: '100%', height: '100%' }}>
                {thumbnailSrc ? (
                    <div className="relative w-full h-full">
                        <img
                            src={thumbnailSrc}
                            alt={alt}
                            className={className}
                            style={{
                                display: 'block',
                                width: '100%',
                                height: '100%',
                                objectFit: 'cover'
                            }}
                            onLoad={() => console.log('🎥 Thumbnail image loaded successfully')}
                            onError={(e) => console.error('🎥 Thumbnail image failed to load:', e)}
                        />
                        {/* Temporary debug indicator */}
                        <div className="absolute top-0 left-0 bg-green-500 text-white text-xs px-1 py-0.5 rounded">
                            THUMB
                        </div>
                    </div>
                ) : thumbnailError ? (
                    <div className={`${className} bg-slate-600/30 flex items-center justify-center`}>
                        <div className="text-center">
                            <Play className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                            <div className="text-xs text-slate-400">Video thumbnail</div>
                        </div>
                    </div>
                ) : (
                    <div className={`${className} bg-slate-600/30 flex items-center justify-center`}>
                        <div className="text-center">
                            <Play className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                            <div className="text-xs text-slate-400">Loading video...</div>
                        </div>
                    </div>
                )}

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

                {/* Open in new tab link - appears on hover */}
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
            </div>
        </div>
    )
}

export default VideoThumbnail
