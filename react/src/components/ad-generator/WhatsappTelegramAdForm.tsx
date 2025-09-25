import { useState, useEffect } from 'react'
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
import { listProducts, Product } from '@/api/products'

interface WhatsappTelegramAdFormProps {
    onGenerate?: (productName: string, referralUrl: string) => void // Keep for compatibility but won't be used
    onGenerateEnhanced?: (productName: string, referralUrl: string, options: EnhancedOptions) => void
    isGenerating: boolean
}

interface EnhancedOptions {
    num_ads: number
    image_aspect_ratio: string
}

// Product options will be loaded dynamically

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
    const [selectedCategory, setSelectedCategory] = useState('')
    const [selectedSubcategory, setSelectedSubcategory] = useState('')
    const [referralUrl, setReferralUrl] = useState('')
    const [showAdvanced, setShowAdvanced] = useState(false)
    const [products, setProducts] = useState<Record<string, Product>>({})
    const [loading, setLoading] = useState(true)

    // Enhanced options state - simplified
    const [enhancedOptions, setEnhancedOptions] = useState<EnhancedOptions>({
        num_ads: 3,
        image_aspect_ratio: '1:1'
    })

    // Load products on component mount
    useEffect(() => {
        const loadProducts = async () => {
            try {
                setLoading(true)
                const productsResponse = await listProducts()

                if (productsResponse.success) {
                    setProducts(productsResponse.products)
                } else {
                    console.error('Failed to load products:', productsResponse.error)
                }
            } catch (error) {
                console.error('Error loading products:', error)
            } finally {
                setLoading(false)
            }
        }

        loadProducts()
    }, [])

    // Handle category selection
    const handleCategoryChange = (category: string) => {
        setSelectedCategory(category)
        setSelectedSubcategory('') // Reset subcategory when category changes
    }

    // Handle subcategory selection
    const handleSubcategoryChange = (subcategory: string) => {
        setSelectedSubcategory(subcategory)
    }

    // Get the final product name for submission
    const getProductName = () => {
        if (selectedSubcategory) {
            return `${selectedCategory}/${selectedSubcategory}`
        }
        return selectedCategory
    }

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault()

        // Always use enhanced mode now
        if (onGenerateEnhanced) {
            onGenerateEnhanced(getProductName(), referralUrl, enhancedOptions)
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

            {/* Product Selection - Two Level Dropdown */}
            <div className="space-y-4">
                <div className="space-y-2">
                    <Label htmlFor="product-category" className="text-white">
                        Product Category *
                    </Label>
                    <Select
                        value={selectedCategory}
                        onValueChange={handleCategoryChange}
                        required
                        disabled={loading}
                    >
                        <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                            <SelectValue placeholder={loading ? "Loading categories..." : "Select a category..."} />
                        </SelectTrigger>
                        <SelectContent className="bg-slate-700 border-slate-600">
                            {Object.values(products).map((product) => (
                                <SelectItem
                                    key={product.value}
                                    value={product.value}
                                    className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                >
                                    {product.name}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>

                {/* Subcategory Selection - Only show if category has subcategories */}
                {selectedCategory && products[selectedCategory]?.subcategories?.length > 0 && (
                    <div className="space-y-2">
                        <Label htmlFor="product-subcategory" className="text-white">
                            {selectedCategory} Type *
                        </Label>
                        <Select
                            value={selectedSubcategory}
                            onValueChange={handleSubcategoryChange}
                            required
                        >
                            <SelectTrigger className="bg-slate-700 border-slate-600 text-white focus:border-blue-500">
                                <SelectValue placeholder={`Select ${selectedCategory} type...`} />
                            </SelectTrigger>
                            <SelectContent className="bg-slate-700 border-slate-600">
                                {products[selectedCategory].subcategories.map((subcategory) => (
                                    <SelectItem
                                        key={subcategory.value}
                                        value={subcategory.name}
                                        className="text-white hover:bg-slate-600 focus:bg-slate-600"
                                    >
                                        {subcategory.name}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                    </div>
                )}

                {loading && (
                    <div className="flex items-center space-x-2 text-sm text-slate-400">
                        <Loader2 className="w-4 h-4 animate-spin" />
                        <span>Loading products...</span>
                    </div>
                )}

                {/* Show selected product */}
                {selectedCategory && (
                    <div className="p-3 bg-slate-800 rounded-lg border border-slate-600">
                        <div className="text-sm text-slate-300">
                            <span className="font-medium">Selected Product:</span>
                        </div>
                        <div className="text-white font-medium">
                            {selectedSubcategory
                                ? `${selectedCategory} - ${selectedSubcategory}`
                                : selectedCategory
                            }
                        </div>
                    </div>
                )}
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
                disabled={isGenerating || !selectedCategory || (products[selectedCategory]?.subcategories?.length > 0 && !selectedSubcategory)}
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