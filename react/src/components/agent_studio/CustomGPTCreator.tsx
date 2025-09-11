import React, { useState, useCallback } from 'react'
import { Button } from '../ui/button'
import { Input } from '../ui/input'
import { Textarea } from '../ui/textarea'
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card'
import { Badge } from '../ui/badge'
import { Upload, FileText, Plus, Trash2, Wand2 } from 'lucide-react'
import { toast } from 'sonner'

interface Document {
  id: string
  filename: string
  size: number
  uploadedAt: string
}

interface CustomGPT {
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
}

const CustomGPTCreator: React.FC = () => {
  const [gptName, setGptName] = useState('')
  const [gptDescription, setGptDescription] = useState('')
  const [instructions, setInstructions] = useState('')
  const [uploadedDocuments, setUploadedDocuments] = useState<Document[]>([])
  const [customGPTs, setCustomGPTs] = useState<CustomGPT[]>([])
  const [isCreating, setIsCreating] = useState(false)
  const [selectedGPT, setSelectedGPT] = useState<CustomGPT | null>(null)
  const [toolName, setToolName] = useState('')
  const [toolDescription, setToolDescription] = useState('')
  const [toolInstructions, setToolInstructions] = useState('')
  const [isGeneratingTool, setIsGeneratingTool] = useState(false)

  const handleFileUpload = useCallback(async (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files
    if (!files) return

    // Define supported file types
    const imageTypes = [
      'image/jpeg',
      'image/jpg',
      'image/png',
      'image/gif',
      'image/bmp',
      'image/webp'
    ]

    const documentTypes = [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.openxmlformats-officedocument.presentationml.presentation',
      'text/plain',
      'text/markdown',
      'text/html'
    ]

    for (const file of Array.from(files)) {
      let endpoint = ''
      let isImage = false

      // Determine file type and endpoint
      if (imageTypes.includes(file.type)) {
        endpoint = '/api/upload_image'
        isImage = true
      } else if (documentTypes.includes(file.type)) {
        endpoint = '/api/custom-gpt/upload-document'
        isImage = false
      } else {
        toast.error(`${file.name} is not a supported file type`)
        continue
      }

      try {
        const formData = new FormData()
        formData.append('file', file)

        const response = await fetch(endpoint, {
          method: 'POST',
          body: formData,
        })

        const result = await response.json()
        if (result.success) {
          const newDoc: Document = {
            id: result.document_id || result.image_id, // Handle different response formats
            filename: result.filename,
            size: file.size,
            uploadedAt: new Date().toISOString()
          }
          setUploadedDocuments(prev => [...prev, newDoc])
          toast.success(`${file.name} uploaded successfully`)
        } else {
          throw new Error('Upload failed')
        }
      } catch (error) {
        toast.error(`Failed to upload ${file.name}`)
      }
    }
  }, [])

  const handleCreateGPT = useCallback(async () => {
    if (!gptName.trim() || !instructions.trim()) {
      toast.error("Please provide a name and instructions for your GPT")
      return
    }

    setIsCreating(true)
    try {
      const response = await fetch('/api/custom-gpt/create-gpt', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: gptName,
          description: gptDescription,
          instructions: instructions,
          document_ids: uploadedDocuments.map(doc => doc.id)
        })
      })

      const result = await response.json()
      if (result.success) {
        const newGPT: CustomGPT = {
          id: result.gpt_id,
          name: gptName,
          description: gptDescription,
          instructions: instructions,
          documents: uploadedDocuments,
          tools: []
        }
        setCustomGPTs(prev => [...prev, newGPT])

        // Reset form
        setGptName('')
        setGptDescription('')
        setInstructions('')
        setUploadedDocuments([])

        toast.success(result.message)
      } else {
        throw new Error('Creation failed')
      }
    } catch (error) {
      toast.error("Failed to create custom GPT")
    } finally {
      setIsCreating(false)
    }
  }, [gptName, gptDescription, instructions, uploadedDocuments])

  const handleGenerateTool = useCallback(async () => {
    if (!selectedGPT || !toolName.trim() || !toolInstructions.trim()) {
      toast.error("Please provide tool name and instructions")
      return
    }

    setIsGeneratingTool(true)
    try {
      const response = await fetch('/api/custom-gpt/generate-tool', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gpt_id: selectedGPT.id,
          tool_name: toolName,
          tool_description: toolDescription,
          instructions: toolInstructions
        })
      })

      const result = await response.json()
      if (result.success) {
        const newTool = {
          name: toolName,
          filename: result.tool_filename,
          description: toolDescription
        }

        setCustomGPTs(prev => prev.map(gpt =>
          gpt.id === selectedGPT.id
            ? { ...gpt, tools: [...gpt.tools, newTool] }
            : gpt
        ))

        setSelectedGPT(prev => prev ? { ...prev, tools: [...prev.tools, newTool] } : null)

        // Reset tool form
        setToolName('')
        setToolDescription('')
        setToolInstructions('')

        toast.success(result.message)
      } else {
        throw new Error('Generation failed')
      }
    } catch (error) {
      toast.error("Failed to generate tool")
    } finally {
      setIsGeneratingTool(false)
    }
  }, [selectedGPT, toolName, toolDescription, toolInstructions])

  const removeDocument = useCallback((docId: string) => {
    setUploadedDocuments(prev => prev.filter(doc => doc.id !== docId))
  }, [])

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Create Custom GPT Section */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wand2 className="h-5 w-5" />
              Create Custom GPT
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-sm font-medium mb-2 block">GPT Name *</label>
              <Input
                placeholder="e.g., Headline Creator GPT"
                value={gptName}
                onChange={(e) => setGptName(e.target.value)}
              />
            </div>

            <div>
              <label className="text-sm font-medium mb-2 block">Description</label>
              <Input
                placeholder="Brief description of what this GPT does"
                value={gptDescription}
                onChange={(e) => setGptDescription(e.target.value)}
              />
            </div>

            <div>
              <label className="text-sm font-medium mb-2 block">Instructions *</label>
              <Textarea
                placeholder="Detailed instructions for the GPT behavior, including how to use uploaded documents..."
                value={instructions}
                onChange={(e) => setInstructions(e.target.value)}
                className="min-h-[200px]"
              />
            </div>

            <div>
              <label className="text-sm font-medium mb-2 block">Upload Knowledge Documents</label>
              <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center">
                <input
                  type="file"
                  multiple
                  accept=".pdf,.txt,.md,.docx,.doc,.html,.htm,.ppt,.pptx,.jpg,.jpeg,.png,.gif,.bmp,.webp"
                  onChange={handleFileUpload}
                  className="hidden"
                  id="file-upload"
                />
                <label htmlFor="file-upload" className="cursor-pointer">
                  <Upload className="h-8 w-8 mx-auto mb-2 text-gray-400" />
                  <p className="text-sm text-gray-600">
                    Click to upload documents or drag and drop
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    PDF, TXT, MD, DOCX, DOC, HTML, PPT, PPTX, JPG, PNG, GIF files supported
                  </p>
                </label>
              </div>

              {uploadedDocuments.length > 0 && (
                <div className="mt-4 space-y-2">
                  <p className="text-sm font-medium">Uploaded Documents:</p>
                  {uploadedDocuments.map((doc) => (
                    <div key={doc.id} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4" />
                        <span className="text-sm">{doc.filename}</span>
                        <Badge variant="secondary" className="text-xs">
                          {(doc.size / 1024).toFixed(1)}KB
                        </Badge>
                      </div>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => removeDocument(doc.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <Button
              onClick={handleCreateGPT}
              disabled={isCreating || !gptName.trim() || !instructions.trim()}
              className="w-full"
            >
              {isCreating ? 'Creating GPT...' : 'Create Custom GPT'}
            </Button>
          </CardContent>
        </Card>

        {/* Generated Tools Section */}
        <Card>
          <CardHeader>
            <CardTitle>Your Custom GPTs</CardTitle>
          </CardHeader>
          <CardContent>
            {customGPTs.length === 0 ? (
              <p className="text-gray-500 text-center py-8">
                No custom GPTs created yet. Create your first GPT to get started!
              </p>
            ) : (
              <div className="space-y-4">
                {customGPTs.map((gpt) => (
                  <div key={gpt.id} className="border rounded-lg p-4">
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="font-medium">{gpt.name}</h3>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setSelectedGPT(gpt)}
                      >
                        Generate Tool
                      </Button>
                    </div>
                    <p className="text-sm text-gray-600 mb-2">{gpt.description}</p>
                    <div className="flex flex-wrap gap-1 mb-2">
                      {gpt.documents.map((doc) => (
                        <Badge key={doc.id} variant="secondary" className="text-xs">
                          {doc.filename}
                        </Badge>
                      ))}
                    </div>
                    {gpt.tools.length > 0 && (
                      <div>
                        <p className="text-sm font-medium mb-1">Generated Tools:</p>
                        <div className="space-y-1">
                          {gpt.tools.map((tool, idx) => (
                            <div key={idx} className="text-xs bg-green-50 p-2 rounded">
                              <span className="font-medium">{tool.name}</span>
                              <span className="text-gray-500 ml-2">({tool.filename})</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Tool Generation Modal */}
      {selectedGPT && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <Card className="w-full max-w-2xl max-h-[80vh] overflow-y-auto">
            <CardHeader>
              <CardTitle>Generate Tool for {selectedGPT.name}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">Tool Name *</label>
                <Input
                  placeholder="e.g., create_scroll_stopping_headlines"
                  value={toolName}
                  onChange={(e) => setToolName(e.target.value)}
                />
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">Tool Description</label>
                <Input
                  placeholder="Brief description of what this tool does"
                  value={toolDescription}
                  onChange={(e) => setToolDescription(e.target.value)}
                />
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">Tool Instructions *</label>
                <Textarea
                  placeholder="Detailed instructions for how this tool should work. Be specific about inputs, outputs, and behavior..."
                  value={toolInstructions}
                  onChange={(e) => setToolInstructions(e.target.value)}
                  className="min-h-[300px]"
                />
              </div>

              <div className="flex gap-2 pt-4">
                <Button
                  onClick={handleGenerateTool}
                  disabled={isGeneratingTool || !toolName.trim() || !toolInstructions.trim()}
                  className="flex-1"
                >
                  {isGeneratingTool ? 'Generating Tool...' : 'Generate Tool'}
                </Button>
                <Button
                  variant="outline"
                  onClick={() => setSelectedGPT(null)}
                  disabled={isGeneratingTool}
                >
                  Cancel
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}

export default CustomGPTCreator
