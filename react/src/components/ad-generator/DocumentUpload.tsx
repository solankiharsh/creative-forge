import React, { useState, useRef } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  Upload, 
  FileText, 
  X, 
  CheckCircle, 
  AlertTriangle,
  Download,
  Eye,
  Trash2
} from 'lucide-react'

interface UploadedDocument {
  id: string
  name: string
  size: number
  type: string
  status: 'uploading' | 'processing' | 'completed' | 'error'
  progress?: number
  analysis?: {
    topics?: string[]
    audience?: string[]
    goals?: string[]
    summary?: string
    // Backend returns these field names
    key_topics?: string[]
    target_audience?: string[]
    campaign_goals?: string[]
    word_count?: number
    char_count?: number
    brand_voice?: string
    compliance_notes?: string[]
  }
}

interface DocumentUploadProps {
  onDocumentAnalyzed: (analysis: any) => void
  className?: string
}

export default function DocumentUpload({ onDocumentAnalyzed, className }: DocumentUploadProps) {
  const [uploadedDocuments, setUploadedDocuments] = useState<UploadedDocument[]>([])
  const [isDragOver, setIsDragOver] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const handleFileSelect = async (files: FileList | null) => {
    if (!files) return

    Array.from(files).forEach(async (file) => {
      // Validate file type
      const allowedTypes = ['application/pdf', 'text/plain', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
      if (!allowedTypes.includes(file.type)) {
        alert('Please upload PDF, TXT, or DOC files only')
        return
      }

      // Validate file size (10MB limit)
      if (file.size > 10 * 1024 * 1024) {
        alert('File size must be less than 10MB')
        return
      }

      const documentId = Math.random().toString(36).substr(2, 9)
      const newDocument: UploadedDocument = {
        id: documentId,
        name: file.name,
        size: file.size,
        type: file.type,
        status: 'uploading',
        progress: 0
      }

      setUploadedDocuments(prev => [...prev, newDocument])

      try {
        // Simulate upload progress
        for (let progress = 0; progress <= 100; progress += 10) {
          await new Promise(resolve => setTimeout(resolve, 100))
          setUploadedDocuments(prev => 
            prev.map(doc => 
              doc.id === documentId 
                ? { ...doc, progress }
                : doc
            )
          )
        }

        // Upload file
        const formData = new FormData()
        formData.append('file', file)

        setUploadedDocuments(prev => 
          prev.map(doc => 
            doc.id === documentId 
              ? { ...doc, status: 'processing' as const }
              : doc
          )
        )

        const response = await fetch('/api/ad-generation/document/upload', {
          method: 'POST',
          body: formData
        })

        const result = await response.json()

        if (result.success) {
          setUploadedDocuments(prev => 
            prev.map(doc => 
              doc.id === documentId 
                ? { 
                    ...doc, 
                    status: 'completed' as const,
                    analysis: result.analysis
                  }
                : doc
            )
          )
          
          // Notify parent component
          onDocumentAnalyzed(result.analysis)
        } else {
          throw new Error(result.error || 'Upload failed')
        }
      } catch (error) {
        console.error('Upload error:', error)
        setUploadedDocuments(prev => 
          prev.map(doc => 
            doc.id === documentId 
              ? { ...doc, status: 'error' as const }
              : doc
          )
        )
      }
    })
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(true)
  }

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    handleFileSelect(e.dataTransfer.files)
  }

  const removeDocument = (documentId: string) => {
    setUploadedDocuments(prev => prev.filter(doc => doc.id !== documentId))
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'uploading':
      case 'processing':
        return <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'error':
        return <AlertTriangle className="w-4 h-4 text-red-500" />
      default:
        return <FileText className="w-4 h-4 text-gray-400" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'bg-green-500'
      case 'error': return 'bg-red-500'
      case 'processing': return 'bg-blue-500'
      default: return 'bg-gray-400'
    }
  }

  // Helper function to safely get topics array
  const getTopics = (analysis: any) => {
    return analysis?.key_topics || analysis?.topics || []
  }

  // Helper function to safely get audience array
  const getAudience = (analysis: any) => {
    return analysis?.target_audience || analysis?.audience || []
  }

  return (
    <Card className={`bg-slate-800/50 border-slate-700 ${className}`}>
      <CardHeader>
        <CardTitle className="text-white flex items-center gap-2">
          <Upload className="w-5 h-5" />
          Document Upload
        </CardTitle>
        <p className="text-slate-400 text-sm">
          Upload campaign documents for context analysis (PDF, TXT, DOC)
        </p>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Upload area */}
        <div
          className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
            isDragOver 
              ? 'border-blue-400 bg-blue-900/20' 
              : 'border-slate-600 hover:border-slate-500'
          }`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <Upload className="w-8 h-8 mx-auto mb-3 text-slate-400" />
          <p className="text-slate-300 mb-2">
            Drag and drop files here, or{' '}
            <button
              onClick={() => fileInputRef.current?.click()}
              className="text-blue-400 hover:text-blue-300 underline"
            >
              browse
            </button>
          </p>
          <p className="text-xs text-slate-500">
            Supports PDF, TXT, DOC files up to 10MB
          </p>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.txt,.doc,.docx"
            onChange={(e) => handleFileSelect(e.target.files)}
            className="hidden"
          />
        </div>

        {/* Uploaded documents */}
        {uploadedDocuments.length > 0 && (
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-slate-300">Uploaded Documents</h4>
            {uploadedDocuments.map((doc) => (
              <motion.div
                key={doc.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="p-3 bg-slate-700/30 rounded-lg border border-slate-600"
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    {getStatusIcon(doc.status)}
                    <span className="text-white text-sm font-medium">{doc.name}</span>
                    <Badge variant="outline" className="text-xs">
                      {formatFileSize(doc.size)}
                    </Badge>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => removeDocument(doc.id)}
                    className="text-slate-400 hover:text-red-400"
                  >
                    <X className="w-4 h-4" />
                  </Button>
                </div>

                {doc.status === 'uploading' && doc.progress !== undefined && (
                  <div className="space-y-1">
                    <Progress value={doc.progress} className="w-full h-1" />
                    <p className="text-xs text-slate-400">Uploading... {doc.progress}%</p>
                  </div>
                )}

                {doc.status === 'processing' && (
                  <div className="space-y-1">
                    <Progress value={100} className="w-full h-1" />
                    <p className="text-xs text-slate-400">Processing document...</p>
                  </div>
                )}

                {doc.status === 'completed' && doc.analysis && (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2">
                      <CheckCircle className="w-3 h-3 text-green-500" />
                      <span className="text-xs text-green-400">Analysis complete</span>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div>
                        <span className="text-slate-400">Topics: </span>
                        <span className="text-white">
                          {(() => {
                            const topics = getTopics(doc.analysis)
                            return topics.length > 0 
                              ? topics.slice(0, 3).join(', ') + (topics.length > 3 ? '...' : '')
                              : 'None identified'
                          })()}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400">Audience: </span>
                        <span className="text-white">
                          {(() => {
                            const audience = getAudience(doc.analysis)
                            return audience.length > 0 
                              ? audience.slice(0, 2).join(', ')
                              : 'Not specified'
                          })()}
                        </span>
                      </div>
                    </div>

                    {/* Show additional analysis data if available */}
                    {doc.analysis.word_count && (
                      <div className="text-xs text-slate-400">
                        Word count: {doc.analysis.word_count} | Characters: {doc.analysis.char_count}
                      </div>
                    )}

                    {doc.analysis.summary && (
                      <div className="text-xs text-slate-300 bg-slate-800/50 p-2 rounded">
                        <strong>Summary:</strong> {doc.analysis.summary}
                      </div>
                    )}
                  </div>
                )}

                {doc.status === 'error' && (
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="w-3 h-3 text-red-500" />
                    <span className="text-xs text-red-400">Upload failed</span>
                  </div>
                )}
              </motion.div>
            ))}
          </div>
        )}

        {/* Analysis summary */}
        {uploadedDocuments.some(doc => doc.status === 'completed' && doc.analysis) && (
          <div className="p-3 bg-green-900/20 border border-green-700/30 rounded-lg">
            <h4 className="text-sm font-medium text-green-300 mb-2 flex items-center gap-1">
              <CheckCircle className="w-3 h-3" />
              Document Analysis Complete
            </h4>
            <p className="text-xs text-green-200">
              Campaign context has been extracted and will be used to improve content generation.
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
