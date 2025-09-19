import React, { useState, useCallback, useRef } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  Download, 
  FileText, 
  Image, 
  FileImage, 
  FilePdf, 
  Share2, 
  Copy,
  Check,
  Settings,
  Palette,
  Layout,
  Type,
  Zap
} from 'lucide-react'

interface ExportData {
  headlines: any[]
  socialAds: any[]
  bigIdeas: any[]
  visualAds: any[]
  campaignInfo: {
    description: string
    targetAudience: string
    brandVoice: string
    timestamp: Date
  }
}

interface ExportFunctionalityProps {
  data: ExportData
  className?: string
}

interface ExportFormat {
  id: string
  name: string
  description: string
  icon: React.ReactNode
  extension: string
  mimeType: string
}

const exportFormats: ExportFormat[] = [
  {
    id: 'pdf',
    name: 'PDF Report',
    description: 'Complete campaign report with all content',
    icon: <FilePdf className="w-5 h-5" />,
    extension: 'pdf',
    mimeType: 'application/pdf'
  },
  {
    id: 'images',
    name: 'Images Only',
    description: 'Export visual ads as individual images',
    icon: <FileImage className="w-5 h-5" />,
    extension: 'zip',
    mimeType: 'application/zip'
  },
  {
    id: 'text',
    name: 'Text Content',
    description: 'Export headlines, ads, and ideas as text',
    icon: <FileText className="w-5 h-5" />,
    extension: 'txt',
    mimeType: 'text/plain'
  },
  {
    id: 'json',
    name: 'JSON Data',
    description: 'Export complete data structure',
    icon: <Settings className="w-5 h-5" />,
    extension: 'json',
    mimeType: 'application/json'
  }
]

