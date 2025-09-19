import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  TestTube, 
  BarChart3, 
  TrendingUp, 
  Users, 
  Target,
  Play,
  Pause,
  RotateCcw,
  Eye,
  EyeOff,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  Star
} from 'lucide-react'

interface ABTest {
  id: string
  name: string
  description: string
  type: 'headlines' | 'ads' | 'ideas'
  variants: {
    id: string
    name: string
    content: any
    compliance_score: number
    performance_metrics?: {
      views?: number
      clicks?: number
      conversions?: number
      engagement?: number
    }
  }[]
  status: 'draft' | 'running' | 'paused' | 'completed'
  start_date?: string
  end_date?: string
  winner?: string
  created_at: string
}

interface ABTestingInterfaceProps {
  abTests: ABTest[]
  onCreateTest: (test: Omit<ABTest, 'id' | 'created_at'>) => void
  onStartTest: (testId: string) => void
  onPauseTest: (testId: string) => void
  onEndTest: (testId: string) => void
  onDeleteTest: (testId: string) => void
  onViewResults: (testId: string) => void
}

export default function ABTestingInterface({
  abTests,
  onCreateTest,
  onStartTest,
  onPauseTest,
  onEndTest,
  onDeleteTest,
  onViewResults
}: ABTestingInterfaceProps) {
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [selectedTest, setSelectedTest] = useState<string | null>(null)
  const [newTest, setNewTest] = useState({
    name: '',
    description: '',
    type: 'headlines' as 'headlines' | 'ads' | 'ideas',
    variants: [] as any[]
  })

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'running': return 'text-green-400'
      case 'paused': return 'text-yellow-400'
      case 'completed': return 'text-blue-400'
      case 'draft': return 'text-slate-400'
      default: return 'text-slate-400'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'running': return <Play className="w-4 h-4" />
      case 'paused': return <Pause className="w-4 h-4" />
      case 'completed': return <CheckCircle className="w-4 h-4" />
      case 'draft': return <Clock className="w-4 h-4" />
      default: return <Clock className="w-4 h-4" />
    }
  }

  const getTestStats = () => {
    const totalTests = abTests.length
    const runningTests = abTests.filter(test => test.status === 'running').length
    const completedTests = abTests.filter(test => test.status === 'completed').length
    const avgVariants = totalTests > 0 ? Math.round(abTests.reduce((sum, test) => sum + test.variants.length, 0) / totalTests) : 0
    
    return { totalTests, runningTests, completedTests, avgVariants }
  }

  const stats = getTestStats()

  const handleCreateTest = () => {
    if (newTest.name && newTest.description && newTest.variants.length >= 2) {
      onCreateTest({
        ...newTest,
        status: 'draft'
      })
      setNewTest({
        name: '',
        description: '',
        type: 'headlines',
        variants: []
      })
      setShowCreateForm(false)
    }
  }

  const getPerformanceScore = (metrics?: any) => {
    if (!metrics) return 0
    const { views = 0, clicks = 0, conversions = 0, engagement = 0 } = metrics
    const ctr = views > 0 ? (clicks / views) * 100 : 0
    const conversionRate = clicks > 0 ? (conversions / clicks) * 100 : 0
    return Math.round((ctr + conversionRate + engagement) / 3)
  }

  return (
    <div className="space-y-4">
      {/* A/B Testing Statistics */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <TestTube className="w-5 h-5" />
            A/B Testing Dashboard
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowCreateForm(!showCreateForm)}
              className="text-slate-300 border-slate-600 hover:bg-slate-700 ml-auto"
            >
              <TestTube className="w-4 h-4 mr-1" />
              Create Test
            </Button>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="text-center">
              <div className="text-2xl font-bold text-white">{stats.totalTests}</div>
              <div className="text-sm text-slate-400">Total Tests</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-green-400">{stats.runningTests}</div>
              <div className="text-sm text-slate-400">Running</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-blue-400">{stats.completedTests}</div>
              <div className="text-sm text-slate-400">Completed</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-white">{stats.avgVariants}</div>
              <div className="text-sm text-slate-400">Avg Variants</div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Create Test Form */}
      {showCreateForm && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card className="bg-slate-800/50 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">Create A/B Test</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm text-slate-300 mb-2 block">Test Name</label>
                  <input
                    type="text"
                    value={newTest.name}
                    onChange={(e) => setNewTest({ ...newTest, name: e.target.value })}
                    placeholder="e.g., Headline Performance Test"
                    className="w-full p-2 bg-slate-700 border border-slate-600 rounded text-white placeholder-slate-400"
                  />
                </div>
                <div>
                  <label className="text-sm text-slate-300 mb-2 block">Test Type</label>
                  <select
                    value={newTest.type}
                    onChange={(e) => setNewTest({ ...newTest, type: e.target.value as any })}
                    className="w-full p-2 bg-slate-700 border border-slate-600 rounded text-white"
                  >
                    <option value="headlines">Headlines</option>
                    <option value="ads">Social Ads</option>
                    <option value="ideas">Big Ideas</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="text-sm text-slate-300 mb-2 block">Description</label>
                <textarea
                  value={newTest.description}
                  onChange={(e) => setNewTest({ ...newTest, description: e.target.value })}
                  placeholder="Describe what you're testing and your hypothesis..."
                  className="w-full p-2 bg-slate-700 border border-slate-600 rounded text-white placeholder-slate-400"
                  rows={3}
                />
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={handleCreateTest}
                  disabled={!newTest.name || !newTest.description}
                  className="bg-blue-600 hover:bg-blue-700 text-white"
                >
                  Create Test
                </Button>
                <Button
                  variant="outline"
                  onClick={() => setShowCreateForm(false)}
                  className="text-slate-300 border-slate-600 hover:bg-slate-700"
                >
                  Cancel
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* A/B Tests List */}
      <div className="space-y-3">
        {abTests.length === 0 ? (
          <Card className="bg-slate-800/50 border-slate-700">
            <CardContent className="text-center py-8">
              <TestTube className="w-12 h-12 text-slate-500 mx-auto mb-4" />
              <h3 className="text-white font-medium mb-2">No A/B Tests Yet</h3>
              <p className="text-slate-400 text-sm mb-4">
                Create your first A/B test to compare different versions of your content
              </p>
              <Button
                onClick={() => setShowCreateForm(true)}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                <TestTube className="w-4 h-4 mr-2" />
                Create First Test
              </Button>
            </CardContent>
          </Card>
        ) : (
          abTests.map((test) => {
            const isExpanded = selectedTest === test.id
            const winner = test.winner ? test.variants.find(v => v.id === test.winner) : null
            
            return (
              <motion.div
                key={test.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`border rounded-lg transition-all ${
                  isExpanded 
                    ? 'border-blue-500 bg-blue-900/20' 
                    : 'border-slate-700 bg-slate-800/50 hover:border-slate-600'
                }`}
              >
                <div className="p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <h4 className="text-white font-medium">{test.name}</h4>
                        <Badge 
                          variant="outline" 
                          className={`text-xs ${getStatusColor(test.status)} border-current`}
                        >
                          {getStatusIcon(test.status)}
                          <span className="ml-1 capitalize">{test.status}</span>
                        </Badge>
                        {winner && (
                          <Badge variant="secondary" className="text-xs">
                            <Star className="w-3 h-3 mr-1" />
                            Winner: {winner.name}
                          </Badge>
                        )}
                      </div>
                      
                      <p className="text-slate-300 text-sm mb-2 line-clamp-2">
                        {test.description}
                      </p>
                      
                      <div className="flex items-center gap-4 text-xs text-slate-400">
                        <div className="flex items-center gap-1">
                          <Target className="w-3 h-3" />
                          {test.variants.length} variants
                        </div>
                        <div className="flex items-center gap-1">
                          <BarChart3 className="w-3 h-3" />
                          {test.type.replace('_', ' ')}
                        </div>
                        <div className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          Created {new Date(test.created_at).toLocaleDateString()}
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex gap-2 ml-4">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setSelectedTest(isExpanded ? null : test.id)}
                        className="text-slate-300 border-slate-600 hover:bg-slate-700"
                      >
                        {isExpanded ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </Button>
                      {test.status === 'draft' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => onStartTest(test.id)}
                          className="text-green-300 border-green-600 hover:bg-green-900/20"
                        >
                          <Play className="w-4 h-4" />
                        </Button>
                      )}
                      {test.status === 'running' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => onPauseTest(test.id)}
                          className="text-yellow-300 border-yellow-600 hover:bg-yellow-900/20"
                        >
                          <Pause className="w-4 h-4" />
                        </Button>
                      )}
                      {test.status === 'paused' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => onStartTest(test.id)}
                          className="text-green-300 border-green-600 hover:bg-green-900/20"
                        >
                          <Play className="w-4 h-4" />
                        </Button>
                      )}
                      {test.status === 'running' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => onEndTest(test.id)}
                          className="text-blue-300 border-blue-600 hover:bg-blue-900/20"
                        >
                          <CheckCircle className="w-4 h-4" />
                        </Button>
                      )}
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => onViewResults(test.id)}
                        className="text-slate-300 border-slate-600 hover:bg-slate-700"
                      >
                        <BarChart3 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                  
                  {isExpanded && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: 'auto' }}
                      exit={{ opacity: 0, height: 0 }}
                      className="mt-4 space-y-4"
                    >
                      {/* Variants */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {test.variants.map((variant, index) => {
                          const performanceScore = getPerformanceScore(variant.performance_metrics)
                          const isWinner = test.winner === variant.id
                          
                          return (
                            <div
                              key={variant.id}
                              className={`p-3 rounded-lg border ${
                                isWinner 
                                  ? 'border-yellow-500 bg-yellow-900/20' 
                                  : 'border-slate-600 bg-slate-700/50'
                              }`}
                            >
                              <div className="flex items-center justify-between mb-2">
                                <h5 className="text-white font-medium text-sm">
                                  Variant {index + 1}: {variant.name}
                                </h5>
                                {isWinner && (
                                  <Badge variant="secondary" className="text-xs">
                                    <Star className="w-3 h-3 mr-1" />
                                    Winner
                                  </Badge>
                                )}
                              </div>
                              
                              <div className="space-y-2">
                                <div className="flex items-center justify-between text-xs">
                                  <span className="text-slate-400">Compliance:</span>
                                  <span className={`font-medium ${
                                    variant.compliance_score >= 90 ? 'text-green-400' :
                                    variant.compliance_score >= 70 ? 'text-yellow-400' : 'text-red-400'
                                  }`}>
                                    {variant.compliance_score}%
                                  </span>
                                </div>
                                
                                {variant.performance_metrics && (
                                  <>
                                    <div className="flex items-center justify-between text-xs">
                                      <span className="text-slate-400">Performance:</span>
                                      <span className="text-white font-medium">{performanceScore}%</span>
                                    </div>
                                    <div className="grid grid-cols-2 gap-2 text-xs">
                                      <div>
                                        <span className="text-slate-400">Views:</span>
                                        <span className="text-white ml-1">{variant.performance_metrics.views || 0}</span>
                                      </div>
                                      <div>
                                        <span className="text-slate-400">Clicks:</span>
                                        <span className="text-white ml-1">{variant.performance_metrics.clicks || 0}</span>
                                      </div>
                                    </div>
                                  </>
                                )}
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    </motion.div>
                  )}
                </div>
              </motion.div>
            )
          })
        )}
      </div>
    </div>
  )
}
