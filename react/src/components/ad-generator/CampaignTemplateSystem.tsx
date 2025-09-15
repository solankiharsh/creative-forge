import React, { useState, useCallback, useEffect } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  FileTemplate, 
  Plus, 
  Save, 
  Download, 
  Upload, 
  Edit, 
  Trash2, 
  Copy,
  Star,
  Search,
  Filter,
  Tag,
  Calendar,
  User,
  Target
} from 'lucide-react'

interface CampaignTemplate {
  id: string
  name: string
  description: string
  category: string
  tags: string[]
  campaignDescription: string
  targetAudience: string
  brandVoice: string
  complianceLevel: 'strict' | 'moderate' | 'flexible'
  createdAt: Date
  updatedAt: Date
  isDefault: boolean
  isStarred: boolean
  usageCount: number
  metadata: {
    industry?: string
    platform?: string
    budget?: string
    duration?: string
  }
}

interface CampaignTemplateSystemProps {
  onLoadTemplate: (template: CampaignTemplate) => void
  onSaveTemplate: (template: Omit<CampaignTemplate, 'id' | 'createdAt' | 'updatedAt' | 'usageCount'>) => void
  currentCampaign?: {
    description: string
    targetAudience: string
    brandVoice: string
  }
  className?: string
}

const defaultTemplates: CampaignTemplate[] = [
  {
    id: 'fintech-startup',
    name: 'Fintech Startup Launch',
    description: 'Template for launching a new fintech product with compliance focus',
    category: 'Finance',
    tags: ['fintech', 'startup', 'launch', 'compliance'],
    campaignDescription: 'Launch our innovative mobile banking app that helps users manage their finances with AI-powered insights and budgeting tools.',
    targetAudience: 'Tech-savvy millennials and Gen Z users aged 25-40 who are looking for better financial management tools',
    brandVoice: 'Professional yet approachable, innovative, trustworthy, and user-focused',
    complianceLevel: 'strict',
    createdAt: new Date(),
    updatedAt: new Date(),
    isDefault: true,
    isStarred: false,
    usageCount: 0,
    metadata: {
      industry: 'Financial Services',
      platform: 'Mobile App',
      budget: 'Medium',
      duration: '3 months'
    }
  },
  {
    id: 'ecommerce-holiday',
    name: 'E-commerce Holiday Campaign',
    description: 'High-converting holiday shopping campaign template',
    category: 'E-commerce',
    tags: ['holiday', 'ecommerce', 'shopping', 'seasonal'],
    campaignDescription: 'Drive holiday sales for our online store featuring premium products with special holiday discounts and gift bundles.',
    targetAudience: 'Holiday shoppers aged 25-55 looking for quality gifts and deals',
    brandVoice: 'Warm, festive, exciting, and value-focused',
    complianceLevel: 'moderate',
    createdAt: new Date(),
    updatedAt: new Date(),
    isDefault: true,
    isStarred: false,
    usageCount: 0,
    metadata: {
      industry: 'Retail',
      platform: 'E-commerce',
      budget: 'High',
      duration: '2 months'
    }
  },
  {
    id: 'saas-trial',
    name: 'SaaS Free Trial',
    description: 'Convert free trial users to paid subscriptions',
    category: 'SaaS',
    tags: ['saas', 'trial', 'conversion', 'b2b'],
    campaignDescription: 'Convert free trial users to paid subscriptions by showcasing key features and ROI of our project management software.',
    targetAudience: 'Small to medium business owners and project managers aged 30-50',
    brandVoice: 'Professional, solution-oriented, and results-driven',
    complianceLevel: 'moderate',
    createdAt: new Date(),
    updatedAt: new Date(),
    isDefault: true,
    isStarred: false,
    usageCount: 0,
    metadata: {
      industry: 'Technology',
      platform: 'Web App',
      budget: 'Medium',
      duration: '1 month'
    }
  }
]

