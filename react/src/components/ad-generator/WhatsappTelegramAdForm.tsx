import React, { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import {
    Collapsible,
    CollapsibleContent,
    CollapsibleTrigger,
} from '@/components/ui/collapsible'
import { Sparkles, Loader2, ChevronDown } from 'lucide-react'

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
const IMAGE_ASPECT_RATIO_OPTIONS = [
    { value: '1:1', label: '1:1 Square', description: 'Perfect for social media posts' },
    { value: '16:9', label: '16:9 Landscape', description: 'Great for video thumbnails' },
    { value: '9:16', label: '9:16 Portrait', description: 'Ideal for mobile stories' },
    { value: '4:3', label: '4:3 Standard', description: 'Classic photo format' },
]

export default function WhatsappTelegramAdForm({
    onGenerate,
    onGenerateEnhanced,
    isGenerating
}: WhatsappTelegramAdFormProps) {
    const [selectedCategory, setSelectedCategory] = useState('Vanilla Options')
    const [selectedSubcategory, setSelectedSubcategory] = useState('')
    const [referralUrl, setReferralUrl] = useState('http://google.com')
    const [showAdvanced, setShowAdvanced] = useState(false)

    // Enhanced options state - simplified
    const [enhancedOptions, setEnhancedOptions] = useState<EnhancedOptions>({
        num_ads: 1,
        image_aspect_ratio: '1:1'
    })

    // Simplified product categories
    const categories = [
        'Vanilla Options',
        'Multipliers',
        'Accumulators',
        'Turbo Options',
        'Digital Options',
        'Business',
        'Forex',
        'Crypto'
    ] as const

    type CategoryType = typeof categories[number]

    // Subcategories - only Digital Options has subcategories, all others are standalone
    const subcategories: Record<CategoryType, string[]> = {
        'Vanilla Options': [], // No subcategories - standalone category
        'Multipliers': [], // No subcategories - standalone category
        'Accumulators': [], // No subcategories - standalone category
        'Turbo Options': [], // No subcategories - standalone category
        'Digital Options': [
            'In_Out',
            'Digits',
            'Touch_No Touch',
            'Reset Call_Reset Put',
            'High_Low Ticks',
            'Rise_Fall & Higher_Lower'
        ],
        'Business': [], // No subcategories - standalone category
        'Forex': [], // No subcategories - standalone category
        'Crypto': [] // No subcategories - standalone category
    }

    // Helper function to check if a category has subcategories
    const hasSubcategories = (category: CategoryType): boolean => {
        return subcategories[category] && subcategories[category].length > 0
    }

    // Helper function to check if the form is ready for submission
    const isFormValid = (): boolean => {
        if (!selectedCategory) return false

        // If category has subcategories, we need a subcategory selected
        if (hasSubcategories(selectedCategory as CategoryType)) {
            return !!selectedSubcategory
        }

        // If no subcategories, just having a category is enough
        return true
    }

    const handleCategoryChange = (category: string) => {
        setSelectedCategory(category)
        setSelectedSubcategory('') // Reset subcategory when category changes

        // If the category has no subcategories, we don't need to wait for subcategory selection
        if (!hasSubcategories(category as CategoryType)) {
            // Category is ready to use immediately
        }
    }

    const handleSubcategoryChange = (subcategory: string) => {
        setSelectedSubcategory(subcategory)
    }

    const updateEnhancedOption = (key: keyof EnhancedOptions, value: any) => {
        setEnhancedOptions(prev => ({
            ...prev,
            [key]: value
        }))
    }

    const getProductName = () => {
        if (selectedSubcategory) {
            return `${selectedCategory} - ${selectedSubcategory}`
        }
        return selectedCategory
    }

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault()

        // Validate form using helper function
        if (!isFormValid()) {
            if (!selectedCategory) {
                alert('Please select a product category')
            } else if (hasSubcategories(selectedCategory as CategoryType) && !selectedSubcategory) {
                alert('Please select a product subcategory')
            }
            return
        }

        // Always use enhanced mode now
        if (onGenerateEnhanced) {
            onGenerateEnhanced(getProductName(), referralUrl, enhancedOptions)
        }
    }

    const handleButtonClick = () => {
        handleSubmit(new Event('submit') as any)
    }

    return (
        <div className="space-y-6">
            {/* Header Section */}
            <div className="text-center space-y-4 p-6 bg-gradient-to-br from-blue-50/50 to-purple-50/50 rounded-2xl border border-slate-200/50">
                <div className="w-16 h-16 bg-gradient-to-br from-blue-600 to-purple-600 rounded-2xl flex items-center justify-center mx-auto">
                    <Sparkles className="w-8 h-8 text-white" />
                </div>
                <div>
                    <h3 className="text-2xl font-bold text-slate-900 mb-2">ChatAds Generator</h3>
                    <p className="text-slate-600">Create high-converting WhatsApp and Telegram campaigns with AI-powered precision</p>
                </div>
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-full text-sm font-medium">
                    <Sparkles className="w-4 h-4" />
                    Enhanced AI Generation
                </div>
            </div>

            <form onSubmit={handleSubmit} className="space-y-6">
                {/* Product Selection */}
                <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-slate-200/50 shadow-sm">
                    <div className="space-y-4">
                        <div>
                            <Label htmlFor="product-category" className="text-slate-900 font-semibold text-base mb-3 block">
                                Select Product Category
                            </Label>
                            <Select
                                value={selectedCategory}
                                onValueChange={handleCategoryChange}
                                required
                                disabled={false}
                            >
                                <SelectTrigger className="h-12 bg-white border-slate-300 text-slate-900 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 rounded-lg">
                                    <SelectValue placeholder="Choose your product..." />
                                </SelectTrigger>
                                <SelectContent className="bg-white border-slate-200 rounded-lg shadow-lg">
                                    {categories.map((category) => (
                                        <SelectItem
                                            key={category}
                                            value={category}
                                            className="text-slate-900 hover:bg-blue-50 focus:bg-blue-50 py-3 px-4"
                                        >
                                            <div className="flex items-center gap-3">
                                                <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                                                {category}
                                            </div>
                                        </SelectItem>
                                    ))}
                                </SelectContent>
                            </Select>
                        </div>

                        {/* Subcategory Selection - Only show if category has subcategories */}
                        {selectedCategory && hasSubcategories(selectedCategory as CategoryType) && (
                            <div>
                                <Label htmlFor="product-subcategory" className="text-slate-900 font-semibold text-base mb-3 block">
                                    Select Subcategory
                                </Label>
                                <Select
                                    value={selectedSubcategory}
                                    onValueChange={handleSubcategoryChange}
                                    required
                                    disabled={false}
                                >
                                    <SelectTrigger className="h-12 bg-white border-slate-300 text-slate-900 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 rounded-lg">
                                        <SelectValue placeholder="Choose your subcategory..." />
                                    </SelectTrigger>
                                    <SelectContent className="bg-white border-slate-200 rounded-lg shadow-lg">
                                        {subcategories[selectedCategory as CategoryType]?.map((subcategory: string) => (
                                            <SelectItem
                                                key={subcategory}
                                                value={subcategory}
                                                className="text-slate-900 hover:bg-blue-50 focus:bg-blue-50 py-3 px-4"
                                            >
                                                <div className="flex items-center gap-3">
                                                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                                                    {subcategory}
                                                </div>
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                        )}

                        {/* Selected Product Display */}
                        {selectedCategory && (
                            <div className="p-4 bg-gradient-to-r from-green-50 to-blue-50 rounded-lg border border-green-200/50">
                                <div className="flex items-center gap-3">
                                    <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
                                    <span className="text-sm font-medium text-slate-700">Selected Product:</span>
                                    <span className="text-sm font-bold text-slate-900 bg-white px-3 py-1 rounded-full">
                                        {getProductName()}
                                    </span>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Referral URL */}
                <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-slate-200/50 shadow-sm">
                    <div className="space-y-4">
                        <Label htmlFor="referral-url" className="text-slate-900 font-semibold text-base">
                            Landing Page URL
                        </Label>
                        <Input
                            id="referral-url"
                            type="url"
                            value={referralUrl}
                            onChange={(e) => setReferralUrl(e.target.value)}
                            placeholder="https://example.com/landing-page"
                            className="h-12 bg-white border-slate-300 text-slate-900 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 rounded-lg"
                        />
                        <p className="text-sm text-slate-500">
                            The URL where users will be directed when they click your ad
                        </p>
                    </div>
                </div>

                {/* Advanced Options */}
                <div className="bg-white/80 backdrop-blur-sm rounded-xl border border-slate-200/50 shadow-sm">
                    <Collapsible open={showAdvanced} onOpenChange={setShowAdvanced}>
                        <CollapsibleTrigger asChild>
                            <Button
                                variant="ghost"
                                className="w-full flex items-center justify-between p-6 hover:bg-slate-50 rounded-xl"
                                type="button"
                            >
                                <div className="flex items-center gap-3">
                                    <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-600 rounded-lg flex items-center justify-center">
                                        <ChevronDown className={`w-5 h-5 text-white transition-transform ${showAdvanced ? 'rotate-180' : ''}`} />
                                    </div>
                                    <div className="text-left">
                                        <div className="font-semibold text-slate-900">Advanced Options</div>
                                        <div className="text-sm text-slate-600">Customize generation settings</div>
                                    </div>
                                </div>
                            </Button>
                        </CollapsibleTrigger>
                        <CollapsibleContent className="px-6 pb-6">
                            <div className="space-y-6 pt-4 border-t border-slate-200">
                                {/* Number of Ads */}
                                <div className="space-y-3">
                                    <Label className="text-slate-900 font-medium">Number of Ads</Label>
                                    <Select
                                        value={enhancedOptions.num_ads.toString()}
                                        onValueChange={(value) => updateEnhancedOption('num_ads', parseInt(value))}
                                    >
                                        <SelectTrigger className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg">
                                            <SelectValue />
                                        </SelectTrigger>
                                        <SelectContent className="bg-white border-slate-200 rounded-lg">
                                            {NUM_ADS_OPTIONS.map((option) => (
                                                <SelectItem key={option.value} value={option.value.toString()} className="py-3">
                                                    <div>
                                                        <div className="font-medium text-slate-900">{option.label}</div>
                                                        <div className="text-xs text-slate-500">{option.description}</div>
                                                    </div>
                                                </SelectItem>
                                            ))}
                                        </SelectContent>
                                    </Select>
                                </div>

                                {/* Image Aspect Ratio */}
                                <div className="space-y-3">
                                    <Label className="text-slate-900 font-medium">Image Format</Label>
                                    <Select
                                        value={enhancedOptions.image_aspect_ratio}
                                        onValueChange={(value) => updateEnhancedOption('image_aspect_ratio', value)}
                                    >
                                        <SelectTrigger className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg">
                                            <SelectValue />
                                        </SelectTrigger>
                                        <SelectContent className="bg-white border-slate-200 rounded-lg">
                                            {IMAGE_ASPECT_RATIO_OPTIONS.map((ratio) => (
                                                <SelectItem key={ratio.value} value={ratio.value} className="py-3">
                                                    <div>
                                                        <div className="font-medium text-slate-900">{ratio.label}</div>
                                                        <div className="text-xs text-slate-500">{ratio.description}</div>
                                                    </div>
                                                </SelectItem>
                                            ))}
                                        </SelectContent>
                                    </Select>
                                </div>
                            </div>
                        </CollapsibleContent>
                    </Collapsible>
                </div>

                {/* Generate Button */}
                <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-slate-200/50 shadow-sm">
                    <Button
                        type="submit"
                        disabled={isGenerating || !isFormValid()}
                        className="w-full h-14 text-white bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl text-lg font-semibold shadow-lg hover:shadow-xl transition-all duration-300"
                        onClick={handleButtonClick}
                    >
                        {isGenerating ? (
                            <>
                                <Loader2 className="w-5 h-5 mr-3 animate-spin" />
                                Generating Premium Ads...
                            </>
                        ) : (
                            <>
                                <Sparkles className="w-5 h-5 mr-3" />
                                Generate Premium Ads ({enhancedOptions.num_ads} {enhancedOptions.num_ads === 1 ? 'ad' : 'ads'})
                            </>
                        )}
                    </Button>

                    <p className="text-sm text-slate-500 text-center mt-4 leading-relaxed">
                        AI-powered generation with document analysis, advanced headlines, and compliance checking for professional WhatsApp/Telegram campaigns
                    </p>
                </div>
            </form>
        </div>
    )
} 