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
import { Loader2, ChevronDown } from 'lucide-react'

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
    { value: 5, label: '5 Ads', description: 'Five different ad variations' },
    { value: 6, label: '6 Ads', description: 'Six different ad variations' },
    { value: 7, label: '7 Ads', description: 'Seven different ad variations' },
    { value: 8, label: '8 Ads', description: 'Eight different ad variations' },
    { value: 9, label: '9 Ads', description: 'Nine different ad variations' }]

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
    const [referralUrl, setReferralUrl] = useState('')
    const [showAdvanced, setShowAdvanced] = useState(false)

    // Enhanced options state - simplified
    const [enhancedOptions, setEnhancedOptions] = useState<EnhancedOptions>({
        num_ads: 9,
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
            <form onSubmit={handleSubmit} className="space-y-6">
                {/* Product Selection */}
                <div className="bg-white rounded-lg p-6 border border-slate-200">
                    <div className="space-y-4">
                        {/* Category Selection */}
                        <div>
                            <Label htmlFor="product-category" className="text-slate-900 font-medium text-sm mb-2 block">
                                Product Category
                            </Label>
                            <Select
                                value={selectedCategory}
                                onValueChange={handleCategoryChange}
                                required
                            >
                                <SelectTrigger className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg text-slate-900">
                                    <SelectValue placeholder="Choose your product..." className="text-slate-900" />
                                </SelectTrigger>
                                <SelectContent className="bg-white border-slate-200 rounded-lg">
                                    {categories.map((category) => (
                                        <SelectItem
                                            key={category}
                                            value={category}
                                            className="text-slate-900 hover:bg-slate-50 py-2"
                                        >
                                            {category}
                                        </SelectItem>
                                    ))}
                                </SelectContent>
                            </Select>
                        </div>

                        {/* Subcategory Selection - Only show if category has subcategories */}
                        {selectedCategory && hasSubcategories(selectedCategory as CategoryType) && (
                            <div>
                                <Label htmlFor="product-subcategory" className="text-slate-900 font-medium text-sm mb-2 block">
                                    Subcategory
                                </Label>
                                <Select
                                    value={selectedSubcategory}
                                    onValueChange={handleSubcategoryChange}
                                    required
                                >
                                    <SelectTrigger className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg text-slate-900">
                                        <SelectValue placeholder="Choose your subcategory..." className="text-slate-900" />
                                    </SelectTrigger>
                                    <SelectContent className="bg-white border-slate-200 rounded-lg">
                                        {subcategories[selectedCategory as CategoryType]?.map((subcategory: string) => (
                                            <SelectItem
                                                key={subcategory}
                                                value={subcategory}
                                                className="text-slate-900 hover:bg-slate-50 py-2"
                                            >
                                                {subcategory}
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                        )}
                    </div>
                </div>

                {/* Referral URL */}
                <div className="bg-white rounded-lg p-6 border border-slate-200">
                    <Label htmlFor="referral-url" className="text-slate-900 font-medium text-sm mb-2 block">
                        Referral URL <span className="text-red-500">*</span>
                    </Label>
                    <Input
                        id="referral-url"
                        type="text"
                        value={referralUrl}
                        onChange={(e) => setReferralUrl(e.target.value)}
                        placeholder="Please enter valid referral link"
                        className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg text-slate-900"
                        required
                    />
                </div>

                {/* Advanced Options */}
                <div className="bg-white rounded-lg border border-slate-200">
                    <Collapsible open={showAdvanced} onOpenChange={setShowAdvanced}>
                        <CollapsibleTrigger asChild>
                            <Button
                                type="button"
                                variant="ghost"
                                className="w-full justify-between p-6 h-auto hover:bg-slate-50"
                            >
                                <div className="flex items-center gap-3">
                                    <ChevronDown className={`w-4 h-4 transition-transform ${showAdvanced ? 'rotate-180' : ''}`} />
                                    <div className="text-left">
                                        <div className="font-medium text-slate-900">Advanced Options</div>
                                        <div className="text-sm text-slate-600">Customize generation settings</div>
                                    </div>
                                </div>
                            </Button>
                        </CollapsibleTrigger>
                        <CollapsibleContent className="px-6 pb-6">
                            <div className="space-y-4 pt-4 border-t border-slate-200">
                                {/* Number of Ads */}
                                <div>
                                    <Label className="text-slate-900 font-medium text-sm mb-2 block">Number of Ads</Label>
                                    <Select
                                        value={enhancedOptions.num_ads.toString()}
                                        onValueChange={(value) => updateEnhancedOption('num_ads', parseInt(value))}
                                    >
                                        <SelectTrigger className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg text-slate-900">
                                            <SelectValue className="text-slate-900" />
                                        </SelectTrigger>
                                        <SelectContent className="bg-white border-slate-200 rounded-lg">
                                            {NUM_ADS_OPTIONS.map((option) => (
                                                <SelectItem key={option.value} value={option.value.toString()} className="py-2">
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
                                <div>
                                    <Label className="text-slate-900 font-medium text-sm mb-2 block">Image Format</Label>
                                    <Select
                                        value={enhancedOptions.image_aspect_ratio}
                                        onValueChange={(value) => updateEnhancedOption('image_aspect_ratio', value)}
                                    >
                                        <SelectTrigger className="h-11 bg-white border-slate-300 focus:border-blue-500 rounded-lg text-slate-900">
                                            <SelectValue className="text-slate-900" />
                                        </SelectTrigger>
                                        <SelectContent className="bg-white border-slate-200 rounded-lg">
                                            {IMAGE_ASPECT_RATIO_OPTIONS.map((ratio) => (
                                                <SelectItem key={ratio.value} value={ratio.value} className="py-2">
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
                <div className="bg-white rounded-lg p-6 border border-slate-200">
                    <Button
                        type="submit"
                        disabled={isGenerating || !isFormValid()}
                        className="w-full h-12 text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg font-medium"
                        onClick={handleButtonClick}
                    >
                        {isGenerating ? (
                            <>
                                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                                Generating...
                            </>
                        ) : (
                            <>
                                Generate {enhancedOptions.num_ads} {enhancedOptions.num_ads === 1 ? 'Ad' : 'Ads'}
                            </>
                        )}
                    </Button>
                </div>
            </form>
        </div>
    )
} 