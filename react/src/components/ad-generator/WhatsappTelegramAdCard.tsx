import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { WhatsAppTelegramAd } from '@/types/types'
import { MessageSquare, Info, ArrowLeft, CheckCircle, XCircle, AlertTriangle, Download, Edit3 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { validateReferralUrl } from '@/utils/referralUrlValidator'

interface WhatsappTelegramAdCardProps {
    ad: WhatsAppTelegramAd
    index: number
}

// Component to render HTML content with clickable and editable links
function ClickableHtmlContent({
    htmlContent,
    onUrlChange
}: {
    htmlContent: string
    onUrlChange?: (oldUrl: string, newUrl: string) => void
}) {
    const [editingUrl, setEditingUrl] = useState<string | null>(null)
    const [tempUrl, setTempUrl] = useState<string>('')
    const [urlValidationError, setUrlValidationError] = useState<string>('')

    // Function to validate if a string is a valid URL
    const isValidUrl = (string: string) => {
        try {
            const url = new URL(string)
            return url.protocol === 'http:' || url.protocol === 'https:'
        } catch (_) {
            return false
        }
    }

    // Parse HTML and convert anchor tags or plain URLs to clickable React elements
    const parseHtmlToReact = (html: string) => {
        const parts: React.ReactNode[] = []
        let lastIndex = 0

        // First, try to find HTML anchor tags
        const anchorRegex = /<a[^>]+href=["']([^"']+)["'][^>]*>([^<]+)<\/a>/gi

        // If no anchor tags found, look for plain URLs
        const urlRegex = /(https?:\/\/[^\s]+)/gi

        let matches: Array<{
            type: 'html' | 'plain'
            index: number
            length: number
            url: string
            text: string
        }> = []
        let match

        // Check for HTML anchor tags first
        while ((match = anchorRegex.exec(html)) !== null) {
            matches.push({
                type: 'html',
                index: match.index,
                length: match[0].length,
                url: match[1],
                text: match[2]
            })
        }

        // If no HTML tags found, look for plain URLs
        if (matches.length === 0) {
            while ((match = urlRegex.exec(html)) !== null) {
                matches.push({
                    type: 'plain',
                    index: match.index,
                    length: match[0].length,
                    url: match[1],
                    text: match[1] // For plain URLs, text is same as URL
                })
            }
        }

        // Sort matches by index
        matches.sort((a, b) => a.index - b.index)

        // Process matches
        matches.forEach((matchItem, matchIndex) => {
            // Add text before the match
            if (matchItem.index > lastIndex) {
                const beforeText = html.slice(lastIndex, matchItem.index)
                if (beforeText) {
                    parts.push(beforeText)
                }
            }

            // Check if this URL is being edited
            if (editingUrl === matchItem.url) {
                // Validate without triggering state update during render
                const validationResult = validateReferralUrl(tempUrl)
                const isUrlValid = validationResult.isValid

                parts.push(
                    <div key={`edit-container-${matchItem.index}`} className="inline-flex flex-col gap-1 my-1">
                        <input
                            key={`edit-${matchItem.index}`}
                            type="text"
                            value={tempUrl}
                            onChange={(e) => {
                                const newValue = e.target.value
                                setTempUrl(newValue)
                                // Update error state in event handler (not during render)
                                const result = validateReferralUrl(newValue)
                                setUrlValidationError(result.errorMessage)
                            }}
                            onBlur={() => {
                                const result = validateReferralUrl(tempUrl.trim())
                                if (tempUrl !== matchItem.url && tempUrl.trim() !== '' && result.isValid) {
                                    onUrlChange?.(matchItem.url, tempUrl.trim())
                                    setEditingUrl(null)
                                    setUrlValidationError('')
                                } else {
                                    // If invalid URL, show error toast and keep edit mode open
                                    if (!result.isValid) {
                                        toast.error(`Invalid referral link: ${result.errorMessage}`)
                                        setUrlValidationError(result.errorMessage)
                                    } else {
                                        // If URL unchanged, just close edit mode
                                        setEditingUrl(null)
                                        setUrlValidationError('')
                                    }
                                }
                            }}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter') {
                                    const result = validateReferralUrl(tempUrl.trim())
                                    if (tempUrl !== matchItem.url && tempUrl.trim() !== '' && result.isValid) {
                                        onUrlChange?.(matchItem.url, tempUrl.trim())
                                        setEditingUrl(null)
                                        setUrlValidationError('')
                                    } else {
                                        // If invalid URL, show error toast and keep edit mode open
                                        if (!result.isValid) {
                                            toast.error(`Invalid referral link: ${result.errorMessage}`)
                                            setUrlValidationError(result.errorMessage)
                                        }
                                    }
                                }
                                if (e.key === 'Escape') {
                                    setTempUrl(matchItem.url) // Reset to original
                                    setEditingUrl(null)
                                    setUrlValidationError('')
                                }
                            }}
                            className={`bg-slate-700 rounded px-2 py-1 text-sm w-full max-w-[400px] min-w-[200px] ${isUrlValid
                                ? 'text-blue-400 border border-blue-500'
                                : 'text-red-400 border-2 border-red-500'
                                }`}
                            autoFocus
                        />
                        {!isUrlValid && validationResult.errorMessage && (
                            <span className="text-red-400 text-xs max-w-[400px] px-2">
                                {validationResult.errorMessage}
                            </span>
                        )}
                    </div>
                )
            } else {
                // Show link with edit button on hover
                parts.push(
                    <span key={`link-${matchItem.index}`} className="group inline-flex items-center gap-1">
                        <a
                            href={matchItem.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-blue-400 hover:text-blue-300 underline cursor-pointer break-all"
                            onClick={(e) => {
                                e.preventDefault()
                                window.open(matchItem.url, '_blank', 'noopener,noreferrer')
                            }}
                        >
                            {matchItem.text}
                        </a>
                        <button
                            onClick={() => {
                                setTempUrl(matchItem.url)
                                setEditingUrl(matchItem.url)
                            }}
                            className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-slate-200 ml-1 p-1 rounded hover:bg-slate-700 transition-opacity"
                            title="Edit link"
                        >
                            <Edit3 className="w-3 h-3" />
                        </button>
                    </span>
                )
            }

            lastIndex = matchItem.index + matchItem.length
        })

        // Add remaining text after the last match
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
        <p className="text-slate-200 leading-relaxed whitespace-pre-wrap break-words overflow-wrap-anywhere">
            {reactContent}
        </p>
    )
}

