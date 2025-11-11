export interface Template {
    id: string
    name: string
    description: string
    category: string
    thumbnail: string
    workflow: {
        model: string
        prompt_template: string
        negative_prompt: string
        supports_input_images?: boolean
        max_input_images?: number
        preloaded_images?: Array<{
            url: string
            description: string
        }>
    }
}

export interface ApplyTemplateRequest {
    prompt: string
}

export interface ApplyTemplateResponse {
    template_id: string
    original_prompt: string
    final_prompt: string
    workflow: any
    status: string
}

/**
 * Get all available templates
 */
export async function listTemplates(): Promise<Template[]> {
    try {
        const response = await fetch('/api/templates/list_templates')
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
        }
        return await response.json()
    } catch (error) {
        console.error('Failed to fetch templates:', error)
        return []
    }
}

/**
 * Get a specific template by ID
 */
export async function getTemplate(templateId: string): Promise<Template | null> {
    try {
        const response = await fetch(`/api/templates/${templateId}`)
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
        }
        return await response.json()
    } catch (error) {
        console.error(`Failed to fetch template ${templateId}:`, error)
        return null
    }
}

/**
 * Apply a template to generate content
 */
export async function applyTemplate(
    templateId: string,
    request: ApplyTemplateRequest
): Promise<ApplyTemplateResponse | null> {
    try {
        const response = await fetch(`/api/templates/${templateId}/apply`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        })
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
        }
        return await response.json()
    } catch (error) {
        console.error(`Failed to apply template ${templateId}:`, error)
        return null
    }
} 