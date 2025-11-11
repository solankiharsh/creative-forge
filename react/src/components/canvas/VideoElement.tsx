import React, { useState, useRef, useEffect } from 'react'
import { VideoPlayer, VideoPreview } from '@/components/ui/video-player'
import { cn } from '@/lib/utils'

interface VideoElementProps {
    src: string
    poster?: string
    duration?: number
    autoPlay?: boolean
    loop?: boolean
    muted?: boolean
    className?: string
    width?: number
    height?: number
    isPreview?: boolean
    onClick?: () => void
    onTimeUpdate?: (currentTime: number, duration: number) => void
    onEnded?: () => void
}

export const VideoElement: React.FC<VideoElementProps> = ({
    src,
    poster,
    duration,
    autoPlay = false,
    loop = false,
    muted = true, // Default muted for canvas elements
    className,
    width = 320,
    height = 180,
    isPreview = false,
    onClick,
    onTimeUpdate,
    onEnded,
}) => {
    const [isPlaying, setIsPlaying] = useState(false) // Track if video is playing
    const [showFullPlayer, setShowFullPlayer] = useState(false) // Track if full player is shown
    const [isPaused, setIsPaused] = useState(false) // Track if video is paused
    const [isHovered, setIsHovered] = useState(false) // Track mouse hover state
    const [showLink, setShowLink] = useState(false) // Track if link should be shown
    const videoRef = useRef<HTMLVideoElement>(null)

    // For canvas preview mode
    if (isPreview) {
        return (
            <VideoPreview
                src={src}
                poster={poster}
                className={className}
                width={width}
                height={height}
                onClick={() => {
                    onClick?.()
                    setShowFullPlayer(true)
                }}
            />
        )
    }

    // Handle mouse hover event
    const handleMouseEnter = () => {
        setIsHovered(true)
        const video = videoRef.current
        if (video && !isPaused) {
            video.play()
            setIsPlaying(true)
        }
    }

    // Handle mouse leave event
    const handleMouseLeave = () => {
        setIsHovered(false)
        const video = videoRef.current
        if (video && !isPaused) {
            video.pause()
            video.currentTime = 0 // Reset to start
            setIsPlaying(false)
        }
    }

    // Handle click event
    const handleClick = () => {
        const video = videoRef.current
        if (!video) return

        if (isPlaying) {
            video.pause()
            setIsPlaying(false)
            setIsPaused(true)
        } else {
            video.play()
            setIsPlaying(true)
            setIsPaused(false)
        }
        onClick?.()
    }

    // Listen for video end event
    useEffect(() => {
        const video = videoRef.current
        if (!video) return

        const handleEnded = () => {
            setIsPlaying(false)
            setIsPaused(false)
            // If mouse is still hovered, restart playback
            if (isHovered) {
                video.currentTime = 0
                video.play()
                setIsPlaying(true)
            }
            onEnded?.()
        }

        const handleTimeUpdate = () => {
            if (onTimeUpdate && video.duration) {
                onTimeUpdate(video.currentTime, video.duration)
            }
        }

        video.addEventListener('ended', handleEnded)
        video.addEventListener('timeupdate', handleTimeUpdate)

        return () => {
            video.removeEventListener('ended', handleEnded)
            video.removeEventListener('timeupdate', handleTimeUpdate)
        }
    }, [isHovered, onEnded, onTimeUpdate])

    // Full video player
    return (
        <div
            className={cn('relative cursor-pointer', className)}
            onMouseEnter={handleMouseEnter}
            onMouseLeave={handleMouseLeave}
            onClick={handleClick}
            onPointerDown={(e) => e.stopPropagation()} // Prevent Excalidraw from taking over
        >
            <video
                ref={videoRef}
                src={src}
                poster={poster}
                loop={loop}
                muted={muted}
                className="w-full h-full object-cover"
                style={{ width, height, pointerEvents: 'none' }}
                playsInline
            />

            {/* Pause button overlay */}
            {isPaused && (
                <div className="absolute inset-0 flex items-center justify-center bg-black/5">
                    <div className="bg-black/60 rounded-full p-3 flex items-center justify-center">
                        <svg
                            width="24"
                            height="24"
                            viewBox="0 0 24 24"
                            fill="none"
                            className="text-white"
                        >
                            <polygon
                                points="9,6 9,18 21,12"
                                fill="currentColor"
                            />
                        </svg>
                    </div>
                </div>
            )}

            {/* Video info overlay */}
            {duration && (
                <div className="absolute top-2 left-2 bg-black/60 text-white text-xs px-2 py-1 rounded">
                    {duration}s
                </div>
            )}

            {/* Link button overlay */}
            <div className="absolute top-2 right-2">
                <button
                    onClick={(e) => {
                        e.stopPropagation()
                        setShowLink(!showLink)
                    }}
                    className="bg-black/60 hover:bg-black/80 text-white p-1.5 rounded transition-colors"
                    title="Show video link"
                >
                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                </button>
            </div>

            {/* Link display */}
            {showLink && (
                <div className="absolute bottom-2 left-2 right-2 bg-black/80 text-white text-xs p-2 rounded">
                    <div className="flex items-center gap-2">
                        <span className="truncate flex-1">{src}</span>
                        <a
                            href={src}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="bg-blue-600 hover:bg-blue-700 px-2 py-1 rounded text-xs transition-colors"
                            onClick={(e) => e.stopPropagation()}
                        >
                            Open
                        </a>
                    </div>
                </div>
            )}
        </div>
    )
}

