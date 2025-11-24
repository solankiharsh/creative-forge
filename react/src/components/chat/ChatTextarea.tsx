import { cancelChat } from '@/api/chat'
import { cancelMagicGenerate } from '@/api/magic'
import { uploadImage } from '@/api/upload'
import { listTemplates, Template } from '@/api/template'
import { Button } from '@/components/ui/button'
import { useConfigs } from '@/contexts/configs'
import {
  eventBus,
  TCanvasAddImagesToChatEvent,
  TMaterialAddImagesToChatEvent,
  TCanvasImageEditPromptEvent,
} from '@/lib/event'
import { cn, dataURLToFile } from '@/lib/utils'
import { Message, MessageContent, Model } from '@/types/types'
import { ModelInfo, ToolInfo } from '@/api/model'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useDrop } from 'ahooks'
import { produce } from 'immer'
import {
  ArrowUp,
  Loader2,
  PlusIcon,
  Square,
  XIcon,
  RectangleVertical,
  ChevronDown,
  Component,
  Image as ImageIcon,
  Video,
  Bot,
} from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import Textarea, { TextAreaRef } from 'rc-textarea'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import ModelSelectorV2 from './ModelSelectorV2'
import ModelSelectorV3 from './ModelSelectorV3'
import TemplateSelectorDialog from './TemplateSelectorDialog'
import { useBalance } from '@/hooks/use-balance'
import { BASE_API_URL } from '@/constants'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

type ChatTextareaProps = {
  pending: boolean
  className?: string
  messages: Message[]
  sessionId?: string
  onSendMessages: (
    data: Message[],
    configs: {
      textModel: Model
      toolList: ToolInfo[]
    }
  ) => void
  onCancelChat?: () => void
}

