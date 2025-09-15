import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { 
  Settings, 
  Trash2, 
  Edit3, 
  Save, 
  X, 
  Search,
  Filter,
  SortAsc,
  SortDesc,
  Download,
  Upload,
  AlertTriangle,
  CheckCircle,
  Clock
} from 'lucide-react'

interface ContextMemory {
  id: string
  campaign_description: string
  document_analysis?: any
  generated_content: any
  compliance_scores: any
  timestamp: string
  usage_count: number
  last_used?: string
  tags?: string[]
  notes?: string
}

interface MemoryManagementControlsProps {
  contextMemory: ContextMemory[]
  onDeleteContext: (contextId: string) => void
  onDeleteAllContexts: () => void
  onUpdateContext: (contextId: string, updates: Partial<ContextMemory>) => void
  onExportContexts: () => void
  onImportContexts: (file: File) => void
  onSearchContexts: (query: string) => void
  onSortContexts: (field: string, direction: 'asc' | 'desc') => void
  onFilterContexts: (filter: string) => void
}

export default function MemoryManagementControls({
  contextMemory,
  onDeleteContext,
  onDeleteAllContexts,
  onUpdateContext,
  onExportContexts,
  onImportContexts,
  onSearchContexts,
  onSortContexts,
  onFilterContexts
}: MemoryManagementControlsProps) {
  const [editingContext, setEditingContext] = useState<string | null>(null)
  const [editForm, setEditForm] = useState<Partial<ContextMemory>>({})
  const [searchQuery, setSearchQuery] = useState('')
  const [sortField, setSortField] = useState('timestamp')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('desc')
  const [filterType, setFilterType] = useState('all')
  const [showBulkActions, setShowBulkActions] = useState(false)
  const [selectedContexts, setSelectedContexts] = useState<Set<string>>(new Set())

  const handleEdit = (context: ContextMemory) => {
    setEditingContext(context.id)
    setEditForm({
      campaign_description: context.campaign_description,
      tags: context.tags || [],
      notes: context.notes || ''
    })
  }

  const handleSaveEdit = () => {
    if (editingContext) {
      onUpdateContext(editingContext, editForm)
      setEditingContext(null)
      setEditForm({})
    }
  }

  const handleCancelEdit = () => {
    setEditingContext(null)
    setEditForm({})
  }

  const handleSearch = (query: string) => {
    setSearchQuery(query)
    onSearchContexts(query)
  }

  const handleSort = (field: string) => {
    const newDirection = sortField === field && sortDirection === 'asc' ? 'desc' : 'asc'
    setSortField(field)
    setSortDirection(newDirection)
    onSortContexts(field, newDirection)
  }

  const handleFilter = (filter: string) => {
    setFilterType(filter)
    onFilterContexts(filter)
  }

  const handleSelectContext = (contextId: string) => {
    const newSelected = new Set(selectedContexts)
    if (newSelected.has(contextId)) {
      newSelected.delete(contextId)
    } else {
      newSelected.add(contextId)
    }
    setSelectedContexts(newSelected)
  }

  const handleSelectAll = () => {
    if (selectedContexts.size === contextMemory.length) {
      setSelectedContexts(new Set())
    } else {
      setSelectedContexts(new Set(contextMemory.map(ctx => ctx.id)))
    }
  }

  const handleBulkDelete = () => {
    selectedContexts.forEach(contextId => {
      onDeleteContext(contextId)
    })
    setSelectedContexts(new Set())
    setShowBulkActions(false)
  }

  const handleFileImport = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      onImportContexts(file)
    }
  }

  const getMemoryStats = () => {
    const totalContexts = contextMemory.length
    const totalUsage = contextMemory.reduce((sum, ctx) => sum + ctx.usage_count, 0)
    const avgUsage = totalContexts > 0 ? Math.round(totalUsage / totalContexts) : 0
    const oldestContext = contextMemory.reduce((oldest, ctx) => 
      new Date(ctx.timestamp) < new Date(oldest.timestamp) ? ctx : oldest, 
      contextMemory[0]
    )
    const newestContext = contextMemory.reduce((newest, ctx) => 
      new Date(ctx.timestamp) > new Date(newest.timestamp) ? ctx : newest, 
      contextMemory[0]
    )
    
    return { totalContexts, totalUsage, avgUsage, oldestContext, newestContext }
  }

  const stats = getMemoryStats()

  return (
    <div className="space-y-4">
      {/* Memory Statistics */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <Settings className="w-5 h-5" />
            Memory Management
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="text-center">
              <div className="text-xl font-bold text-white">{stats.totalContexts}</div>
              <div className="text-xs text-slate-400">Total Contexts</div>
            </div>
            <div className="text-center">
              <div className="text-xl font-bold text-white">{stats.totalUsage}</div>
              <div className="text-xs text-slate-400">Total Usage</div>
            </div>
            <div className="text-center">
              <div className="text-xl font-bold text-white">{stats.avgUsage}</div>
              <div className="text-xs text-slate-400">Avg Usage</div>
            </div>
            <div className="text-center">
              <div className="text-xl font-bold text-white">{selectedContexts.size}</div>
              <div className="text-xs text-slate-400">Selected</div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Search and Filter Controls */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardContent className="pt-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Search */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
              <Input
                value={searchQuery}
                onChange={(e) => handleSearch(e.target.value)}
                placeholder="Search contexts..."
                className="pl-10 bg-slate-700 border-slate-600 text-white placeholder-slate-400"
              />
            </div>

            {/* Sort */}
            <div className="flex gap-2">
              <select
                value={sortField}
                onChange={(e) => setSortField(e.target.value)}
                className="flex-1 p-2 bg-slate-700 border border-slate-600 rounded text-white text-sm"
              >
                <option value="timestamp">Date</option>
                <option value="usage_count">Usage</option>
                <option value="campaign_description">Description</option>
              </select>
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleSort(sortField)}
                className="text-slate-300 border-slate-600 hover:bg-slate-700"
              >
                {sortDirection === 'asc' ? <SortAsc className="w-4 h-4" /> : <SortDesc className="w-4 h-4" />}
              </Button>
            </div>

            {/* Filter */}
            <div>
              <select
                value={filterType}
                onChange={(e) => handleFilter(e.target.value)}
                className="w-full p-2 bg-slate-700 border border-slate-600 rounded text-white text-sm"
              >
                <option value="all">All Contexts</option>
                <option value="recent">Recent (7 days)</option>
                <option value="frequent">Frequently Used</option>
                <option value="with_docs">With Documents</option>
                <option value="high_compliance">High Compliance</option>
              </select>
            </div>

            {/* Bulk Actions */}
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowBulkActions(!showBulkActions)}
                className="text-slate-300 border-slate-600 hover:bg-slate-700"
              >
                <Filter className="w-4 h-4 mr-1" />
                Bulk
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleSelectAll}
                className="text-slate-300 border-slate-600 hover:bg-slate-700"
              >
                {selectedContexts.size === contextMemory.length ? 'None' : 'All'}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Bulk Actions Panel */}
      {showBulkActions && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card className="bg-slate-800/50 border-slate-700">
            <CardContent className="pt-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-white font-medium">
                  Bulk Actions ({selectedContexts.size} selected)
                </h3>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowBulkActions(false)}
                  className="text-slate-400 hover:text-white"
                >
                  <X className="w-4 h-4" />
                </Button>
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleBulkDelete}
                  disabled={selectedContexts.size === 0}
                  className="text-red-300 border-red-600 hover:bg-red-900/20"
                >
                  <Trash2 className="w-4 h-4 mr-1" />
                  Delete Selected
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onExportContexts}
                  className="text-slate-300 border-slate-600 hover:bg-slate-700"
                >
                  <Download className="w-4 h-4 mr-1" />
                  Export Selected
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Import/Export Controls */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <h3 className="text-white font-medium">Import/Export</h3>
            <div className="flex gap-2">
              <input
                type="file"
                accept=".json"
                onChange={handleFileImport}
                className="hidden"
                id="import-file"
              />
              <Button
                variant="outline"
                size="sm"
                onClick={() => document.getElementById('import-file')?.click()}
                className="text-slate-300 border-slate-600 hover:bg-slate-700"
              >
                <Upload className="w-4 h-4 mr-1" />
                Import
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={onExportContexts}
                className="text-slate-300 border-slate-600 hover:bg-slate-700"
              >
                <Download className="w-4 h-4 mr-1" />
                Export All
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Danger Zone */}
      <Card className="bg-red-900/20 border-red-700">
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-red-300 font-medium flex items-center gap-2">
                <AlertTriangle className="w-4 h-4" />
                Danger Zone
              </h3>
              <p className="text-red-200 text-sm mt-1">
                These actions cannot be undone
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={onDeleteAllContexts}
              className="text-red-300 border-red-600 hover:bg-red-900/20"
            >
              <Trash2 className="w-4 h-4 mr-1" />
              Delete All Contexts
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