// Canvas-specific video component that integrates with Excalidraw elements in Electron environment
export const CanvasVideoElement: React.FC<{
    elementId: string
    src: string
    x: number
    y: number
    width: number
    height: number
    duration?: number
    isSelected?: boolean
    onSelect?: (e?: React.MouseEvent) => void
    onDelete?: () => void
    onResize?: (direction: string, e: React.MouseEvent) => void
    onPaste?: (videoData: any) => void
}> = ({
    elementId,
    src,
    x,
    y,
    width,
    height,
    duration,
    isSelected = false,
    onSelect,
    onDelete,
    onResize,
    onPaste,

}) => {
        // Focus the element when selected to ensure keyboard events work
        useEffect(() => {
            if (isSelected) {
                // Small delay to ensure the element is rendered
                setTimeout(() => {
                    const element = document.querySelector(`[data-video-id="${elementId}"]`) as HTMLElement
                    if (element) {
                        element.focus()
                    }
                }, 10)
            }
        }, [isSelected, elementId])

        return (
            <div
                className={cn(
                    'relative w-full h-full cursor-pointer transition-all',
                    isSelected && 'ring-2 ring-blue-500'
                )}
                tabIndex={0}
                data-video-id={elementId}
                onClick={(e) => {
                    e.preventDefault()
                    e.stopPropagation()
                    console.log('🎯 CanvasVideoElement div clicked')

                    // Get element's absolute coordinates and size information
                    const rect = e.currentTarget.getBoundingClientRect()
                    const elementInfo = {
                        elementId,
                        absolutePosition: {
                            x: rect.left,
                            y: rect.top,
                            right: rect.right,
                            bottom: rect.bottom
                        },
                        dimensions: {
                            width: rect.width,
                            height: rect.height
                        },
                    }

                    console.log('📍 Element position and size info:', elementInfo)


                }}
                onKeyDown={(e) => {
                    if (!isSelected) return

                    // Delete functionality
                    if (e.key === 'Delete' && onDelete) {
                        e.preventDefault()
                        e.stopPropagation()
                        console.log('🗑️ Delete key pressed on video element')
                        onDelete()
                    }

                    // TODO: Copy/Paste functionality disabled due to coordinate system confusion
                    // The current implementation mixes screen coordinates with canvas coordinates,
                    // causing incorrect positioning when pasting videos. Need to fix coordinate
                    // transformation between screen space and canvas space before re-enabling.

                    // Copy functionality (Ctrl+C) - DISABLED
                    // if ((e.ctrlKey || e.metaKey) && e.key === 'c') {
                    //     e.preventDefault()
                    //     e.stopPropagation()

                    //     // Get current element's position and size information
                    //     const rect = e.currentTarget.getBoundingClientRect()
                    //     const elementInfo = {
                    //         elementId,
                    //         absolutePosition: {
                    //             x: rect.left,
                    //             y: rect.top,
                    //             right: rect.right,
                    //             bottom: rect.bottom
                    //         },
                    //         dimensions: {
                    //             width: rect.width,
                    //             height: rect.height
                    //         },
                    //     }

                    //     const videoData = {
                    //         type: 'video-element',
                    //         elementId,
                    //         src,
                    //         x: elementInfo.absolutePosition.x,
                    //         y: elementInfo.absolutePosition.y,
                    //         width: elementInfo.dimensions.width,
                    //         height: elementInfo.dimensions.height,
                    //         duration
                    //     }
                    //     navigator.clipboard.writeText(JSON.stringify(videoData))
                    //     console.log('📋 Video element copied to clipboard', videoData)
                    // }

                    // Paste functionality (Ctrl+V) - DISABLED
                    // if ((e.ctrlKey || e.metaKey) && e.key === 'v' && onPaste) {
                    //     e.preventDefault()
                    //     e.stopPropagation()
                    //     navigator.clipboard.readText().then(text => {
                    //         try {
                    //             const videoData = JSON.parse(text)
                    //             if (videoData.type === 'video-element') {
                    //                 console.log('📋 Pasting video element from clipboard')
                    //                 onPaste(videoData)
                    //             }
                    //         } catch (error) {
                    //             console.log('📋 Clipboard does not contain valid video data')
                    //         }
                    //     }).catch(error => {
                    //         console.error('📋 Failed to read clipboard:', error)
                    //     })
                    // }
                }}
            >
                <VideoElement
                    src={src}
                    width={width}
                    height={height}
                    duration={duration}
                    isPreview={false}
                    muted={true}
                    autoPlay={false}
                    onClick={(e) => {
                        console.log('🎬 VideoElement clicked')
                        // Don't call onSelect again - already handled by parent div in Electron environment
                    }}
                />

                {/* Selection border and resize handles */}
                {isSelected && (
                    <>
                        {/* Four corner resize handles */}
                        <div
                            className="absolute -top-1 -left-1 w-3 h-3 bg-blue-500 border border-white rounded-sm cursor-nw-resize z-20"
                            onMouseDown={(e) => {
                                e.stopPropagation()
                                onResize?.('nw', e)
                            }}
                            title="Resize"
                        />
                        <div
                            className="absolute -top-1 -right-1 w-3 h-3 bg-blue-500 border border-white rounded-sm cursor-ne-resize z-20"
                            onMouseDown={(e) => {
                                e.stopPropagation()
                                onResize?.('ne', e)
                            }}
                            title="Resize"
                        />
                        <div
                            className="absolute -bottom-1 -left-1 w-3 h-3 bg-blue-500 border border-white rounded-sm cursor-sw-resize z-20"
                            onMouseDown={(e) => {
                                e.stopPropagation()
                                onResize?.('sw', e)
                            }}
                            title="Resize"
                        />
                        <div
                            className="absolute -bottom-1 -right-1 w-3 h-3 bg-blue-500 border border-white rounded-sm cursor-se-resize z-20"
                            onMouseDown={(e) => {
                                e.stopPropagation()
                                onResize?.('se', e)
                            }}
                            title="Resize"
                        />


                    </>
                )}
            </div>
        )
    }

export default VideoElement