export default function WhatsappTelegramAdCard({
    ad,
    index
}: WhatsappTelegramAdCardProps) {
    const [isFlipped, setIsFlipped] = useState(false)
    const [modifiedCopy, setModifiedCopy] = useState(ad.copy)

    // Debug compliance data
    console.log('🔍 Ad Card Compliance Data:', {
        adIndex: index,
        headline: ad.headline,
        complianceResult: ad.compliance_result,
        status: ad.compliance_result?.status,
        statusType: typeof ad.compliance_result?.status,
        isCompliant: ad.compliance_result?.status === 'COMPLIANT'
    })

    const handleFlip = () => {
        setIsFlipped(!isFlipped)
    }

    const handleUrlChange = (oldUrl: string, newUrl: string) => {
        // Replace the URL in the copy text
        const updatedCopy = modifiedCopy.replace(oldUrl, newUrl)
        setModifiedCopy(updatedCopy)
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

                // Copy modified ad text to clipboard
                if (modifiedCopy) {
                    await navigator.clipboard.writeText(modifiedCopy)
                    toast.success('Image downloaded and modified copy text copied to clipboard!')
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
                                    Ad #{index + 1}
                                </CardTitle>
                                <div className="flex items-center gap-2">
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
                                            console.error('❌ Image failed to load:', {
                                                src: ad.image_url,
                                                isBase64: ad.image_url?.startsWith('data:'),
                                                length: ad.image_url?.length,
                                                adIndex: index
                                            })
                                            // Fallback to placeholder if image fails to load
                                            e.currentTarget.style.display = 'none'
                                            e.currentTarget.nextElementSibling?.classList.remove('hidden')
                                        }}
                                        onLoad={() => {
                                            console.log('✅ Image loaded successfully:', {
                                                src: ad.image_url?.substring(0, 50) + '...',
                                                isBase64: ad.image_url?.startsWith('data:'),
                                                adIndex: index
                                            })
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

                            {/* Copy Section */}
                            <div className="space-y-3">
                                {/* Main copy with clickable and editable inline links */}
                                <div className="relative">
                                    <ClickableHtmlContent
                                        htmlContent={modifiedCopy}
                                        onUrlChange={handleUrlChange}
                                    />
                                    <div className="mt-2 text-xs text-slate-400">
                                        💡 Hover over links to edit them
                                    </div>
                                </div>
                            </div>

                            {/* Compliance Details - Below copy text */}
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

                                {/* Visual Benefit Integration */}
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