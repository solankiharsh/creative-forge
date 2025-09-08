import { getCanvasByShareId } from '@/api/canvas'
import CanvasExcali from '@/components/canvas/CanvasExcali'
import { CanvasProvider } from '@/contexts/canvas'
import { createFileRoute, useParams } from '@tanstack/react-router'
import { Loader2 } from 'lucide-react'
import { useEffect, useState } from 'react'

export const Route = createFileRoute('/canvas/shared/$shareId')({
    component: SharedCanvas,
})

function SharedCanvas() {
    const { shareId } = useParams({ from: '/canvas/shared/$shareId' })
    const [canvas, setCanvas] = useState<any>(null)
    const [isLoading, setIsLoading] = useState(true)
    const [error, setError] = useState<Error | null>(null)

    useEffect(() => {
        let mounted = true

        const fetchSharedCanvas = async () => {
            try {
                setIsLoading(true)
                setError(null)
                console.log('DEBUG: Fetching shared canvas with shareId:', shareId)
                const data = await getCanvasByShareId(shareId)
                if (mounted) {
                    console.log('DEBUG: Shared canvas data received:', data)
                    setCanvas(data)
                }
            } catch (err) {
                if (mounted) {
                    console.error('DEBUG: Error fetching shared canvas:', err)
                    setError(err instanceof Error ? err : new Error('Failed to fetch shared canvas data'))
                }
            } finally {
                if (mounted) {
                    setIsLoading(false)
                }
            }
        }

        fetchSharedCanvas()

        return () => {
            mounted = false
        }
    }, [shareId])

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-screen">
                <Loader2 className="w-8 h-8 animate-spin" />
            </div>
        )
    }

    if (error) {
        return (
            <div className="flex items-center justify-center h-screen">
                <div className="text-center">
                    <h1 className="text-2xl font-bold text-red-600 mb-4">Error Loading Canvas</h1>
                    <p className="text-gray-600">{error.message}</p>
                </div>
            </div>
        )
    }

    if (!canvas) {
        return (
            <div className="flex items-center justify-center h-screen">
                <div className="text-center">
                    <h1 className="text-2xl font-bold text-gray-600 mb-4">Canvas Not Found</h1>
                    <p className="text-gray-500">The shared canvas could not be found or is no longer available.</p>
                </div>
            </div>
        )
    }

    return (
        <CanvasProvider>
            <div className="flex flex-col w-screen h-screen">
                <div className="bg-white border-b px-6 py-4">
                    <h1 className="text-xl font-semibold text-gray-900">{canvas.name || 'Shared Canvas'}</h1>
                    <p className="text-sm text-gray-500 mt-1">Shared Canvas - View Only</p>
                </div>

                <div className="flex-1 w-full">
                    <CanvasExcali
                        canvasId={canvas.id}
                        initialData={canvas?.data}
                    />
                </div>
            </div>
        </CanvasProvider>
    )
} 