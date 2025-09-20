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
    brand_tone: string
    primary_objective: string
    num_concepts: number
    num_ads_per_concept: number
    image_aspect_ratio: string
    synthesis_approach: string
}

// Available product options
const PRODUCT_OPTIONS = [
    { value: 'CFDs', label: 'CFDs' },
    { value: 'Digital Options', label: 'Digital Options' },
    { value: 'Turbos', label: 'Turbos' }
]

// Enhanced generation options
const BRAND_TONES = [
    { value: 'professional', label: 'Professional', description: 'Clean, reliable business communication' },
    { value: 'casual_friendly', label: 'Casual & Friendly', description: 'Approachable, warm communication' },
    { value: 'urgent_action', label: 'Urgent & Action-Oriented', description: 'Direct, compelling immediate action' },
    { value: 'expert_authoritative', label: 'Expert & Authoritative', description: 'Data-driven expertise with sophistication' }
]

const PRIMARY_OBJECTIVES = [
    { value: 'brand_awareness', label: 'Brand Awareness', description: 'Visibility and recognition' },
    { value: 'lead_generation', label: 'Lead Generation', description: 'Capture potential customers' },
    { value: 'drive_sales', label: 'Drive Sales', description: 'Convert prospects to customers' },
    { value: 'engagement', label: 'Engagement', description: 'Build community and interactions' }
]

const SYNTHESIS_APPROACHES = [
    { value: '2-layer', label: '2-Layer Synthesis', description: 'Psychological trigger + stylistic voice' },
    { value: '3-layer', label: '3-Layer Synthesis', description: 'Trigger + voice + formula category' }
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

    // Enhanced options state - always use enhanced mode now
    const [enhancedOptions, setEnhancedOptions] = useState<EnhancedOptions>({
        brand_tone: 'professional',
        primary_objective: 'drive_sales',
        num_concepts: 1,
        num_ads_per_concept: 3,
        image_aspect_ratio: '16:9',
        synthesis_approach: '3-layer'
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
                    <span>Uses Big Ideas Generator + Advanced Headlines for caliber concepts with sophisticated copy generation</span>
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
                            {/* Brand Tone */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Brand Tone</Label>
                                <Select
                                    value={enhancedOptions.brand_tone}
                                    onValueChange={(value) => updateEnhancedOption('brand_tone', value)}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {BRAND_TONES.map((tone) => (
                                            <SelectItem
                                                key={tone.value}
                                                value={tone.value}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                <div>
                                                    <div className="font-medium">{tone.label}</div>
                                                    <div className="text-xs text-slate-400">{tone.description}</div>
                                                </div>
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>

                            {/* Primary Objective */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Primary Objective</Label>
                                <Select
                                    value={enhancedOptions.primary_objective}
                                    onValueChange={(value) => updateEnhancedOption('primary_objective', value)}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {PRIMARY_OBJECTIVES.map((obj) => (
                                            <SelectItem
                                                key={obj.value}
                                                value={obj.value}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                <div>
                                                    <div className="font-medium">{obj.label}</div>
                                                    <div className="text-xs text-slate-400">{obj.description}</div>
                                                </div>
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>

                            {/* Number of Concepts */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Number of Concepts</Label>
                                <Select
                                    value={enhancedOptions.num_concepts.toString()}
                                    onValueChange={(value) => updateEnhancedOption('num_concepts', parseInt(value))}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {[1, 2, 3].map((num) => (
                                            <SelectItem
                                                key={num}
                                                value={num.toString()}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                {num} concept{num > 1 ? 's' : ''}
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>

                            {/* Number of Ads per Concept */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Ads per Concept</Label>
                                <Select
                                    value={enhancedOptions.num_ads_per_concept.toString()}
                                    onValueChange={(value) => updateEnhancedOption('num_ads_per_concept', parseInt(value))}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {[1, 2, 3, 4, 5].map((num) => (
                                            <SelectItem
                                                key={num}
                                                value={num.toString()}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                {num} ad{num > 1 ? 's' : ''} per concept ({enhancedOptions.num_concepts * num} total)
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

                            {/* Synthesis Approach */}
                            <div className="space-y-2">
                                <Label className="text-white text-sm">Synthesis Approach</Label>
                                <Select
                                    value={enhancedOptions.synthesis_approach}
                                    onValueChange={(value) => updateEnhancedOption('synthesis_approach', value)}
                                >
                                    <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent className="bg-slate-700 border-slate-600">
                                        {SYNTHESIS_APPROACHES.map((approach) => (
                                            <SelectItem
                                                key={approach.value}
                                                value={approach.value}
                                                className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                            >
                                                <div>
                                                    <div className="font-medium">{approach.label}</div>
                                                    <div className="text-xs text-slate-400">{approach.description}</div>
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
                        Generate Premium Ads ({enhancedOptions.num_concepts * enhancedOptions.num_ads_per_concept} ads)
                    </>
                )}
            </Button>

            <p className="text-xs text-slate-400 text-center">
                Premium generation uses Big Ideas Generator and Advanced Headlines for Apple/Nike caliber campaigns
            </p>
        </form>
    )
} 