const ChatTextarea: React.FC<ChatTextareaProps> = ({
  pending,
  className,
  messages,
  sessionId,
  onSendMessages,
  onCancelChat,
}) => {
  const { t } = useTranslation()
  const { textModel, selectedTools, setSelectedTools, textModels, allTools } = useConfigs()
  const { balance } = useBalance()
  const [prompt, setPrompt] = useState('')
  const textareaRef = useRef<TextAreaRef>(null)
  const [images, setImages] = useState<
    {
      file_id: string
      width: number
      height: number
    }[]
  >([])
  const [isFocused, setIsFocused] = useState(false)
  const [selectedAspectRatio, setSelectedAspectRatio] = useState<string>('auto')
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null)
  const [showTemplateDialog, setShowTemplateDialog] = useState(false)
  const [selectedMode, setSelectedMode] = useState<'image' | 'video' | 'agent'>('image')

  const imageInputRef = useRef<HTMLInputElement>(null)

  // Fetch templates from API
  const { data: templates = [], isLoading: templatesLoading } = useQuery({
    queryKey: ['templates'],
    queryFn: listTemplates,
    staleTime: 5 * 60 * 1000, // 5 minutes
  }) as { data: Template[], isLoading: boolean }

  // Recharge content
  const RechargeContent = useCallback(() => (
    <div className="flex items-center justify-between gap-3">
      <span className="text-sm text-muted-foreground flex-1">
        {t('chat:insufficientBalanceDescription')}
      </span>
      <Button
        size="sm"
        variant="outline"
        className="shrink-0"
        onClick={() => {
          const billingUrl = `${BASE_API_URL}/billing`
          if (window.electronAPI?.openBrowserUrl) {
            window.electronAPI.openBrowserUrl(billingUrl)
          } else {
            window.open(billingUrl, '_blank')
          }
        }}
      >
        {t('common:auth.recharge')}
      </Button>
    </div>
  ), [t])

  const { mutate: uploadImageMutation } = useMutation({
    mutationFn: (file: File) => uploadImage(file),
    onSuccess: (data) => {
      setImages((prev) => [
        ...prev,
        {
          file_id: data.file_id,
          width: data.width,
          height: data.height,
        },
      ])
    },
    onError: (error) => {
      toast.error('Failed to upload image', {
        description: <div>{error.toString()}</div>,
      })
    },
  })

  const handleImagesUpload = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files
      if (files) {
        for (const file of files) {
          uploadImageMutation(file)
        }
      }
    },
    [uploadImageMutation]
  )

  const handleTemplateSelect = useCallback((template: Template | null) => {
    setSelectedTemplate(template)

    // If template is cleared, just return
    if (!template) {
      return
    }

    // Apply the template's prompt template to the current prompt
    if (prompt.trim()) {
      const formattedPrompt = template.workflow.prompt_template.replace('{subject}', prompt)
      setPrompt(formattedPrompt)
    } else {
      // If no prompt, show a placeholder
      const placeholderPrompt = template.workflow.prompt_template.replace('{subject}', 'your subject here')
      setPrompt(placeholderPrompt)
    }
  }, [prompt])

  const handleCancelChat = useCallback(async () => {
    if (sessionId) {
      // Cancel both chat and magic generate tasks
      await Promise.all([cancelChat(sessionId), cancelMagicGenerate(sessionId)])
    }
    onCancelChat?.()
  }, [sessionId, onCancelChat])

  // Send Prompt
  const handleSendPrompt = useCallback(async () => {
    if (pending) return

    // Check if using Creative Forge service
    const isUsingCreativeForge =
      textModel?.provider === 'creativeforge' ||
      selectedTools?.some((tool) => tool.provider === 'creativeforge')

    // Only show recharge prompt when using Creative Forge service and balance is 0
    if (isUsingCreativeForge && parseFloat(balance) <= 0) {
      toast.error(t('chat:insufficientBalance'), {
        description: <RechargeContent />,
        duration: 10000, // 10s, give user more time to operate
      })
      return
    }

    if (!textModel) {
      toast.error(t('chat:textarea.selectModel'))
      return
    }

    if (!selectedTools || selectedTools.length === 0) {
      toast.warning(t('chat:textarea.selectTool'))
    }

    let text_content: MessageContent[] | string = prompt
    if (prompt.length === 0 || prompt.trim() === '') {
      toast.error(t('chat:textarea.enterPrompt'))
      return
    }

    // Add mode, aspect ratio and template information
    let additionalInfo = ''

    // Add mode information (image, video, or agent)
    // additionalInfo += `<mode>${selectedMode}</mode>\n`

    if (selectedAspectRatio !== 'auto') {
      additionalInfo += `<aspect_ratio>${selectedAspectRatio}</aspect_ratio>\n`
    }
    if (selectedTemplate) {
      // For persona templates, only add the template tag (not metadata)
      // The backend will extract persona from the template ID
      if (selectedTemplate.id?.startsWith('persona_')) {
        additionalInfo += `<template>${selectedTemplate.id}</template>\n`
      } else {
        // For other templates, add all metadata
        additionalInfo += `<template>${selectedTemplate.id}</template>\n`
        additionalInfo += `<template_name>${selectedTemplate.name}</template_name>\n`
        if (selectedTemplate.workflow?.model) {
          additionalInfo += `<template_model>${selectedTemplate.workflow.model}</template_model>\n`
        }
        if (selectedTemplate.workflow?.negative_prompt) {
          additionalInfo += `<negative_prompt>${selectedTemplate.workflow.negative_prompt}</negative_prompt>\n`
        }
      }
    }

    if (additionalInfo) {
      text_content = text_content + '\n\n' + additionalInfo
    }

    if (images.length > 0) {
      text_content += `\n\n<input_images count="${images.length}">`
      images.forEach((image, index) => {
        text_content += `\n<image index="${index + 1}" file_id="${image.file_id}" width="${image.width}" height="${image.height}" />`
      })
      text_content += `\n</input_images>`
    }

    // ✅ FIX: Use file URLs directly instead of converting to base64
    // Backend will convert to base64 when sending to AI providers
    // This saves database space and improves performance
    const final_content = [
      {
        type: 'text',
        text: text_content as string,
      },
      ...images.map((image) => ({
        type: 'image_url',
        image_url: {
          // Use storage_url if available (Supabase Storage), otherwise use file_id
          url: (image as any).storage_url || `/api/file/${image.file_id}`,
          detail: 'high' as const,
        },
        // Store metadata for backend reference
        _metadata: {
          file_id: image.file_id,
          width: image.width,
          height: image.height,
        },
      })),
    ] as MessageContent[]

    const newMessage = messages.concat([
      {
        role: 'user',
        content: final_content,
      },
    ])

    setImages([])
    setPrompt('')
    setSelectedTemplate(null)

    onSendMessages(newMessage, {
      textModel: textModel,
      toolList: selectedTools && selectedTools.length > 0 ? selectedTools : [],
    })
  }, [
    pending,
    textModel,
    selectedTools,
    prompt,
    onSendMessages,
    images,
    messages,
    t,
    selectedAspectRatio,
    balance,
    RechargeContent,
    selectedTemplate,
    selectedMode,
  ])

  // Drop Area
  const dropAreaRef = useRef<HTMLDivElement>(null)
  const [isDragOver, setIsDragOver] = useState(false)

  const handleFilesDrop = useCallback(
    (files: File[]) => {
      for (const file of files) {
        uploadImageMutation(file)
      }
    },
    [uploadImageMutation]
  )

  useDrop(dropAreaRef, {
    onDragOver() {
      setIsDragOver(true)
    },
    onDragLeave() {
      setIsDragOver(false)
    },
    onDrop() {
      setIsDragOver(false)
    },
    onFiles: handleFilesDrop,
  })

  useEffect(() => {
    const handleAddImagesToChat = async (data: TCanvasAddImagesToChatEvent) => {
      for (const image of data) {
        try {
          if (image.base64) {
            // Check if it's a data URL (starts with 'data:')
            if (image.base64.startsWith('data:')) {
              // It's already a data URL, use it directly
              const file = dataURLToFile(image.base64, image.fileId)
              uploadImageMutation(file)
            } else {
              // It's a regular URL, fetch it and convert to base64
              try {
                const response = await fetch(image.base64)
                const blob = await response.blob()
                const reader = new FileReader()
                reader.onloadend = () => {
                  const base64data = reader.result as string
                  const file = dataURLToFile(base64data, image.fileId)
                  uploadImageMutation(file)
                }
                reader.onerror = () => {
                  console.error('Failed to convert image URL to base64:', image.base64)
                  toast.error('Failed to load image from URL')
                }
                reader.readAsDataURL(blob)
              } catch (error) {
                console.error('Failed to fetch image from URL:', error)
                toast.error('Failed to fetch image from URL')
              }
            }
          } else {
            // No base64 or URL, just add file_id
            setImages(
              produce((prev) => {
                prev.push({
                  file_id: image.fileId,
                  width: image.width,
                  height: image.height,
                })
              })
            )
          }
        } catch (error) {
          console.error('Error processing image for chat:', error)
          toast.error('Failed to add image to chat')
        }
      }

      textareaRef.current?.focus()
    }

    const handleMaterialAddImagesToChat = async (
      data: TMaterialAddImagesToChatEvent
    ) => {
      data.forEach(async (image: TMaterialAddImagesToChatEvent[0]) => {
        // Convert file path to blob and upload
        try {
          const fileUrl = `/api/serve_file?file_path=${encodeURIComponent(image.filePath)}`
          const response = await fetch(fileUrl)
          const blob = await response.blob()
          const file = new File([blob], image.fileName, {
            type: `image/${image.fileType}`,
          })
          uploadImageMutation(file)
        } catch (error) {
          console.error('Failed to load image from material:', error)
          toast.error('Failed to load image from material', {
            description: `${error}`,
          })
        }
      })

      textareaRef.current?.focus()
    }

    const handleImageEditPrompt = async (data: TCanvasImageEditPromptEvent) => {
      // Set the selected tool if provided
      if (data.selectedTool) {
        const tool = allTools.find(
          (t) =>
            t.provider === data.selectedTool!.provider &&
            t.id === data.selectedTool!.id
        )
        if (tool) {
          setSelectedTools([tool])
          localStorage.setItem(
            'disabled_tool_ids',
            JSON.stringify(
              allTools.filter((t) => t.id !== tool.id).map((t) => t.id)
            )
          )
        }
      }

      // Add image to images array
      setImages(
        produce((prev) => {
          // Check if image already exists
          const exists = prev.some((img) => img.file_id === data.image.fileId)
          if (!exists) {
            prev.push({
              file_id: data.image.fileId,
              width: data.image.width,
              height: data.image.height,
            })
          }
        })
      )

      // Set the prompt
      setPrompt(data.prompt)

      // Focus the textarea and trigger send after state updates
      setTimeout(() => {
        textareaRef.current?.focus()
        // Use a ref to access the latest handleSendPrompt
        const sendPrompt = async () => {
          if (pending) return
          if (!textModel) {
            toast.error(t('chat:textarea.selectModel'))
            return
          }
          if (!selectedTools || selectedTools.length === 0) {
            toast.warning(t('chat:textarea.selectTool'))
          }
          let text_content: MessageContent[] | string = data.prompt
          if (data.prompt.length === 0 || data.prompt.trim() === '') {
            toast.error(t('chat:textarea.enterPrompt'))
            return
          }

          // Add input images info
          const imageData = {
            file_id: data.image.fileId,
            width: data.image.width,
            height: data.image.height,
          }
          text_content += `\n\n<input_images count="1">`
          text_content += `\n<image index="1" file_id="${imageData.file_id}" width="${imageData.width}" height="${imageData.height}" />`
          text_content += `\n</input_images>`

          const final_content: Message[] = [
            {
              role: 'user',
              content: [
                {
                  type: 'text',
                  text: text_content as string,
                },
                {
                  type: 'image_url',
                  image_url: {
                    url: data.image.base64
                      ? data.image.base64
                      : `/api/file/${data.image.fileId}`,
                  },
                },
              ],
            },
          ]

          onSendMessages(final_content, {
            textModel: textModel!,
            toolList: selectedTools || [],
          })

          setPrompt('')
          setImages([])
        }
        setTimeout(sendPrompt, 100)
      }, 50)
    }

    eventBus.on('Canvas::AddImagesToChat', handleAddImagesToChat)
    eventBus.on('Material::AddImagesToChat', handleMaterialAddImagesToChat)
    eventBus.on('Canvas::ImageEditPrompt', handleImageEditPrompt)
    return () => {
      eventBus.off('Canvas::AddImagesToChat', handleAddImagesToChat)
      eventBus.off('Material::AddImagesToChat', handleMaterialAddImagesToChat)
      eventBus.off('Canvas::ImageEditPrompt', handleImageEditPrompt)
    }
  }, [uploadImageMutation, allTools, setSelectedTools, textModel, selectedTools, pending, onSendMessages, t])


  return (
    <motion.div
      ref={dropAreaRef}
      className={cn(
        'w-full flex flex-col items-center border border-primary/20 rounded-2xl p-3 hover:border-primary/40 transition-all duration-300 cursor-text gap-5 bg-background/80 backdrop-blur-xl relative',
        isFocused && 'border-primary/40',
        className
      )}
      style={{
        boxShadow: isFocused
          ? '0 0 0 4px color-mix(in oklab, var(--primary) 10%, transparent)'
          : 'none',
      }}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3, ease: 'linear' }}
      onClick={() => textareaRef.current?.focus()}
    >
      <AnimatePresence>
        {isDragOver && (
          <motion.div
            className="absolute top-0 left-0 right-0 bottom-0 bg-background/50 backdrop-blur-xl rounded-2xl z-10"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2, ease: 'easeInOut' }}
          >
            <div className="flex items-center justify-center h-full">
              <p className="text-sm text-muted-foreground">
                Drop images here to upload
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {images.length > 0 && (
          <motion.div
            className="flex items-center gap-2 w-full"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2, ease: 'easeInOut' }}
          >
            {images.map((image) => (
              <motion.div
                key={image.file_id}
                className="relative size-10"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                transition={{ duration: 0.2, ease: 'easeInOut' }}
              >
                <img
                  key={image.file_id}
                  src={`/api/file/${image.file_id}`}
                  alt="Uploaded image"
                  className="w-full h-full object-cover rounded-md"
                  draggable={false}
                />
                <Button
                  variant="secondary"
                  size="icon"
                  className="absolute -top-1 -right-1 size-4"
                  onClick={() =>
                    setImages((prev) =>
                      prev.filter((i) => i.file_id !== image.file_id)
                    )
                  }
                >
                  <XIcon className="size-3" />
                </Button>
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      <Textarea
        ref={textareaRef}
        className="w-full h-full border-none outline-none resize-none"
        placeholder={t('chat:textarea.placeholder')}
        value={prompt}
        autoSize
        onChange={(e) => setPrompt(e.target.value)}
        onFocus={() => setIsFocused(true)}
        onBlur={() => setIsFocused(false)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSendPrompt()
          }
        }}
      />

      <div className="flex items-center justify-between gap-2 w-full">
        <div className="flex items-center gap-2 max-w-[calc(100%-50px)] flex-wrap">
          <input
            ref={imageInputRef}
            type="file"
            accept="image/*"
            multiple
            onChange={handleImagesUpload}
            hidden
          />
          <Button
            variant="outline"
            size="sm"
            onClick={() => imageInputRef.current?.click()}
          >
            <PlusIcon className="size-4" />
          </Button>

          {/* Mode Selector Buttons */}
          <div className="flex items-center gap-1 border rounded-lg p-1">
            <Button
              variant={selectedMode === 'image' ? 'default' : 'ghost'}
              size="sm"
              className="h-8 w-8 p-0"
              onClick={() => setSelectedMode('image')}
              title="Image mode"
            >
              <ImageIcon className="size-4" />
            </Button>
            <Button
              variant={selectedMode === 'video' ? 'default' : 'ghost'}
              size="sm"
              className="h-8 w-8 p-0"
              onClick={() => setSelectedMode('video')}
              title="Video mode"
            >
              <Video className="size-4" />
            </Button>
            <Button
              variant={selectedMode === 'agent' ? 'default' : 'ghost'}
              size="sm"
              className="h-8 w-8 p-0"
              onClick={() => setSelectedMode('agent')}
              disabled
              title="Agent mode (coming soon)"
            >
              <Bot className="size-4" />
            </Button>
          </div>

          <ModelSelectorV3
            selectedMode={selectedMode}
            onModeChange={(mode) => {
              // Map 'text' to 'agent' for ChatTextarea compatibility
              const mappedMode = mode === 'text' ? 'agent' : mode
              setSelectedMode(mappedMode as 'image' | 'video' | 'agent')
            }}
          />

          {/* Template Selector Button */}
          <Button
            variant={selectedTemplate ? "default" : "outline"}
            className="flex items-center gap-1"
            size={'sm'}
            onClick={() => setShowTemplateDialog(true)}
          >
            <Component className="size-4" />
            <span className="text-sm">
              {selectedTemplate ? selectedTemplate.name : 'Template'}
            </span>
          </Button>

          {/* Aspect Ratio Selector */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                className="flex items-center gap-1"
                size={'sm'}
              >
                <RectangleVertical className="size-4" />
                <span className="text-sm">{selectedAspectRatio}</span>
                <ChevronDown className="size-3 opacity-50" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="w-32">
              {['auto', '1:1', '4:3', '3:4', '16:9', '9:16'].map((ratio) => (
                <DropdownMenuItem
                  key={ratio}
                  onClick={() => {
                    setSelectedAspectRatio(ratio)
                  }}
                  className="flex items-center justify-between"
                >
                  <span>{ratio}</span>
                  {selectedAspectRatio === ratio && (
                    <div className="size-2 rounded-full bg-primary" />
                  )}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>

        </div>

        {pending ? (
          <Button
            className="shrink-0 relative"
            variant="default"
            size="icon"
            onClick={handleCancelChat}
          >
            <Loader2 className="size-5.5 animate-spin absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
            <Square className="size-2 absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
          </Button>
        ) : (
          <Button
            className="shrink-0"
            variant="default"
            size="icon"
            onClick={handleSendPrompt}
            disabled={!textModel || !selectedTools || prompt.length === 0}
          >
            <ArrowUp className="size-4" />
          </Button>
        )}
      </div>

      {/* Template Selector Dialog */}
      <TemplateSelectorDialog
        open={showTemplateDialog}
        onOpenChange={setShowTemplateDialog}
        templates={templates}
        templatesLoading={templatesLoading}
        selectedTemplate={selectedTemplate}
        onSelectTemplate={handleTemplateSelect}
      />
    </motion.div>
  )
}

export default ChatTextarea
