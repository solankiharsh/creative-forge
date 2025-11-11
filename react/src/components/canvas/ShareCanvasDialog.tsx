import { useState, useEffect } from "react"
import { useTranslation } from "react-i18next"
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useCanvas } from "@/contexts/canvas"

import { toast } from "sonner"
import { Share2, Copy, Upload, X } from "lucide-react"
import { BASE_API_URL } from "@/constants"

// For local development, use localhost
const API_BASE = import.meta.env.DEV ? 'http://localhost:57988' : BASE_API_URL

interface ShareCanvasDialogProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    canvasId: string
    canvasName: string
}

interface CanvasImage {
    id: string
    fileId: string
    dataURL: string
    width: number
    height: number
}

export default function ShareCanvasDialog({
    open,
    onOpenChange,
    canvasId,
    canvasName,
}: ShareCanvasDialogProps) {
    const { t } = useTranslation()
    const { excalidrawAPI } = useCanvas()
    const [images, setImages] = useState<CanvasImage[]>([])
    const [selectedCoverImage, setSelectedCoverImage] = useState<string>("")
    const [isSubmitting, setIsSubmitting] = useState(false)
    const [shareUrl, setShareUrl] = useState<string>("")
    const [isShared, setIsShared] = useState(false)

    // Get canvas images when dialog opens
    useEffect(() => {
        if (open && excalidrawAPI) {
            const elements = excalidrawAPI.getSceneElements()
            const files = excalidrawAPI.getFiles()

            // Filter image elements and get their file data
            const imageElements = elements.filter(
                (element: any) => element.type === "image" && element.fileId
            ) as any[]

            const canvasImages: CanvasImage[] = imageElements
                .map((element) => {
                    const file = files[element.fileId!]
                    if (file) {
                        return {
                            id: element.id,
                            fileId: element.fileId! as string,
                            dataURL: file.dataURL as string,
                            width: element.width,
                            height: element.height,
                        }
                    }
                    return null
                })
                .filter((img): img is CanvasImage => img !== null)

            setImages(canvasImages)
            // Set first image as default cover
            if (canvasImages.length > 0) {
                setSelectedCoverImage(canvasImages[0].fileId)
            }
        }
    }, [open, excalidrawAPI])

    // Check if canvas is already shared
    useEffect(() => {
        if (open && canvasId) {
            console.log("DEBUG: Dialog opened, checking canvas sharing status for:", canvasId)
            checkCanvasSharingStatus()
        }
    }, [open, canvasId])

    const checkCanvasSharingStatus = async () => {
        try {
            console.log("DEBUG: Calling checkCanvasSharingStatus with API_BASE:", API_BASE)
            const response = await fetch(`${API_BASE}/api/canvas/${canvasId}`)
            console.log("DEBUG: API response status:", response.status)
            if (response.ok) {
                const canvas = await response.json()
                console.log("DEBUG: Canvas data from status check:", canvas)
                console.log("DEBUG: is_public:", canvas.is_public)
                console.log("DEBUG: share_id:", canvas.share_id)

                if (canvas.is_public && canvas.share_id) {
                    console.log("DEBUG: Setting isShared to true")
                    setIsShared(true)
                    setShareUrl(`${window.location.origin}/canvas/shared/${canvas.share_id}`)
                    console.log("DEBUG: Canvas already shared, URL:", `${window.location.origin}/canvas/shared/${canvas.share_id}`)
                } else {
                    console.log("DEBUG: Canvas not shared, is_public:", canvas.is_public, "share_id:", canvas.share_id)
                }
            } else {
                console.error("DEBUG: API response not ok:", response.status, response.statusText)
            }
        } catch (error) {
            console.error("Error checking canvas status:", error)
        }
    }

    const handleShare = async () => {
        if (!selectedCoverImage) {
            toast.error("Please select a cover image")
            return
        }

        setIsSubmitting(true)

        try {
            // Get the selected cover image
            const coverImage = images.find((img) => img.fileId === selectedCoverImage)
            if (!coverImage) {
                throw new Error("Cover image not found")
            }

            // Share the canvas
            const response = await fetch(`${API_BASE}/api/canvas/${canvasId}/share`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    is_public: true,
                    cover_image: coverImage.dataURL,
                }),
            })

            if (!response.ok) {
                throw new Error("Failed to share canvas")
            }

            const result = await response.json()
            console.log("DEBUG: Share response:", result)
            console.log("DEBUG: share_id from response:", result.share_id)

            if (!result.share_id) {
                console.error("DEBUG: share_id is null/undefined in response")
                toast.error("Failed to get share ID from server")
                return
            }

            setIsShared(true)
            setShareUrl(`${window.location.origin}/canvas/shared/${result.share_id}`)
            console.log("DEBUG: Final share URL:", `${window.location.origin}/canvas/shared/${result.share_id}`)
            toast.success("Canvas shared successfully!")
        } catch (error) {
            console.error("Error sharing canvas:", error)
            toast.error("Failed to share canvas")
        } finally {
            setIsSubmitting(false)
        }
    }

    const handleUnshare = async () => {
        setIsSubmitting(true)

        try {
            const response = await fetch(`${API_BASE}/api/canvas/${canvasId}/share`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    is_public: false,
                }),
            })

            if (!response.ok) {
                throw new Error("Failed to unshare canvas")
            }

            setIsShared(false)
            setShareUrl("")
            toast.success("Canvas unshared successfully!")
        } catch (error) {
            console.error("Error unsharing canvas:", error)
            toast.error("Failed to unshare canvas")
        } finally {
            setIsSubmitting(false)
        }
    }

    const handleCopyLink = async () => {
        try {
            await navigator.clipboard.writeText(shareUrl)
            toast.success("Link copied to clipboard!")
        } catch (error) {
            console.error("Failed to copy link:", error)
            toast.error("Failed to copy link")
        }
    }

    const handleUploadCover = () => {
        // TODO: Implement cover image upload
        toast.info("Cover image upload coming soon!")
    }

    const handleCancel = () => {
        onOpenChange(false)
    }

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="sm:max-w-[500px]">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <Share2 className="h-5 w-5" />
                        Share
                    </DialogTitle>
                </DialogHeader>

                <div className="space-y-4">
                    {isShared ? (
                        // Canvas Already Shared Section
                        <div className="space-y-4">
                            <div className="text-sm text-muted-foreground">
                                Canvas Already Shared
                            </div>

                            {/* Sharing Link */}
                            <div className="space-y-2">
                                <Label>Sharing Link</Label>
                                <div className="flex gap-2">
                                    <Input
                                        value={shareUrl}
                                        readOnly
                                        className="flex-1"
                                    />
                                    <Button
                                        onClick={handleCopyLink}
                                        size="sm"
                                        variant="outline"
                                        className="flex items-center gap-2"
                                    >
                                        <Copy className="h-4 w-4" />
                                        Copy Link
                                    </Button>
                                </div>
                            </div>

                            {/* Cover Photo Section */}
                            <div className="space-y-2">
                                <Label>Cover Photo</Label>
                                {images.length > 0 && (
                                    <div className="grid grid-cols-4 gap-2">
                                        {images.slice(0, 4).map((image) => (
                                            <div
                                                key={image.fileId}
                                                className={`relative cursor-pointer rounded-lg border-2 transition-colors ${selectedCoverImage === image.fileId
                                                    ? "border-blue-500"
                                                    : "border-gray-200 hover:border-gray-300"
                                                    }`}
                                                onClick={() => setSelectedCoverImage(image.fileId)}
                                            >
                                                <img
                                                    src={image.dataURL}
                                                    alt="Canvas image"
                                                    className="w-full h-16 object-cover rounded-lg"
                                                />
                                            </div>
                                        ))}
                                    </div>
                                )}
                                <Button
                                    onClick={handleUploadCover}
                                    variant="outline"
                                    size="sm"
                                    className="flex items-center gap-2"
                                >
                                    <Upload className="h-4 w-4" />
                                    Upload Cover
                                </Button>
                            </div>

                            {/* Information Text */}
                            <div className="text-xs text-muted-foreground">
                                The conversation process after sharing will sync within the shared link
                            </div>

                            {/* Action Buttons */}
                            <div className="flex justify-end space-x-2 pt-4">
                                <Button
                                    variant="outline"
                                    onClick={handleUnshare}
                                    disabled={isSubmitting}
                                >
                                    Unshare
                                </Button>
                                <Button
                                    variant="outline"
                                    onClick={handleCancel}
                                    disabled={isSubmitting}
                                >
                                    Close
                                </Button>
                            </div>
                        </div>
                    ) : (
                        // Share Canvas Section
                        <div className="space-y-4">
                            {/* Cover Photo Selection */}
                            <div className="space-y-2">
                                <Label>Cover Photo</Label>
                                {images.length === 0 ? (
                                    <p className="text-sm text-muted-foreground">
                                        No images found in canvas
                                    </p>
                                ) : (
                                    <div className="grid grid-cols-4 gap-2">
                                        {images.slice(0, 4).map((image) => (
                                            <div
                                                key={image.fileId}
                                                className={`relative cursor-pointer rounded-lg border-2 transition-colors ${selectedCoverImage === image.fileId
                                                    ? "border-blue-500"
                                                    : "border-gray-200 hover:border-gray-300"
                                                    }`}
                                                onClick={() => setSelectedCoverImage(image.fileId)}
                                            >
                                                <img
                                                    src={image.dataURL}
                                                    alt="Canvas image"
                                                    className="w-full h-16 object-cover rounded-lg"
                                                />
                                            </div>
                                        ))}
                                    </div>
                                )}
                                <Button
                                    onClick={handleUploadCover}
                                    variant="outline"
                                    size="sm"
                                    className="flex items-center gap-2"
                                >
                                    <Upload className="h-4 w-4" />
                                    Upload Cover
                                </Button>
                            </div>

                            {/* Information Text */}
                            <div className="text-xs text-muted-foreground">
                                The conversation process after sharing will sync within the shared link
                            </div>

                            {/* Action Buttons */}
                            <div className="flex justify-end space-x-2 pt-4">
                                <Button
                                    variant="outline"
                                    onClick={handleCancel}
                                    disabled={isSubmitting}
                                >
                                    Cancel
                                </Button>
                                <Button
                                    onClick={handleShare}
                                    disabled={isSubmitting || !selectedCoverImage}
                                >
                                    {isSubmitting ? "Sharing..." : "Share"}
                                </Button>
                            </div>
                        </div>
                    )}
                </div>
            </DialogContent>
        </Dialog>
    )
} 