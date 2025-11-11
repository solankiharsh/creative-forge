import { useState, useEffect, useRef } from 'react'
import { Button } from '@/components/ui/button'
import { useConfigs } from '@/contexts/configs'
import { eventBus, TCanvasAddImagesToChatEvent } from '@/lib/event'
import { ToolInfo } from '@/api/model'
import { AnimatePresence, motion } from 'motion/react'
import { X, Zap, Image as ImageIcon } from 'lucide-react'
import Textarea, { TextAreaRef } from 'rc-textarea'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { PROVIDER_NAME_MAPPING } from '@/constants'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'

// Tools that support input_images parameter for image editing
const TOOLS_WITH_INPUT_IMAGES = [
    'generate_image_by_google_gemini_2_5_flash',
    'generate_image_by_gpt_image_1_creativeforge',
    'generate_image_by_flux_kontext_pro_creativeforge',
    'generate_image_by_flux_kontext_max_creativeforge',
    'generate_image_by_qwen_image',
    'generate_image_by_recraft_v3',
]

type ImageEditPromptBoxProps = {
    image: TCanvasAddImagesToChatEvent[0]
    position: { x: number; y: number } // Position below the image
    onClose: () => void
    onGenerate: (prompt: string, selectedTool: ToolInfo | null) => void
}

