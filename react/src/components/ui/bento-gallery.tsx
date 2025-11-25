"use client"

import React, { useRef, useState, useEffect } from "react"
import {
    motion,
    useScroll,
    useTransform,
    AnimatePresence,
} from "motion/react"
import { cn } from "@/lib/utils"
import { X, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import CanvasDeleteDialog from "@/components/home/CanvasDeleteDialog"

// Defines the structure for each image item in the gallery
type ImageItem = {
    id: number | string
    title: string
    desc: string
    url: string
    span: string // Tailwind CSS grid span classes (e.g., "md:col-span-2")
    canvasId?: string // Optional canvas ID for navigation
}

// Defines the props for the main gallery component
interface InteractiveImageBentoGalleryProps {
    imageItems: ImageItem[]
    title: string
    description: string
    onItemClick?: (item: ImageItem) => void
    onDeleteItem?: (item: ImageItem) => void
}

// Animation variants for the container to stagger children
const containerVariants = {
    hidden: {},
    visible: {
        transition: {
            staggerChildren: 0.1,
        },
    },
}

// Animation variants for each gallery item
const itemVariants = {
    hidden: { opacity: 0, y: 20, scale: 0.95 },
    visible: {
        opacity: 1,
        y: 0,
        scale: 1,
        transition: { type: "spring" as const, stiffness: 100, damping: 15 },
    },
}

// Modal component for displaying the selected image
const ImageModal = ({
    item,
    onClose,
    onNavigate,
}: {
    item: ImageItem
    onClose: () => void
    onNavigate?: () => void
}) => {
    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm"
            onClick={onClose}
        >
            <motion.div
                initial={{ scale: 0.9, y: 20 }}
                animate={{ scale: 1, y: 0 }}
                exit={{ scale: 0.9, y: 20 }}
                className="relative w-full max-w-4xl p-4"
                onClick={(e) => e.stopPropagation()}
            >
                <img
                    src={item.url}
                    loading="eager"
                    decoding="async"
                    onError={(e) => {
                        // Silently handle errors
                        const target = e.target as HTMLImageElement
                        target.style.display = 'none'
                    }}
                    alt={item.title}
                    className="h-auto max-h-[90vh] w-full rounded-lg object-contain"
                />
                {onNavigate && (
                    <button
                        onClick={(e) => {
                            e.stopPropagation()
                            onNavigate()
                            onClose()
                        }}
                        className="absolute bottom-4 left-1/2 -translate-x-1/2 rounded-full bg-white px-6 py-2 text-sm font-semibold text-black transition-colors hover:bg-gray-100"
                    >
                        Open Project
                    </button>
                )}
            </motion.div>
            <button
                onClick={onClose}
                className="absolute right-4 top-4 text-white/80 transition-colors hover:text-white"
                aria-label="Close image view"
            >
                <X size={24} />
            </button>
        </motion.div>
    )
}

// Main gallery component
const InteractiveImageBentoGallery: React.FC<
    InteractiveImageBentoGalleryProps