export default function ExportFunctionality({ data, className }: ExportFunctionalityProps) {
  const [selectedFormat, setSelectedFormat] = useState<string>('pdf')
  const [exportOptions, setExportOptions] = useState({
    includeImages: true,
    includeCompliance: true,
    includeMetadata: true,
    layout: 'professional' as 'professional' | 'creative' | 'minimal',
    colorScheme: 'brand' as 'brand' | 'monochrome' | 'colorful'
  })
  const [isExporting, setIsExporting] = useState(false)
  const [exportProgress, setExportProgress] = useState(0)
  const [copiedItems, setCopiedItems] = useState<Set<string>>(new Set())

  // Copy to clipboard
  const copyToClipboard = useCallback(async (text: string, itemId: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedItems(prev => new Set([...prev, itemId]))
      setTimeout(() => {
        setCopiedItems(prev => {
          const newSet = new Set(prev)
          newSet.delete(itemId)
          return newSet
        })
      }, 2000)
    } catch (err) {
      console.error('Failed to copy to clipboard:', err)
    }
  }, [])

  // Export as PDF
  const exportAsPDF = useCallback(async () => {
    setIsExporting(true)
    setExportProgress(0)
    
    try {
      // Simulate PDF generation progress
      for (let i = 0; i <= 100; i += 10) {
        setExportProgress(i)
        await new Promise(resolve => setTimeout(resolve, 100))
      }
      
      // In a real implementation, you would use a library like jsPDF or Puppeteer
      // For now, we'll create a downloadable text file
      const pdfContent = generatePDFContent(data, exportOptions)
      downloadFile(pdfContent, 'campaign-report.pdf', 'application/pdf')
      
    } catch (error) {
      console.error('PDF export failed:', error)
    } finally {
      setIsExporting(false)
      setExportProgress(0)
    }
  }, [data, exportOptions])

  // Export as images
  const exportAsImages = useCallback(async () => {
    setIsExporting(true)
    setExportProgress(0)
    
    try {
      // Simulate image export progress
      for (let i = 0; i <= 100; i += 20) {
        setExportProgress(i)
        await new Promise(resolve => setTimeout(resolve, 150))
      }
      
      // In a real implementation, you would capture canvas elements or generate images
      // For now, we'll create a placeholder
      const imageData = generateImageData(data)
      downloadFile(imageData, 'visual-ads.zip', 'application/zip')
      
    } catch (error) {
      console.error('Image export failed:', error)
    } finally {
      setIsExporting(false)
      setExportProgress(0)
    }
  }, [data])

  // Export as text
  const exportAsText = useCallback(() => {
    const textContent = generateTextContent(data, exportOptions)
    downloadFile(textContent, 'campaign-content.txt', 'text/plain')
  }, [data, exportOptions])

  // Export as JSON
  const exportAsJSON = useCallback(() => {
    const jsonContent = JSON.stringify(data, null, 2)
    downloadFile(jsonContent, 'campaign-data.json', 'application/json')
  }, [data])

  // Download file helper
  const downloadFile = (content: string, filename: string, mimeType: string) => {
    const blob = new Blob([content], { type: mimeType })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  // Generate PDF content (placeholder)
  const generatePDFContent = (data: ExportData, options: any) => {
    return `
CAMPAIGN REPORT
Generated: ${new Date().toLocaleString()}

CAMPAIGN INFORMATION
Description: ${data.campaignInfo.description}
Target Audience: ${data.campaignInfo.targetAudience}
Brand Voice: ${data.campaignInfo.brandVoice}

HEADLINES
${data.headlines.map((h, i) => `${i + 1}. ${h.text}`).join('\n')}

SOCIAL ADS
${data.socialAds.map((ad, i) => `
Ad ${i + 1}:
Headline: ${ad.headline}
Description: ${ad.description}
CTA: ${ad.cta}
`).join('\n')}

BIG IDEAS
${data.bigIdeas.map((idea, i) => `
Idea ${i + 1}:
Concept: ${idea.concept}
Tagline: ${idea.tagline}
Description: ${idea.description}
`).join('\n')}
    `.trim()
  }

  // Generate text content
  const generateTextContent = (data: ExportData, options: any) => {
    return generatePDFContent(data, options)
  }

  // Generate image data (placeholder)
  const generateImageData = (data: ExportData) => {
    return 'ZIP file containing visual ads would be generated here'
  }

  // Handle export
  const handleExport = useCallback(() => {
    switch (selectedFormat) {
      case 'pdf':
        exportAsPDF()
        break
      case 'images':
        exportAsImages()
        break
      case 'text':
        exportAsText()
        break
      case 'json':
        exportAsJSON()
        break
    }
  }, [selectedFormat, exportAsPDF, exportAsImages, exportAsText, exportAsJSON])

  return (
    <div className={className}>
      <Tabs defaultValue="export" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="export">Export</TabsTrigger>
          <TabsTrigger value="preview">Preview</TabsTrigger>
          <TabsTrigger value="share">Share</TabsTrigger>
        </TabsList>

        <TabsContent value="export" className="space-y-6">
          {/* Export Format Selection */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-white">Export Format</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {exportFormats.map((format) => (
                <Card
                  key={format.id}
                  className={`cursor-pointer transition-all ${
                    selectedFormat === format.id
                      ? 'bg-blue-900/20 border-blue-500'
                      : 'bg-slate-800 border-slate-700 hover:border-slate-600'
                  }`}
                  onClick={() => setSelectedFormat(format.id)}
                >
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className={`p-2 rounded-lg ${
                        selectedFormat === format.id ? 'bg-blue-500' : 'bg-slate-700'
                      }`}>
                        {format.icon}
                      </div>
                      <div>
                        <h4 className="font-semibold text-white">{format.name}</h4>
                        <p className="text-sm text-slate-400">{format.description}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>

          {/* Export Options */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-white">Export Options</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <label className="text-sm text-slate-300">Include Images</label>
                  <input
                    type="checkbox"
                    checked={exportOptions.includeImages}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, includeImages: e.target.checked }))}
                    className="w-4 h-4 text-blue-600 bg-slate-800 border-slate-700 rounded focus:ring-blue-500"
                  />
                </div>
                <div className="flex items-center justify-between">
                  <label className="text-sm text-slate-300">Include Compliance Data</label>
                  <input
                    type="checkbox"
                    checked={exportOptions.includeCompliance}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, includeCompliance: e.target.checked }))}
                    className="w-4 h-4 text-blue-600 bg-slate-800 border-slate-700 rounded focus:ring-blue-500"
                  />
                </div>
                <div className="flex items-center justify-between">
                  <label className="text-sm text-slate-300">Include Metadata</label>
                  <input
                    type="checkbox"
                    checked={exportOptions.includeMetadata}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, includeMetadata: e.target.checked }))}
                    className="w-4 h-4 text-blue-600 bg-slate-800 border-slate-700 rounded focus:ring-blue-500"
                  />
                </div>
              </div>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm text-slate-300 mb-2">Layout Style</label>
                  <select
                    value={exportOptions.layout}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, layout: e.target.value as any }))}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                  >
                    <option value="professional">Professional</option>
                    <option value="creative">Creative</option>
                    <option value="minimal">Minimal</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm text-slate-300 mb-2">Color Scheme</label>
                  <select
                    value={exportOptions.colorScheme}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, colorScheme: e.target.value as any }))}
                    className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                  >
                    <option value="brand">Brand Colors</option>
                    <option value="monochrome">Monochrome</option>
                    <option value="colorful">Colorful</option>
                  </select>
                </div>
              </div>
            </div>
          </div>

          {/* Export Progress */}
          {isExporting && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm text-slate-300">
                <span>Exporting...</span>
                <span>{exportProgress}%</span>
              </div>
              <div className="w-full bg-slate-700 rounded-full h-2">
                <div
                  className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${exportProgress}%` }}
                />
              </div>
            </div>
          )}

          {/* Export Button */}
          <Button
            onClick={handleExport}
            disabled={isExporting}
            className="w-full flex items-center gap-2"
            size="lg"
          >
            <Download className="w-5 h-5" />
            {isExporting ? 'Exporting...' : `Export as ${exportFormats.find(f => f.id === selectedFormat)?.name}`}
          </Button>
        </TabsContent>

        <TabsContent value="preview" className="space-y-4">
          <div className="text-center py-8">
            <FileText className="w-16 h-16 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-slate-400 mb-2">Preview</h3>
            <p className="text-sm text-slate-500">
              Preview of your export will appear here
            </p>
          </div>
        </TabsContent>

        <TabsContent value="share" className="space-y-4">
          <div className="text-center py-8">
            <Share2 className="w-16 h-16 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-slate-400 mb-2">Share</h3>
            <p className="text-sm text-slate-500">
              Share your campaign with team members
            </p>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}

// Quick Copy Component
export function QuickCopy({ data, className }: { data: ExportData, className?: string }) {
  const [copiedItems, setCopiedItems] = useState<Set<string>>(new Set())

  const copyToClipboard = useCallback(async (text: string, itemId: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedItems(prev => new Set([...prev, itemId]))
      setTimeout(() => {
        setCopiedItems(prev => {
          const newSet = new Set(prev)
          newSet.delete(itemId)
          return newSet
        })
      }, 2000)
    } catch (err) {
      console.error('Failed to copy to clipboard:', err)
    }
  }, [])

  return (
    <div className={className}>
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-white">Quick Copy</h3>
        
        {/* Headlines */}
        <div className="space-y-2">
          <h4 className="text-sm font-medium text-slate-300">Headlines</h4>
          {data.headlines.map((headline, index) => (
            <div key={index} className="flex items-center gap-2 p-2 bg-slate-800 rounded-lg">
              <span className="flex-1 text-sm text-white">{headline.text}</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => copyToClipboard(headline.text, `headline-${index}`)}
                className="p-1 h-auto"
              >
                {copiedItems.has(`headline-${index}`) ? (
                  <Check className="w-4 h-4 text-green-400" />
                ) : (
                  <Copy className="w-4 h-4 text-slate-400" />
                )}
              </Button>
            </div>
          ))}
        </div>

        {/* Social Ads */}
        <div className="space-y-2">
          <h4 className="text-sm font-medium text-slate-300">Social Ads</h4>
          {data.socialAds.map((ad, index) => (
            <div key={index} className="p-3 bg-slate-800 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-white">Headline:</span>
                <span className="flex-1 text-sm text-slate-300">{ad.headline}</span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => copyToClipboard(ad.headline, `ad-headline-${index}`)}
                  className="p-1 h-auto"
                >
                  {copiedItems.has(`ad-headline-${index}`) ? (
                    <Check className="w-4 h-4 text-green-400" />
                  ) : (
                    <Copy className="w-4 h-4 text-slate-400" />
                  )}
                </Button>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-white">Description:</span>
                <span className="flex-1 text-sm text-slate-300">{ad.description}</span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => copyToClipboard(ad.description, `ad-description-${index}`)}
                  className="p-1 h-auto"
                >
                  {copiedItems.has(`ad-description-${index}`) ? (
                    <Check className="w-4 h-4 text-green-400" />
                  ) : (
                    <Copy className="w-4 h-4 text-slate-400" />
                  )}
                </Button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
