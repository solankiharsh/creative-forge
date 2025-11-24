import { ToolResultMessage } from '@/types/types'
import { AnimatePresence, motion } from 'motion/react'
import Markdown from '../Markdown'

type ToolCallContentProps = {
  expandingToolCalls: string[]
  message: ToolResultMessage
}

export const ToolCallContent: React.FC<ToolCallContentProps> = ({
  expandingToolCalls,
  message,
}) => {
  console.log('🔍 ToolCallContent: Rendering with message:', message)
  console.log('🔍 ToolCallContent: message.content type:', typeof message.content)
  console.log('🔍 ToolCallContent: message.content:', message.content)

  const isExpanded = expandingToolCalls.includes(message.tool_call_id)

  // Safety check for content type
  if (typeof message.content === 'string' && message.content.includes('<hide_in_user_ui>')) {
    return null
  }

  return (
    <AnimatePresence>
      {isExpanded && (
        <motion.div
          initial={{ opacity: 0, y: -5, height: 0 }}
          animate={{ opacity: 1, y: 0, height: 'auto' }}
          exit={{ opacity: 0, y: -5, height: 0 }}
          layout
          transition={{ duration: 0.2, ease: 'easeOut' }}
          className="p-3 bg-muted rounded-lg"
        >
          <Markdown>{typeof message.content === 'string' ? message.content : JSON.stringify(message.content)}</Markdown>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

const ToolCallContentV2: React.FC<{ content: string; toolName?: string }> = ({ content, toolName }) => {
  if (typeof content === 'string' && content.includes('<hide_in_user_ui>')) {
    return null
  }

  // For consult_persuasion_techniques, clean and summarize the output
  if (toolName === 'consult_persuasion_techniques') {
    // Clean up corrupted text patterns
    let cleaned = content
    // Remove chapter number prefixes (e.g., "02,07,15,19,24,26,28")
    cleaned = cleaned.replace(/^\d+[,\d\s]*\s*/gm, '')
    // Remove "Suitability: Yes" patterns (with and without markdown)
    cleaned = cleaned.replace(/Suitability:\s*(Yes|No)\s*\n*/gi, '')
    cleaned = cleaned.replace(/\*\*Suitability:\*\*\s*(Yes|No)\s*\n*/gi, '')
    // Remove "Reasoning:" markers
    cleaned = cleaned.replace(/Reasoning:\s*/gi, '')
    cleaned = cleaned.replace(/\*\*Reasoning:\*\*\s*/gi, '')
    // Remove "Application:" markers
    cleaned = cleaned.replace(/Application:\s*/gi, '')
    cleaned = cleaned.replace(/\*\*Application:\*\*\s*/gi, '')
    // Remove standalone "Suit" patterns (corruption artifacts)
    cleaned = cleaned.replace(/Suit\s*ability:\s*/gi, '')
    // Remove excessive markdown
    cleaned = cleaned.replace(/\*\*/g, '')
    // Remove excessive whitespace
    cleaned = cleaned.replace(/\n{3,}/g, '\n\n')
    cleaned = cleaned.replace(/ {3,}/g, ' ')
    cleaned = cleaned.trim()

    // Extract key techniques mentioned (for summary)
    const techniqueNames = ['Social Proof', 'Authority', 'Trustworthiness', 'Mere Exposure', 'God Terms', 'Recency', 'Primacy']
    const foundTechniques = techniqueNames.filter(tech => cleaned.includes(tech))

    // If content is very long or corrupted, show a clean summary
    if (cleaned.length > 1500 || cleaned.match(/Suitability|Reasoning.*Yes/gi)) {
      // Try to extract the first meaningful paragraph
      const paragraphs = cleaned.split('\n\n').filter(p => p.trim().length > 50)
      const summary = paragraphs.slice(0, 3).join('\n\n')
      const displayText = summary.length > 0
        ? summary + (cleaned.length > summary.length ? '\n\n*[Additional techniques applied - see campaign concept for full integration]*' : '')
        : `Key persuasion techniques identified: ${foundTechniques.join(', ') || 'Multiple techniques'}\n\n*[Techniques are being integrated into campaign concept generation]*`

      return (
        <div className="p-2 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800 rounded-lg">
          <div className="text-xs font-semibold text-blue-700 dark:text-blue-300 mb-2">
            📚 Persuasion Techniques Applied
          </div>
          <div className="text-sm">
            <Markdown>{displayText}</Markdown>
          </div>
        </div>
      )
    }

    return (
      <div className="p-2 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800 rounded-lg">
        <div className="text-xs font-semibold text-blue-700 dark:text-blue-300 mb-2">
          📚 Persuasion Techniques
        </div>
        <div className="text-sm">
          <Markdown>{cleaned}</Markdown>
        </div>
      </div>
    )
  }

  // For generate_campaign_concept, parse and display in a clean, readable format
  if (toolName === 'generate_campaign_concept') {
    try {
      // Try to parse as JSON
      const parsed = JSON.parse(content)

      // Extract key fields for display
      const goalAndGuardrails = parsed.goalAndGuardrails || ''
      const humanTruth = parsed.humanTruth || ''
      const patternBreak = parsed.patternBreak || ''
      const rationale = parsed.rationale || ''
      const executions = parsed.creativeExecutions || {}
      const staticPost = executions.staticSocialPost || {}

      // Format as readable markdown instead of raw JSON
      const formatted = `## Campaign Concept

### Goal & Guardrails
${goalAndGuardrails}

### Human Truth
${humanTruth}

### Pattern Break
${patternBreak}

### Rationale
${rationale}

### Creative Execution
**Headline:** ${staticPost.headline || 'N/A'}
${staticPost.subheadline ? `**Subheadline:** ${staticPost.subheadline}` : ''}
${staticPost.design ? `**Design:** ${JSON.stringify(staticPost.design, null, 2)}` : ''}
${staticPost.cta ? `**CTA:** ${staticPost.cta}` : ''}
`

      return (
        <div className="p-3 bg-purple-50 dark:bg-purple-950/20 border border-purple-200 dark:border-purple-800 rounded-lg">
          <div className="text-xs font-semibold text-purple-700 dark:text-purple-300 mb-2">
            🎯 Campaign Concept Generated
          </div>
          <Markdown>{formatted}</Markdown>
        </div>
      )
    } catch (e) {
      // If parsing fails, try to extract JSON from the content
      // Sometimes the content might have multiple JSON objects
      const jsonMatch = content.match(/\{[\s\S]*"goalAndGuardrails"[\s\S]*\}/)
      if (jsonMatch) {
        try {
          const parsed = JSON.parse(jsonMatch[0])
          const cleaned: any = {}
          if (parsed.goalAndGuardrails) cleaned.goalAndGuardrails = parsed.goalAndGuardrails
          if (parsed.humanTruth) cleaned.humanTruth = parsed.humanTruth
          if (parsed.patternBreak) cleaned.patternBreak = parsed.patternBreak
          if (parsed.rationale) cleaned.rationale = parsed.rationale
          if (parsed.creativeExecutions) cleaned.creativeExecutions = parsed.creativeExecutions
          return (
            <div className="p-2 bg-muted rounded-lg">
              <Markdown>{'```json\n' + JSON.stringify(cleaned, null, 2) + '\n```'}</Markdown>
            </div>
          )
        } catch (e2) {
          // Fall through to default display
        }
      }
    }
  }

  // Extract image URL and image_id from result text for image generation tools
  const extractImageFromResult = (text: string): { imageUrl?: string; imageId?: string; markdown?: string } => {
    // Pattern 1: image_id: filename.jpg in markdown format ![image_id: filename](url)
    const markdownImageMatch = text.match(/!\[image_id:\s*([^\]]+)\]\(([^)]+)\)/)
    if (markdownImageMatch) {
      return {
        imageUrl: markdownImageMatch[2],
        imageId: markdownImageMatch[1],
        markdown: `![Generated image](${markdownImageMatch[2]})`
      }
    }

    // Pattern 2: "Image ID: filename.jpg" or "Image ID: filename" - extract filename
    const imageIdMatch = text.match(/Image ID:\s*([^\s\n.]+(?:\.(?:jpg|jpeg|png|webp|gif))?)/i)
    if (imageIdMatch) {
      const filename = imageIdMatch[1].trim()
      // Try to find URL in text
      const urlMatch = text.match(/(https?:\/\/[^\s\n]+)/)
      if (urlMatch) {
        return {
          imageUrl: urlMatch[1],
          imageId: filename,
          markdown: `![Generated image](${urlMatch[1]})`
        }
      }
      // If no URL found, construct it from filename (assuming it's in Supabase)
      // Format: /api/file/filename or construct Supabase URL
      const imageUrl = `/api/file/${filename}`
      return {
        imageUrl: imageUrl,
        imageId: filename,
        markdown: `![Generated image](${imageUrl})`
      }
    }

    // Pattern 3: Just URL in text (fallback)
    const urlMatch = text.match(/(https?:\/\/[^\s\n]+)/)
    if (urlMatch && (urlMatch[1].includes('.jpg') || urlMatch[1].includes('.jpeg') || urlMatch[1].includes('.png') || urlMatch[1].includes('.webp'))) {
      return {
        imageUrl: urlMatch[1],
        markdown: `![Generated image](${urlMatch[1]})`
      }
    }

    return {}
  }

  const imageInfo = extractImageFromResult(content)

  // If we found an image, display it prominently
  if (imageInfo.markdown) {
    return (
      <div className="p-2 bg-muted rounded-lg">
        <Markdown>{imageInfo.markdown}</Markdown>
      </div>
    )
  }

  // Otherwise, display the content as-is
  return (
    <div className="p-2 bg-muted rounded-lg">
      <Markdown>{content}</Markdown>
    </div>
  )
}

export default ToolCallContentV2