const ImageEditPromptBox: React.FC<ImageEditPromptBoxProps> = ({
    image,
    position,
    onClose,
    onGenerate,
}) => {
    const { t } = useTranslation()
    const { allTools, selectedTools, setSelectedTools } = useConfigs()
    const [prompt, setPrompt] = useState('')
    const [selectedToolId, setSelectedToolId] = useState<string>('')
    const textareaRef = useRef<TextAreaRef>(null)
    const [currentPosition, setCurrentPosition] = useState(position)

    // Filter tools to only those that support input_images
    const imageEditingTools = allTools.filter(
        (tool) =>
            tool.type === 'image' &&
            TOOLS_WITH_INPUT_IMAGES.includes(tool.id)
    )

    // Group tools by provider
    const groupedTools = imageEditingTools.reduce(
        (acc, tool) => {
            if (!acc[tool.provider]) {
                acc[tool.provider] = []
            }
            acc[tool.provider].push(tool)
            return acc
        },
        {} as Record<string, ToolInfo[]>
    )

    // Set default tool if available
    useEffect(() => {
        if (imageEditingTools.length > 0 && !selectedToolId) {
            // Prefer Gemini 2.5 Flash (Nano Banana) for editing
            const nanoBanana = imageEditingTools.find(
                (tool) => tool.id === 'generate_image_by_google_gemini_2_5_flash'
            )
            if (nanoBanana) {
                setSelectedToolId(`${nanoBanana.provider}:${nanoBanana.id}`)
            } else {
                setSelectedToolId(
                    `${imageEditingTools[0].provider}:${imageEditingTools[0].id}`
                )
            }
        }
    }, [imageEditingTools, selectedToolId])

    // Focus textarea on mount
    useEffect(() => {
        textareaRef.current?.focus()
    }, [])

    // Update position when prop changes
    useEffect(() => {
        setCurrentPosition(position)
    }, [position])

    // Reset prompt when image changes (so user can enter new prompt for new image)
    useEffect(() => {
        setPrompt('')
    }, [image.fileId])

    const handleGenerate = () => {
        if (!prompt.trim() && !selectedToolId) return

        const [provider, toolId] = selectedToolId.split(':')
        const selectedTool = imageEditingTools.find(
            (tool) => tool.provider === provider && tool.id === toolId
        )

        // Trigger generation (image will be added to chat by the handler)
        onGenerate(prompt.trim(), selectedTool || null)
        onClose()
    }

    const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleGenerate()
        }
        if (e.key === 'Escape') {
            onClose()
        }
    }

    const getImageUrl = () => {
        if (image.base64) {
            return image.base64
        }
        return `/api/file/${image.fileId}`
    }

    const getProviderDisplayName = (provider: string) => {
        const providerInfo = PROVIDER_NAME_MAPPING[provider]
        return {
            name: providerInfo?.name || provider,
            icon: providerInfo?.icon,
        }
    }

    return (
        <AnimatePresence>
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 10 }}
                transition={{ duration: 0.2 }}
                className="absolute z-50 w-[600px] -translate-x-1/2 pointer-events-auto"
                style={{
                    left: `${currentPosition.x}px`,
                    top: `${currentPosition.y + 10}px`,
                }}
                onClick={(e) => {
                    // Stop propagation to prevent clicks from reaching canvas
                    e.stopPropagation()
                }}
                onMouseDown={(e) => {
                    // Stop propagation to prevent mouse down from reaching canvas
                    e.stopPropagation()
                }}
            >
                <div
                    className="bg-background/95 backdrop-blur-xl border border-primary/20 rounded-2xl shadow-2xl p-6 flex flex-col gap-4"
                    onClick={(e) => e.stopPropagation()}
                    onMouseDown={(e) => e.stopPropagation()}
                >
                    {/* Top Row: Image Thumbnail and Close Button */}
                    <div className="flex items-start justify-between">
                        <div className="flex items-center gap-4">
                            {/* Image Thumbnail */}
                            <div className="relative shrink-0">
                                <img
                                    src={getImageUrl()}
                                    alt="Selected image"
                                    className="w-20 h-20 object-cover rounded-lg border-2 border-primary/30 shadow-md"
                                />
                            </div>
                            <div className="flex flex-col gap-1">
                                <h3 className="text-sm font-medium text-muted-foreground">
                                    Editing Image
                                </h3>
                                <p className="text-xs text-muted-foreground">
                                    Enter your prompt below to edit or generate variations
                                </p>
                            </div>
                        </div>
                        <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 rounded-full hover:bg-destructive hover:text-destructive-foreground"
                            onClick={onClose}
                        >
                            <X className="h-4 w-4" />
                        </Button>
                    </div>

                    {/* Prompt Textarea - Large and Prominent */}
                    <div className="flex-1">
                        <Textarea
                            ref={textareaRef}
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            onKeyDown={handleKeyDown}
                            placeholder="Enter prompt to edit image or generate video..."
                            className="w-full min-h-[120px] p-4 text-base border-2 border-primary/20 rounded-xl focus:border-primary/60 focus:outline-none focus:ring-2 focus:ring-primary/20 bg-background/50 resize-none transition-all"
                            style={{
                                fontSize: '16px',
                                lineHeight: '1.5',
                            }}
                            autoSize={{ minRows: 4, maxRows: 8 }}
                        />
                    </div>

                    {/* Bottom Row: Model Selector and Generate Button */}
                    <div className="flex items-center gap-3 flex-wrap">
                        {/* Model Selector */}
                        <div className="flex items-center gap-2 flex-1 min-w-0">
                            <span className="text-sm font-medium text-muted-foreground whitespace-nowrap shrink-0">
                                Model:
                            </span>
                            <Select value={selectedToolId} onValueChange={setSelectedToolId}>
                                <SelectTrigger className="w-full max-w-[200px] border-primary/20 h-10">
                                    <SelectValue placeholder="Select model">
                                        {selectedToolId && (
                                            <div className="flex items-center gap-2 min-w-0">
                                                {(() => {
                                                    const [provider, toolId] = selectedToolId.split(':')
                                                    const tool = imageEditingTools.find(
                                                        (t) => t.provider === provider && t.id === toolId
                                                    )
                                                    if (!tool) return null
                                                    const providerInfo = getProviderDisplayName(provider)
                                                    return (
                                                        <>
                                                            {providerInfo.icon && (
                                                                <img
                                                                    src={providerInfo.icon}
                                                                    alt={providerInfo.name}
                                                                    className="w-4 h-4 rounded-full shrink-0"
                                                                />
                                                            )}
                                                            <span className="text-sm font-medium truncate">
                                                                {tool.display_name || tool.id}
                                                            </span>
                                                        </>
                                                    )
                                                })()}
                                            </div>
                                        )}
                                    </SelectValue>
                                </SelectTrigger>
                                <SelectContent className="max-h-[400px]">
                                    {Object.entries(groupedTools).map(([provider, tools]) => {
                                        const providerInfo = getProviderDisplayName(provider)
                                        return (
                                            <div key={provider}>
                                                <div className="px-2 py-1.5 text-xs font-semibold text-muted-foreground flex items-center gap-2">
                                                    {providerInfo.icon && (
                                                        <img
                                                            src={providerInfo.icon}
                                                            alt={providerInfo.name}
                                                            className="w-4 h-4 rounded-full"
                                                        />
                                                    )}
                                                    {providerInfo.name.toUpperCase()}
                                                </div>
                                                {tools.map((tool) => {
                                                    const toolKey = `${tool.provider}:${tool.id}`
                                                    return (
                                                        <SelectItem key={toolKey} value={toolKey}>
                                                            <div className="flex items-center gap-2">
                                                                {providerInfo.icon && (
                                                                    <img
                                                                        src={providerInfo.icon}
                                                                        alt={providerInfo.name}
                                                                        className="w-4 h-4 rounded-full"
                                                                    />
                                                                )}
                                                                <span>{tool.display_name || tool.id}</span>
                                                            </div>
                                                        </SelectItem>
                                                    )
                                                })}
                                            </div>
                                        )
                                    })}
                                </SelectContent>
                            </Select>
                        </div>

                        {/* Generate Button */}
                        <Button
                            onClick={handleGenerate}
                            disabled={!prompt.trim() && !selectedToolId}
                            className="shrink-0 gap-2 h-10 px-6 text-base font-semibold"
                            size="lg"
                        >
                            <Zap className="h-5 w-5" />
                            Generate
                        </Button>
                    </div>
                </div>
            </motion.div>
        </AnimatePresence>
    )
}

export default ImageEditPromptBox

