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
import { Loader2, MessageSquare, Sparkles, Settings } from 'lucide-react'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import {
    Collapsible,
    CollapsibleContent,
    CollapsibleTrigger,
} from '@/components/ui/collapsible'

interface WhatsappTelegramAdFormProps {
    onGenerate?: (productName: string, referralUrl: string) => void // Keep for compatibility but won't be used
    onGenerateEnhanced?: (productName: string, referralUrl: string, options: EnhancedOptions) => void
    isGenerating: boolean
}

interface EnhancedOptions {
    num_ads: number
    image_aspect_ratio: string
}

// Available product options
const PRODUCT_OPTIONS = [
    { value: 'CFDs', label: 'CFDs' },
    { value: 'Digital Options', label: 'Digital Options' },
    { value: 'Turbos', label: 'Turbos' }
]

// Number of ads options
const NUM_ADS_OPTIONS = [
    { value: 1, label: '1 Ad', description: 'Single ad generation' },
    { value: 2, label: '2 Ads', description: 'Two different ad variations' },
    { value: 3, label: '3 Ads', description: 'Three different ad variations' },
    { value: 4, label: '4 Ads', description: 'Four different ad variations' },
    { value: 5, label: '5 Ads', description: 'Five different ad variations' }
]

// Image aspect ratio options
const ASPECT_RATIOS = [
    { value: '1:1', label: '1:1 (Square)', description: 'Perfect for social media posts' },
    { value: '4:3', label: '4:3 (Landscape)', description: 'Traditional landscape format' },
    { value: '3:4', label: '3:4 (Portrait)', description: 'Mobile-friendly vertical format' },
    { value: '16:9', label: '16:9 (Widescreen)', description: 'Widescreen format' },
    { value: '9:16', label: '9:16 (Stories)', description: 'Perfect for Instagram/TikTok stories' }
]

export default function WhatsappTelegramAdForm({
    onGenerate,
    onGenerateEnhanced,
    isGenerating
}: WhatsappTelegramAdFormProps) {
    const [productName, setProductName] = useState('')
    const [referralUrl, setReferralUrl] = useState('')
    const [showAdvanced, setShowAdvanced] = useState(false)

    // Enhanced options state - simplified
    const [enhancedOptions, setEnhancedOptions] = useState<EnhancedOptions>({
        num_ads: 3,
        image_aspect_ratio: '16:9'
    })

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault()

        // Always use enhanced mode now
        if (onGenerateEnhanced) {
            onGenerateEnhanced(productName, referralUrl, enhancedOptions)
        }
    }

    const updateEnhancedOption = (key: keyof EnhancedOptions, value: string | number) => {
        setEnhancedOptions(prev => ({
            ...prev,
            [key]: value
        }))
    }

    return (
        <form onSubmit={handleSubmit} className="space-y-4">
            {/* Premium Mode Header */}
            <div className="space-y-3 p-4 bg-gradient-to-r from-purple-600/20 to-blue-600/20 rounded-lg border border-purple-400/30">
                <div className="flex items-center space-x-2">
                    <Sparkles className="w-5 h-5 text-yellow-400" />
                    <Label className="text-white font-medium">Chat Ads Generator</Label>
                    <Badge variant="secondary" className="text-xs bg-gradient-to-r from-purple-600 to-blue-600 text-white">Enhanced</Badge>
                </div>
                <div className="text-sm text-slate-300">
                    <span>Uses advanced AI extraction from product documents + sophisticated headline and copy generation</span>
                </div>
            </div>

            {/* Product Selection */}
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

            {/* Referral URL */}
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

            {/* Enhanced Options - Always Visible */}
            <div className="space-y-4 p-4 bg-slate-700/30 rounded-lg border border-slate-600">
                <div className="flex items-center justify-between">
                    <Label className="text-white font-medium">Enhanced Customization</Label>
                    <Collapsible open={showAdvanced} onOpenChange={setShowAdvanced}>
                        <CollapsibleTrigger asChild>
                            <Button variant="ghost" size="sm" className="text-slate-300 hover:text-white">
                                <Settings className="w-4 h-4 mr-2" />
                                {showAdvanced ? 'Hide' : 'Show'} Options
                            </Button>
                        </CollapsibleTrigger>

                        <CollapsibleContent className="space-y-4 mt-4">
                            {/* Number of Ads */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Number of Ads</Label>
                                <Select
                                    value={enhancedOptions.num_ads.toString()}
                                    onValueChange={(value) => updateEnhancedOption('num_ads', parseInt(value))}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {NUM_ADS_OPTIONS.map((option) => (
                                            <SelectItem
                                                key={option.value}
                                                value={option.value.toString()}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                <div>
                                                    <div className="font-medium">{option.label}</div>
                                                    <div className="text-xs text-slate-400">{option.description}</div>
                                                </div>
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>

                            {/* Image Aspect Ratio */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Image Aspect Ratio</Label>
                                <Select
                                    value={enhancedOptions.image_aspect_ratio}
                                    onValueChange={(value) => updateEnhancedOption('image_aspect_ratio', value)}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {ASPECT_RATIOS.map((ratio) => (
                                            <SelectItem
                                                key={ratio.value}
                                                value={ratio.value}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                <div>
                                                    <div className="font-medium">{ratio.label}</div>
                                                    <div className="text-xs text-slate-400">{ratio.description}</div>
                                                </div>
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                        </CollapsibleContent>
                    </Collapsible>
                </div>
            </div>

            {/* Generate Button */}
            <Button
                type="submit"
                disabled={isGenerating || !productName}
                className="w-full text-white bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700"
            >
                {isGenerating ? (
                    <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Generating Premium Ads...
                    </>
                ) : (
                    <>
                        <Sparkles className="w-4 h-4 mr-2" />
                        Generate Premium Ads ({enhancedOptions.num_ads} ads)
                    </>
                )}
            </Button>

            <p className="text-xs text-slate-400 text-center">
                Premium generation uses AI-powered document analysis and advanced headline generation for professional WhatsApp/Telegram ads
            </p>
        </form>
    )
} 