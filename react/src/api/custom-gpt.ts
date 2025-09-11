/**
 * Custom GPT API service
 */

export interface Document {
  id: string
  filename: string
  size: number
  uploadedAt: string
}

export interface CustomGPT {
  id: string
  name: string
  description: string
  instructions: string
  documents: Document[]
  tools: Array<{
    name: string
    filename: string
    description: string
  }>
  created_at: string
}

export interface CreateGPTRequest {
  name: string
  description: string
  instructions: string
  document_ids: string[]
}

export interface GenerateToolRequest {
  gpt_id: string
  tool_name: string
  tool_description: string
  instructions: string
}

class CustomGPTAPI {
  private baseURL = '/api/custom-gpt'

  async uploadDocument(file: File): Promise<{ success: boolean; document_id: string; filename: string }> {
    const formData = new FormData()
    formData.append('file', file)

    const response = await fetch(`${this.baseURL}/upload-document`, {
      method: 'POST',
      body: formData,
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  async createGPT(request: CreateGPTRequest): Promise<{ success: boolean; gpt_id: string; message: string }> {
    const response = await fetch(`${this.baseURL}/create-gpt`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  async generateTool(request: GenerateToolRequest): Promise<{ success: boolean; tool_filename: string; message: string }> {
    const response = await fetch(`${this.baseURL}/generate-tool`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  async listGPTs(): Promise<{ success: boolean; gpts: CustomGPT[] }> {
    const response = await fetch(`${this.baseURL}/list-gpts`)

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  async getGPT(gptId: string): Promise<{ success: boolean; gpt: CustomGPT }> {
    const response = await fetch(`${this.baseURL}/gpt/${gptId}`)

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  async deleteGPT(gptId: string): Promise<{ success: boolean; message: string }> {
    const response = await fetch(`${this.baseURL}/gpt/${gptId}`, {
      method: 'DELETE',
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }
}

export const customGPTAPI = new CustomGPTAPI()
