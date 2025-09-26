import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { WhatsAppTelegramAd } from '@/types/types'
import { MessageSquare, Info, ArrowLeft, CheckCircle, XCircle, AlertTriangle, Download } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

interface WhatsappTelegramAdCardProps {
    ad: WhatsAppTelegramAd
    index: number
}

// Component to render HTML content with clickable links
function ClickableHtmlContent({ htmlContent }: { htmlContent: string }) {
    // Parse HTML and convert anchor tags to clickable React elements
    const parseHtmlToReact = (html: string) => {
        const parts: React.ReactNode[] = []
        let lastIndex = 0

        // Find all anchor tags
        const anchorRegex = /<a[^>]+href=["']([^"']+)["'][^>]*>([^<]+)<\/a>/gi
        let match

        while ((match = anchorRegex.exec(html)) !== null) {
            // Add text before the anchor tag
            if (match.index > lastIndex) {
                const beforeText = html.slice(lastIndex, match.index)
                if (beforeText) {
                    parts.push(beforeText)
                }
            }

            // Add the clickable link
            const url = match[1]
            const linkText = match[2]
            parts.push(
                <a
                    key={match.index}
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-400 hover:text-blue-300 underline cursor-pointer"
                    onClick={(e) => {
                        e.preventDefault()
                        window.open(url, '_blank', 'noopener,noreferrer')
                    }}
                >
                    {linkText}
                </a>
            )

            lastIndex = match.index + match[0].length
        }

        // Add remaining text after the last anchor tag
        if (lastIndex < html.length) {
            const remainingText = html.slice(lastIndex)
            if (remainingText) {
                parts.push(remainingText)
            }
        }

        return parts
    }

    const reactContent = parseHtmlToReact(htmlContent)

    return (
        <p className="text-slate-200 leading-relaxed whitespace-pre-wrap">
            {reactContent}
        </p>
    )
}