export default function CampaignTemplateSystem({
  onLoadTemplate,
  onSaveTemplate,
  currentCampaign,
  className
}: CampaignTemplateSystemProps) {
  const [templates, setTemplates] = useState<CampaignTemplate[]>(defaultTemplates)
  const [selectedCategory, setSelectedCategory] = useState<string>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [editingTemplate, setEditingTemplate] = useState<CampaignTemplate | null>(null)

  // Filter templates
  const filteredTemplates = templates.filter(template => {
    const matchesCategory = selectedCategory === 'all' || template.category === selectedCategory
    const matchesSearch = searchQuery === '' || 
      template.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      template.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
      template.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()))
    
    return matchesCategory && matchesSearch
  })

  // Get unique categories
  const categories = ['all', ...new Set(templates.map(t => t.category))]

  // Load template
  const handleLoadTemplate = useCallback((template: CampaignTemplate) => {
    onLoadTemplate(template)
    // Increment usage count
    setTemplates(prev => prev.map(t => 
      t.id === template.id ? { ...t, usageCount: t.usageCount + 1 } : t
    ))
  }, [onLoadTemplate])

  // Save new template
  const handleSaveTemplate = useCallback((templateData: any) => {
    const newTemplate: CampaignTemplate = {
      ...templateData,
      id: `template_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      createdAt: new Date(),
      updatedAt: new Date(),
      usageCount: 0
    }
    
    setTemplates(prev => [...prev, newTemplate])
    setShowCreateForm(false)
  }, [])

  // Delete template
  const handleDeleteTemplate = useCallback((templateId: string) => {
    setTemplates(prev => prev.filter(t => t.id !== templateId))
  }, [])

  // Toggle star
  const handleToggleStar = useCallback((templateId: string) => {
    setTemplates(prev => prev.map(t => 
      t.id === templateId ? { ...t, isStarred: !t.isStarred } : t
    ))
  }, [])

  // Duplicate template
  const handleDuplicateTemplate = useCallback((template: CampaignTemplate) => {
    const duplicatedTemplate: CampaignTemplate = {
      ...template,
      id: `template_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      name: `${template.name} (Copy)`,
      createdAt: new Date(),
      updatedAt: new Date(),
      usageCount: 0,
      isDefault: false
    }
    
    setTemplates(prev => [...prev, duplicatedTemplate])
  }, [])

  return (
    <div className={className}>
      <Tabs defaultValue="browse" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="browse">Browse Templates</TabsTrigger>
          <TabsTrigger value="create">Create Template</TabsTrigger>
          <TabsTrigger value="my-templates">My Templates</TabsTrigger>
        </TabsList>

        <TabsContent value="browse" className="space-y-4">
          {/* Search and Filter */}
          <div className="flex items-center gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="text"
                placeholder="Search templates..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:border-blue-500"
              />
            </div>
            
            <div className="flex items-center gap-2">
              <Filter className="w-4 h-4 text-slate-400" />
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500"
              >
                {categories.map(category => (
                  <option key={category} value={category}>
                    {category === 'all' ? 'All Categories' : category}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Templates Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <AnimatePresence>
              {filteredTemplates.map((template, index) => (
                <motion.div
                  key={template.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ delay: index * 0.1 }}
                >
                  <Card className="bg-slate-800 border-slate-700 hover:border-slate-600 transition-colors">
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <CardTitle className="text-lg text-white flex items-center gap-2">
                            {template.isStarred && <Star className="w-4 h-4 text-yellow-400 fill-current" />}
                            {template.name}
                          </CardTitle>
                          <p className="text-sm text-slate-400 mt-1">
                            {template.description}
                          </p>
                        </div>
                        <div className="flex items-center gap-1">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleToggleStar(template.id)}
                            className="p-1 h-auto"
                          >
                            <Star className={`w-4 h-4 ${template.isStarred ? 'text-yellow-400 fill-current' : 'text-slate-400'}`} />
                          </Button>
                        </div>
                      </div>
                    </CardHeader>
                    
                    <CardContent className="space-y-3">
                      <div className="flex items-center gap-2">
                        <Badge variant="outline" className="text-xs">
                          {template.category}
                        </Badge>
                        <Badge 
                          variant="outline" 
                          className={`text-xs ${
                            template.complianceLevel === 'strict' ? 'border-red-500 text-red-400' :
                            template.complianceLevel === 'moderate' ? 'border-yellow-500 text-yellow-400' :
                            'border-green-500 text-green-400'
                          }`}
                        >
                          {template.complianceLevel}
                        </Badge>
                      </div>
                      
                      <div className="flex flex-wrap gap-1">
                        {template.tags.slice(0, 3).map(tag => (
                          <Badge key={tag} variant="secondary" className="text-xs">
                            {tag}
                          </Badge>
                        ))}
                        {template.tags.length > 3 && (
                          <Badge variant="secondary" className="text-xs">
                            +{template.tags.length - 3}
                          </Badge>
                        )}
                      </div>
                      
                      <div className="text-xs text-slate-500 space-y-1">
                        <div className="flex items-center gap-2">
                          <Target className="w-3 h-3" />
                          {template.metadata.industry}
                        </div>
                        <div className="flex items-center gap-2">
                          <Calendar className="w-3 h-3" />
                          Used {template.usageCount} times
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-2 pt-2">
                        <Button
                          size="sm"
                          onClick={() => handleLoadTemplate(template)}
                          className="flex-1"
                        >
                          Use Template
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleDuplicateTemplate(template)}
                        >
                          <Copy className="w-4 h-4" />
                        </Button>
                        {!template.isDefault && (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleDeleteTemplate(template.id)}
                            className="text-red-400 hover:text-red-300"
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>

          {filteredTemplates.length === 0 && (
            <div className="text-center py-12">
              <FileTemplate className="w-16 h-16 text-slate-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-slate-400 mb-2">No Templates Found</h3>
              <p className="text-sm text-slate-500">
                Try adjusting your search or filter criteria
              </p>
            </div>
          )}
        </TabsContent>

        <TabsContent value="create" className="space-y-4">
          <CreateTemplateForm
            onSave={handleSaveTemplate}
            currentCampaign={currentCampaign}
          />
        </TabsContent>

        <TabsContent value="my-templates" className="space-y-4">
          <div className="text-center py-8">
            <User className="w-16 h-16 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-slate-400 mb-2">My Templates</h3>
            <p className="text-sm text-slate-500">
              Templates you've created will appear here
            </p>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}

// Create Template Form Component
function CreateTemplateForm({ 
  onSave, 
  currentCampaign 
}: { 
  onSave: (template: any) => void
  currentCampaign?: any 
}) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    category: 'General',
    tags: [] as string[],
    campaignDescription: currentCampaign?.description || '',
    targetAudience: currentCampaign?.targetAudience || '',
    brandVoice: currentCampaign?.brandVoice || '',
    complianceLevel: 'moderate' as 'strict' | 'moderate' | 'flexible',
    metadata: {
      industry: '',
      platform: '',
      budget: '',
      duration: ''
    }
  })

  const [newTag, setNewTag] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSave(formData)
  }

  const addTag = () => {
    if (newTag.trim() && !formData.tags.includes(newTag.trim())) {
      setFormData(prev => ({
        ...prev,
        tags: [...prev.tags, newTag.trim()]
      }))
      setNewTag('')
    }
  }

  const removeTag = (tagToRemove: string) => {
    setFormData(prev => ({
      ...prev,
      tags: prev.tags.filter(tag => tag !== tagToRemove)
    }))
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Template Name
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              placeholder="Enter template name"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Description
            </label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              placeholder="Describe this template"
              rows={3}
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Category
            </label>
            <select
              value={formData.category}
              onChange={(e) => setFormData(prev => ({ ...prev, category: e.target.value }))}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
            >
              <option value="General">General</option>
              <option value="Finance">Finance</option>
              <option value="E-commerce">E-commerce</option>
              <option value="SaaS">SaaS</option>
              <option value="Healthcare">Healthcare</option>
              <option value="Education">Education</option>
              <option value="Technology">Technology</option>
            </select>
          </div>
        </div>
        
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Campaign Description
            </label>
            <textarea
              value={formData.campaignDescription}
              onChange={(e) => setFormData(prev => ({ ...prev, campaignDescription: e.target.value }))}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              placeholder="Describe your campaign"
              rows={3}
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Target Audience
            </label>
            <input
              type="text"
              value={formData.targetAudience}
              onChange={(e) => setFormData(prev => ({ ...prev, targetAudience: e.target.value }))}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              placeholder="Describe your target audience"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Brand Voice
            </label>
            <input
              type="text"
              value={formData.brandVoice}
              onChange={(e) => setFormData(prev => ({ ...prev, brandVoice: e.target.value }))}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              placeholder="Describe your brand voice"
              required
            />
          </div>
        </div>
      </div>
      
      <div className="flex items-center gap-4">
        <Button type="submit" className="flex items-center gap-2">
          <Save className="w-4 h-4" />
          Save Template
        </Button>
        <Button type="button" variant="outline">
          Cancel
        </Button>
      </div>
    </form>
  )
}
