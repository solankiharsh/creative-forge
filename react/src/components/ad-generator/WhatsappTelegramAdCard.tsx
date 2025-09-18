import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { WhatsAppTelegramAd } from '@/types/types'
import { MessageSquare } from 'lucide-react'

interface WhatsappTelegramAdCardProps {
    ad: WhatsAppTelegramAd
    index: number
}

export default function WhatsappTelegramAdCard({
    ad,
    index
}: WhatsappTelegramAdCardProps) {
    return (
        <Card className="bg-slate-700 border-slate-600 overflow-hidden">
            <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                    <CardTitle className="text-white text-sm font-medium">
                        <MessageSquare className="w-4 h-4 inline mr-2" />
                        WhatsApp/Telegram Ad #{index + 1}
                    </CardTitle>
                    <Badge variant="secondary" className="bg-blue-600 text-white">
                        Generated
                    </Badge>
                </div>
            </CardHeader>

            <CardContent className="space-y-4">
                {/* Image Section */}
                <div className="w-full aspect-video bg-slate-600 rounded-lg overflow-hidden">
                    {ad.image_url ? (
                        <img
                            src={ad.image_url}
                            alt={ad.visual_description || 'Generated ad image'}
                            className="w-full h-full object-cover"
                            onError={(e) => {
                                // Fallback to placeholder if image fails to load
                                e.currentTarget.style.display = 'none'
                                e.currentTarget.nextElementSibling?.classList.remove('hidden')
                            }}
                        />
                    ) : null}
                    {/* Fallback placeholder */}
                    <div className={`w-full h-full flex items-center justify-center text-slate-400 ${ad.image_url ? 'hidden' : ''}`}>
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

                    {/* Main copy */}
                    <div>
                        <p className="text-slate-200 leading-relaxed whitespace-pre-wrap">
                            {ad.copy}
                        </p>
                    </div>
                </div>

            </CardContent>
        </Card>
    )
} 