export default function WhatsappTelegramAdCard({
    ad,
    index
}: WhatsappTelegramAdCardProps) {
    const [isFlipped, setIsFlipped] = useState(false)

    const handleFlip = () => {
        setIsFlipped(!isFlipped)
    }

    const handleDownload = async () => {
        try {
            // Convert base64 image to blob and download as PNG
            if (ad.image_url) {
                // Check if it's a data URL (base64)
                if (ad.image_url.startsWith('data:image/')) {
                    const link = document.createElement('a')
                    link.href = ad.image_url
                    link.download = `whatsapp-telegram-ad-${index + 1}.png`
                    document.body.appendChild(link)
                    link.click()
                    document.body.removeChild(link)
                } else {
                    // For regular URLs, fetch and download
                    const response = await fetch(ad.image_url)
                    const blob = await response.blob()
                    const url = URL.createObjectURL(blob)

                    const link = document.createElement('a')
                    link.href = url
                    link.download = `whatsapp-telegram-ad-${index + 1}.png`
                    document.body.appendChild(link)
                    link.click()
                    document.body.removeChild(link)

                    URL.revokeObjectURL(url)
                }

                // Copy ad text to clipboard
                if (ad.copy) {
                    await navigator.clipboard.writeText(ad.copy)
                    toast.success('Image downloaded and copy text copied to clipboard!')
                } else {
                    toast.success('Image downloaded successfully!')
                }
            } else {
                toast.error('No image available to download')
            }
        } catch (error) {
            console.error('Download failed:', error)
            toast.error('Failed to download image or copy text')
        }
    }

    return (
        <div className="relative w-full" style={{ perspective: '1000px' }}>
            {/* Card Container with Flip Animation */}
            <div
                className="relative w-full transition-all duration-700"
                style={{
                    transformStyle: 'preserve-3d',
                    transform: isFlipped ? 'rotateY(180deg)' : 'rotateY(0deg)',
                    minHeight: 'fit-content'
                }}
            >
                {/* Front Side - Original Ad */}
                <div
                    className="w-full"
                    style={{
                        backfaceVisibility: 'hidden',
                        transform: 'rotateY(0deg)'
                    }}
                >
                    <Card className="bg-slate-700 border-slate-600 overflow-hidden">
                        <CardHeader className="pb-3">
                            <div className="flex items-center justify-between">
                                <CardTitle className="text-white text-sm font-medium">
                                    <MessageSquare className="w-4 h-4 inline mr-2" />
                                    WhatsApp/Telegram Ad #{index + 1}
                                </CardTitle>
                                <div className="flex items-center gap-2">
                                    <Badge variant="secondary" className="bg-blue-600 text-white">
                                        Generated
                                    </Badge>

                                    {/* Compliance Status Badge */}
                                    {ad.compliance_result && (
                                        <Badge className={
                                            ad.compliance_result.status === 'COMPLIANT'
                                                ? 'bg-green-600 text-white'
                                                : 'bg-red-600 text-white'
                                        }>
                                            {ad.compliance_result.status === 'COMPLIANT' ? (
                                                <CheckCircle className="w-3 h-3 mr-1" />
                                            ) : (
                                                <XCircle className="w-3 h-3 mr-1" />
                                            )}
                                            {ad.compliance_result.status}
                                        </Badge>
                                    )}

                                    {ad.compliance_error && (
                                        <Badge className="bg-yellow-600 text-white">
                                            <AlertTriangle className="w-3 h-3 mr-1" />
                                            Error
                                        </Badge>
                                    )}

                                    {/* Download Button */}
                                    <Button
                                        onClick={handleDownload}
                                        size="sm"
                                        variant="ghost"
                                        className="h-6 w-6 p-0 text-slate-400 hover:text-white hover:bg-slate-600"
                                        title="Download Image & Copy Text"
                                    >
                                        <Download className="w-4 h-4" />
                                    </Button>
                                    {/* Flip Button */}
                                    <Button
                                        onClick={handleFlip}
                                        size="sm"
                                        variant="ghost"
                                        className="h-6 w-6 p-0 text-slate-400 hover:text-white hover:bg-slate-600"
                                        title="View Visual Description"
                                    >
                                        <Info className="w-4 h-4" />
                                    </Button>
                                </div>
                            </div>
                        </CardHeader>

                        <CardContent className="space-y-4">
                            {/* Image Section */}
                            <div className="w-full bg-slate-600 rounded-lg overflow-hidden">
                                {ad.image_url ? (
                                    <img
                                        src={ad.image_url}
                                        alt={ad.visual_description || 'Generated ad image'}
                                        className="w-full h-auto object-contain"
                                        onError={(e) => {
                                            // Fallback to placeholder if image fails to load
                                            e.currentTarget.style.display = 'none'
                                            e.currentTarget.nextElementSibling?.classList.remove('hidden')
                                        }}
                                    />
                                ) : null}
                                {/* Fallback placeholder */}
                                <div className={`w-full min-h-[200px] flex items-center justify-center text-slate-400 ${ad.image_url ? 'hidden' : ''}`}>
                                    <div className="text-center">
                                        <MessageSquare className="w-12 h-12 mx-auto mb-2 opacity-50" />
                                        <p className="text-sm">Ad Image</p>
                                        {ad.visual_description && (
                                            <p className="text-xs mt-1 opacity-75 max-w-48 mx-auto">
                                                {ad.visual_description}
                                            </p>
                                        )}
                                    </div>
                                </div>
                            </div>

                            {/* Compliance Details - Directly below image */}
                            {ad.compliance_result && (
                                <div className={`mt-3 p-3 rounded-lg border ${ad.compliance_result.status === 'COMPLIANT'
                                    ? 'bg-green-500/10 border-green-500/30'
                                    : 'bg-red-500/10 border-red-500/30'
                                    }`}>
                                    <div className="flex items-center gap-2 mb-2">
                                        {ad.compliance_result.status === 'COMPLIANT' ? (
                                            <CheckCircle className="w-4 h-4 text-green-400" />
                                        ) : (
                                            <XCircle className="w-4 h-4 text-red-400" />
                                        )}
                                        <span className={`font-medium text-sm ${ad.compliance_result.status === 'COMPLIANT'
                                            ? 'text-green-400'
                                            : 'text-red-400'
                                            }`}>
                                            {ad.compliance_result.status === 'COMPLIANT' ? 'Cobocop Approved' : 'Compliance Issues Detected'}
                                        </span>
                                        {ad.compliance_result.severity && ad.compliance_result.severity !== 'N/A' && (
                                            <Badge className={`text-xs ${ad.compliance_result.severity === 'MAJOR'
                                                ? 'bg-red-600 text-white'
                                                : 'bg-yellow-600 text-white'
                                                }`}>
                                                {ad.compliance_result.severity} SEVERITY
                                            </Badge>
                                        )}
                                    </div>

                                    <p className="text-xs text-slate-300 mb-2">
                                        {ad.compliance_result.evidence}
                                    </p>

                                    {ad.compliance_result.recommendation && (
                                        <div className="p-2 rounded bg-yellow-500/10 border border-yellow-500/20">
                                            <div className="flex items-center gap-1 mb-1">
                                                <AlertTriangle className="w-3 h-3 text-yellow-400" />
                                                <span className="text-xs font-medium text-yellow-400">Recommendation</span>
                                            </div>
                                            <p className="text-xs text-slate-300">
                                                {ad.compliance_result.recommendation}
                                            </p>
                                        </div>
                                    )}
                                </div>
                            )}

                            {ad.compliance_error && (
                                <div className="mt-3 p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                                    <div className="flex items-center gap-2 mb-2">
                                        <AlertTriangle className="w-4 h-4 text-yellow-400" />
                                        <span className="font-medium text-yellow-400 text-sm">Compliance Check Error</span>
                                    </div>
                                    <p className="text-xs text-slate-300">
                                        {ad.compliance_error}
                                    </p>
                                </div>
                            )}

                            {/* Copy Section */}
                            <div className="space-y-3">
                                {/* Main copy with clickable inline links */}
                                <div>
                                    <ClickableHtmlContent htmlContent={ad.copy} />
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                </div>

                {/* Back Side - Visual Description */}
                <div
                    className="absolute top-0 left-0 w-full h-full"
                    style={{
                        backfaceVisibility: 'hidden',
                        transform: 'rotateY(180deg)'
                    }}
                >
                    <Card className="bg-slate-700 border-slate-600 overflow-hidden h-full flex flex-col">
                        <CardHeader className="pb-3 flex-shrink-0">
                            <div className="flex items-center justify-between">
                                <CardTitle className="text-white text-sm font-medium">
                                    <MessageSquare className="w-4 h-4 inline mr-2" />
                                    Rationale #{index + 1}
                                </CardTitle>
                                <div className="flex items-center gap-2">
                                    <Badge variant="secondary" className="bg-purple-600 text-white">
                                        {ad.visual_method || 'Visual Concept'}
                                    </Badge>
                                    {/* Back Flip Button */}
                                    <Button
                                        onClick={handleFlip}
                                        size="sm"
                                        variant="ghost"
                                        className="h-6 w-6 p-0 text-slate-400 hover:text-white hover:bg-slate-600"
                                        title="Back to Ad"
                                    >
                                        <ArrowLeft className="w-4 h-4" />
                                    </Button>
                                </div>
                            </div>
                        </CardHeader>

                        <CardContent className="flex-1 overflow-y-auto">
                            {/* Visual Description Content */}
                            <div className="space-y-4">
                                <div className="bg-slate-600 rounded-lg p-4">
                                    <h4 className="text-white font-medium text-sm mb-3 flex items-center">
                                        <Info className="w-4 h-4 mr-2 text-blue-400" />
                                        Visual Concept Description
                                    </h4>
                                    <div className="text-slate-200 text-sm leading-relaxed">
                                        {ad.visual_description ? (
                                            <p>{ad.visual_description}</p>
                                        ) : (
                                            <p className="text-slate-400 italic">
                                                No visual description available for this ad.
                                            </p>
                                        )}
                                    </div>
                                </div>

                                {/* Compliance Details on back side */}
                                {ad.compliance_result && (
                                    <div className={`p-3 rounded-lg border ${ad.compliance_result.status === 'COMPLIANT'
                                        ? 'bg-green-500/10 border-green-500/30'
                                        : 'bg-red-500/10 border-red-500/30'
                                        }`}>
                                        <h4 className="text-white font-medium text-sm mb-3 flex items-center">
                                            <CheckCircle className="w-4 h-4 mr-2 text-blue-400" />
                                            Compliance Status
                                        </h4>
                                        <div className="space-y-2">
                                            <div className="flex items-center gap-2">
                                                {ad.compliance_result.status === 'COMPLIANT' ? (
                                                    <CheckCircle className="w-4 h-4 text-green-400" />
                                                ) : (
                                                    <XCircle className="w-4 h-4 text-red-400" />
                                                )}
                                                <span className={`font-medium text-sm ${ad.compliance_result.status === 'COMPLIANT'
                                                    ? 'text-green-400'
                                                    : 'text-red-400'
                                                    }`}>
                                                    {ad.compliance_result.status === 'COMPLIANT' ? 'Cobocop Approved' : 'Compliance Issues Detected'}
                                                </span>
                                                {ad.compliance_result.severity && ad.compliance_result.severity !== 'N/A' && (
                                                    <Badge className={`text-xs ${ad.compliance_result.severity === 'MAJOR'
                                                        ? 'bg-red-600 text-white'
                                                        : 'bg-yellow-600 text-white'
                                                        }`}>
                                                        {ad.compliance_result.severity} SEVERITY
                                                    </Badge>
                                                )}
                                            </div>

                                            <p className="text-xs text-slate-300">
                                                {ad.compliance_result.evidence}
                                            </p>

                                            {ad.compliance_result.recommendation && (
                                                <div className="p-2 rounded bg-yellow-500/10 border border-yellow-500/20">
                                                    <div className="flex items-center gap-1 mb-1">
                                                        <AlertTriangle className="w-3 h-3 text-yellow-400" />
                                                        <span className="text-xs font-medium text-yellow-400">Recommendation</span>
                                                    </div>
                                                    <p className="text-xs text-slate-300">
                                                        {ad.compliance_result.recommendation}
                                                    </p>
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                )}

                                {ad.compliance_error && (
                                    <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                                        <h4 className="text-yellow-400 font-medium text-sm mb-2 flex items-center">
                                            <AlertTriangle className="w-4 h-4 mr-2" />
                                            Compliance Check Error
                                        </h4>
                                        <p className="text-xs text-slate-300">
                                            {ad.compliance_error}
                                        </p>
                                    </div>
                                )}                                {/* Visual Benefit Integration */}
                                {ad.visual_benefit_integration && (
                                    <div className="bg-slate-600 rounded-lg p-4">
                                        <h4 className="text-white font-medium text-sm mb-3 flex items-center">
                                            <Info className="w-4 h-4 mr-2 text-green-400" />
                                            Visual Benefit Integration
                                        </h4>
                                        <div className="text-slate-200 text-sm leading-relaxed">
                                            <p>{ad.visual_benefit_integration}</p>
                                        </div>
                                    </div>
                                )}

                                {/* Visual Instant Understanding */}
                                {ad.visual_instant_understanding && (
                                    <div className="bg-slate-600 rounded-lg p-4">
                                        <h4 className="text-white font-medium text-sm mb-3 flex items-center">
                                            <Info className="w-4 h-4 mr-2 text-yellow-400" />
                                            Visual Instant Understanding
                                        </h4>
                                        <div className="text-slate-200 text-sm leading-relaxed">
                                            <p>{ad.visual_instant_understanding}</p>
                                        </div>
                                    </div>
                                )}

                                {/* Copy Text Psychological Elements */}
                                {ad.copy_text_psychological_elements_used && (
                                    <div className="bg-slate-600 rounded-lg p-4">
                                        <h4 className="text-white font-medium text-sm mb-3 flex items-center">
                                            <Info className="w-4 h-4 mr-2 text-orange-400" />
                                            Copy Text Psychological Elements
                                        </h4>
                                        <div className="text-slate-200 text-sm leading-relaxed">
                                            <p>{ad.copy_text_psychological_elements_used}</p>
                                        </div>
                                    </div>
                                )}


                            </div>
                        </CardContent>
                    </Card>
                </div>
            </div>
            {/* CSS classes are handled by inline styles above */}
        </div>
    )
} 