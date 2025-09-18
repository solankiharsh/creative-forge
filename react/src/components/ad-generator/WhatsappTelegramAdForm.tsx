import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Loader2, MessageSquare } from 'lucide-react'

interface WhatsappTelegramAdFormProps {
    onGenerate: (productName: string, referralUrl: string) => void
    isGenerating: boolean
}

export default function WhatsappTelegramAdForm({
    onGenerate,
    isGenerating
}: WhatsappTelegramAdFormProps) {
    const [productName, setProductName] = useState('')
    const [referralUrl, setReferralUrl] = useState('')

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault()
        onGenerate(productName, referralUrl)
    }

    return (
        <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
                <Label htmlFor="product-name" className="text-white">
                    Product Name *
                </Label>
                <Input
                    id="product-name"
                    type="text"
                    placeholder="Enter your product name..."
                    value={productName}
                    onChange={(e) => setProductName(e.target.value)}
                    className="bg-slate-700 border-slate-600 text-white placeholder-slate-400 focus:border-blue-500"
                    required
                />
            </div>

            <div className="space-y-2">
                <Label htmlFor="referral-url" className="text-white">
                    Referral URL
                </Label>
                <Input
                    id="referral-url"
                    type="url"
                    placeholder="https://example.com/ref/123"
                    value={referralUrl}
                    onChange={(e) => setReferralUrl(e.target.value)}
                    className="bg-slate-700 border-slate-600 text-white placeholder-slate-400 focus:border-blue-500"
                />
                <p className="text-sm text-slate-400">
                    Optional: Add your referral or landing page URL
                </p>
            </div>

            <Button
                type="submit"
                disabled={isGenerating || !productName.trim()}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white"
            >
                {isGenerating ? (
                    <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Generating...
                    </>
                ) : (
                    <>
                        <MessageSquare className="w-4 h-4 mr-2" />
                        Generate WhatsApp/Telegram Ads
                    </>
                )}
            </Button>
        </form>
    )
} 