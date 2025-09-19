import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { Loader2, MessageSquare } from 'lucide-react'

interface WhatsappTelegramAdFormProps {
    onGenerate: (productName: string, referralUrl: string) => void
    isGenerating: boolean
}

// Available product options
const PRODUCT_OPTIONS = [
    { value: 'CFDs', label: 'CFDs' },
    { value: 'Digital Options', label: 'Digital Options' },
    { value: 'Turbos', label: 'Turbos' }
]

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
                <Select value={productName} onValueChange={setProductName} required>
                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                        <SelectValue placeholder="Select a product..." />
                    </SelectTrigger>
                    <SelectContent className="bg-slate-700 border-slate-600">
                        {PRODUCT_OPTIONS.map((product) => (
                            <SelectItem
                                key={product.value}
                                value={product.value}
                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                            >
                                {product.label}
                            </SelectItem>
                        ))}
                    </SelectContent>
                </Select>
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
                disabled={isGenerating || !productName}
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