> = ({ imageItems, title, description, onItemClick, onDeleteItem }) => {
    const [selectedItem, setSelectedItem] = useState<ImageItem | null>(null)
    const [dragConstraint, setDragConstraint] = useState(0)
    const [deleteDialogState, setDeleteDialogState] = useState<{ [key: string]: boolean }>({})
    const containerRef = useRef<HTMLDivElement>(null)
    const gridRef = useRef<HTMLDivElement>(null)
    const targetRef = useRef<HTMLDivElement>(null)

    // Calculate the draggable area constraint
    useEffect(() => {
        const calculateConstraints = () => {
            if (gridRef.current && containerRef.current) {
                const containerWidth = containerRef.current.offsetWidth
                const gridWidth = gridRef.current.scrollWidth
                // The '- 32' provides some padding at the end
                const newConstraint = Math.min(0, containerWidth - gridWidth - 32)
                setDragConstraint(newConstraint)
            }
        }

        calculateConstraints()
        window.addEventListener("resize", calculateConstraints)
        return () => window.removeEventListener("resize", calculateConstraints)
    }, [imageItems])

    // Framer Motion scroll animations - removed opacity fade to keep title/description always visible
    const { scrollYProgress } = useScroll({
        target: targetRef,
        offset: ["start end", "end start"],
    })
    // Keep title/description always visible, only animate slightly on scroll
    const opacity = useTransform(scrollYProgress, [0, 0.2, 0.8, 1], [1, 1, 1, 1])
    const y = useTransform(scrollYProgress, [0, 0.2], [0, 0])

    const handleItemClick = (item: ImageItem, e?: React.MouseEvent | React.KeyboardEvent) => {
        // Prevent navigation if delete dialog is open for this item
        if (deleteDialogState[item.id]) {
            if (e) {
                e.stopPropagation()
                e.preventDefault()
            }
            return
        }
        if (onItemClick) {
            onItemClick(item)
        } else {
            setSelectedItem(item)
        }
    }

    const handleNavigate = () => {
        if (selectedItem?.canvasId && onItemClick) {
            onItemClick(selectedItem)
        }
    }

    const handleDelete = (item: ImageItem, e?: React.MouseEvent) => {
        // Prevent any navigation or event propagation
        if (e) {
            e.stopPropagation()
            e.preventDefault()
        }
        if (onDeleteItem) {
            onDeleteItem(item)
        }
        setDeleteDialogState(prev => ({ ...prev, [item.id]: false }))
    }

    return (
        <section
            ref={targetRef}
            className="relative w-full overflow-hidden py-16 sm:py-24"
        >
            <motion.div
                style={{ opacity, y }}
                className="container mx-auto px-4 text-center"
            >
                <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
                    {title}
                </h2>
                <p className="mx-auto mt-4 max-w-2xl text-lg text-muted-foreground">
                    {description}
                </p>
            </motion.div>

            <div
                ref={containerRef}
                className="relative mt-12 w-full cursor-grab active:cursor-grabbing overflow-x-auto"
            >
                <motion.div
                    className="w-max"
                    drag="x"
                    dragConstraints={{ left: dragConstraint, right: 0 }}
                    dragElastic={0.05}
                >
                    <motion.div
                        ref={gridRef}
                        className="flex gap-4 px-4 md:px-8"
                        variants={containerVariants}
                        initial="hidden"
                        whileInView="visible"
                        viewport={{ once: true, amount: 0.1, margin: "-100px" }}
                    >
                        {imageItems.map((item, index) => (
                            <motion.div
                                key={item.id}
                                variants={itemVariants}
                                initial={{ opacity: 1 }}
                                animate={{ opacity: 1 }}
                                className={cn(
                                    "group relative flex h-[20rem] w-[20rem] flex-shrink-0 cursor-pointer items-end overflow-hidden rounded-xl border bg-card p-4 shadow-sm transition-shadow duration-300 ease-in-out hover:shadow-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background",
                                )}
                                whileHover={{ scale: 1.02 }}
                                transition={{ type: "spring", stiffness: 300, damping: 20 }}
                                onClick={(e) => handleItemClick(item, e)}
                                onKeyDown={(e) => {
                                    if (e.key === "Enter" && !deleteDialogState[item.id]) {
                                        handleItemClick(item, e)
                                    }
                                }}
                                tabIndex={0}
                                aria-label={`View ${item.title}`}
                            >
                                {onDeleteItem && (
                                    <div
                                        className="absolute top-4 right-4 z-20 opacity-0 group-hover:opacity-100 transition-opacity duration-300"
                                        onClick={(e) => {
                                            e.stopPropagation()
                                            e.preventDefault()
                                        }}
                                        onMouseDown={(e) => {
                                            e.stopPropagation()
                                            e.preventDefault()
                                        }}
                                    >
                                        <CanvasDeleteDialog
                                            show={deleteDialogState[item.id] || false}
                                            setShow={(show) => {
                                                setDeleteDialogState(prev => ({ ...prev, [item.id]: show }))
                                            }}
                                            handleDeleteCanvas={(e?: React.MouseEvent) => handleDelete(item, e)}
                                        >
                                            <Button
                                                variant="secondary"
                                                size="icon"
                                                className="bg-background/80 backdrop-blur-sm hover:bg-background/90"
                                                onClick={(e) => {
                                                    e.stopPropagation()
                                                    e.preventDefault()
                                                    setDeleteDialogState(prev => ({ ...prev, [item.id]: true }))
                                                }}
                                                onMouseDown={(e) => {
                                                    e.stopPropagation()
                                                    e.preventDefault()
                                                }}
                                            >
                                                <Trash2 className="w-4 h-4" />
                                            </Button>
                                        </CanvasDeleteDialog>
                                    </div>
                                )}
                                <img
                                    src={item.url}
                                    loading="lazy"
                                    decoding="async"
                                    fetchPriority="low"
                                    onError={(e) => {
                                        // Log error for debugging but keep image visible with fallback
                                        console.warn('Image failed to load:', item.url)
                                        const target = e.target as HTMLImageElement
                                        // Don't hide - show placeholder instead
                                        target.style.opacity = '0.3'
                                        target.style.filter = 'grayscale(100%)'
                                    }}
                                    alt={item.title}
                                    className="absolute inset-0 h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
                                    style={{ aspectRatio: '16/9' }}
                                />
                                <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/80 via-black/40 to-transparent opacity-0 transition-opacity duration-500 group-hover:opacity-100" />
                                <div className="relative z-10 translate-y-4 opacity-0 transition-all duration-500 group-hover:translate-y-0 group-hover:opacity-100">
                                    <h3 className="text-lg font-bold text-white">{item.title}</h3>
                                    <p className="mt-1 text-sm text-white/80">{item.desc}</p>
                                </div>
                            </motion.div>
                        ))}
                    </motion.div>
                </motion.div>

                {/* Scroll indicator - shows when there are more items */}
                {imageItems.length > 4 && (
                    <div className="absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none z-10">
                        <div className="flex items-center gap-1 text-muted-foreground/70 bg-background/80 backdrop-blur-sm px-2 py-1 rounded-full">
                            <span className="text-xs">← Drag →</span>
                        </div>
                    </div>
                )}
            </div>

            <AnimatePresence>
                {selectedItem && (
                    <ImageModal
                        item={selectedItem}
                        onClose={() => setSelectedItem(null)}
                        onNavigate={handleNavigate}
                    />
                )}
            </AnimatePresence>
        </section>
    )
}

export default InteractiveImageBentoGallery

