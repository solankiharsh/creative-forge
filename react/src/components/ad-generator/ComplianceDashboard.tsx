import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  ComplianceStatusIndicator,
  ComplianceScoringDisplay,
  ViolationWarnings,
  ComplianceSuggestionsPanel
} from './index'
import { 
  BarChart3, 
  AlertTriangle, 
  Lightbulb, 
  Shield,
  TrendingUp,
  Download,
  RefreshCw,
  Settings,
  Eye,
  EyeOff
} from 'lucide-react'

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface ComplianceDashboardProps {
  complianceResults: Record<string, ComplianceResult>
  onRegenerate?: () => void
  onExportReport?: () => void
  onApplySuggestion?: (suggestion: string, targetKey: string) => void
  onRegenerateWithSuggestions?: (suggestions: string[]) => void
  className?: string
}

export default function ComplianceDashboard({
  complianceResults,
  onRegenerate,
  onExportReport,
  onApplySuggestion,
  onRegenerateWithSuggestions,
  className = ''
}: ComplianceDashboardProps) {
  const [activeTab, setActiveTab] = useState('overview')
  const [showDetails, setShowDetails] = useState(true)

  const getOverallCompliance = () => {
    const results = Object.values(complianceResults)
    const total = results.length
    const compliant = results.filter(r => r.is_compliant).length
    const averageScore = results.reduce((sum, r) => sum + r.score, 0) / total || 0
    const violations = results.reduce((sum, r) => sum + r.violations.length, 0)
    
    return { total, compliant, averageScore, violations }
  }

  const getComplianceTrend = () => {
    // This would typically come from historical data
    // For now, we'll simulate a trend
    const current = getOverallCompliance().averageScore
    return {
      current,
      previous: current - Math.random() * 10, // Simulated previous score
      trend: current > (current - 5) ? 'up' : 'down'
    }
  }

  const overallStats = getOverallCompliance()
  const trend = getComplianceTrend()

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <Shield className="w-6 h-6 text-blue-400" />
            Compliance Dashboard
          </h2>
          <p className="text-slate-400 mt-1">
            Monitor and manage trading platform compliance across all generated content
          </p>
        </div>
        
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowDetails(!showDetails)}
            className="text-slate-300 border-slate-600 hover:bg-slate-700"
          >
            {showDetails ? <EyeOff className="w-4 h-4 mr-1" /> : <Eye className="w-4 h-4 mr-1" />}
            {showDetails ? 'Hide Details' : 'Show Details'}
          </Button>
          
          <Button
            variant="outline"
            size="sm"
            onClick={onExportReport}
            className="text-slate-300 border-slate-600 hover:bg-slate-700"
          >
            <Download className="w-4 h-4 mr-1" />
            Export Report
          </Button>
          
          <Button
            size="sm"
            onClick={onRegenerate}
            className="bg-blue-600 hover:bg-blue-700"
          >
            <RefreshCw className="w-4 h-4 mr-1" />
            Regenerate All
          </Button>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-slate-800/50 border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 text-sm">Overall Score</p>
                <p className="text-2xl font-bold text-white">
                  {Math.round(overallStats.averageScore)}%
                </p>
              </div>
              <div className={`p-2 rounded-lg ${
                trend.trend === 'up' ? 'bg-green-500/10' : 'bg-red-500/10'
              }`}>
                <TrendingUp className={`w-5 h-5 ${
                  trend.trend === 'up' ? 'text-green-500' : 'text-red-500'
                }`} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/50 border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 text-sm">Compliant Items</p>
                <p className="text-2xl font-bold text-green-400">
                  {overallStats.compliant}/{overallStats.total}
                </p>
              </div>
              <div className="p-2 rounded-lg bg-green-500/10">
                <Shield className="w-5 h-5 text-green-500" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/50 border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 text-sm">Violations</p>
                <p className="text-2xl font-bold text-red-400">
                  {overallStats.violations}
                </p>
              </div>
              <div className="p-2 rounded-lg bg-red-500/10">
                <AlertTriangle className="w-5 h-5 text-red-500" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/50 border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 text-sm">Success Rate</p>
                <p className="text-2xl font-bold text-blue-400">
                  {Math.round((overallStats.compliant / overallStats.total) * 100)}%
                </p>
              </div>
              <div className="p-2 rounded-lg bg-blue-500/10">
                <BarChart3 className="w-5 h-5 text-blue-500" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Dashboard Content */}
      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
        <TabsList className="grid w-full grid-cols-4 bg-slate-800 border border-slate-700">
          <TabsTrigger value="overview" className="data-[state=active]:bg-slate-700">
            <BarChart3 className="w-4 h-4 mr-2" />
            Overview
          </TabsTrigger>
          <TabsTrigger value="violations" className="data-[state=active]:bg-slate-700">
            <AlertTriangle className="w-4 h-4 mr-2" />
            Violations
          </TabsTrigger>
          <TabsTrigger value="suggestions" className="data-[state=active]:bg-slate-700">
            <Lightbulb className="w-4 h-4 mr-2" />
            Suggestions
          </TabsTrigger>
          <TabsTrigger value="details" className="data-[state=active]:bg-slate-700">
            <Settings className="w-4 h-4 mr-2" />
            Details
          </TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <ComplianceScoringDisplay
            complianceResults={complianceResults}
            title="Compliance Overview"
            showBreakdown={showDetails}
            showTrends={true}
          />
        </TabsContent>

        <TabsContent value="violations" className="space-y-4">
          <ViolationWarnings
            complianceResults={complianceResults}
            title="Compliance Violations"
            showSuggestions={true}
            onFixViolation={onApplySuggestion}
          />
        </TabsContent>

        <TabsContent value="suggestions" className="space-y-4">
          <ComplianceSuggestionsPanel
            complianceResults={complianceResults}
            onApplySuggestion={onApplySuggestion}
            onRegenerateWithSuggestions={onRegenerateWithSuggestions}
          />
        </TabsContent>

        <TabsContent value="details" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <ComplianceScoringDisplay
              complianceResults={complianceResults}
              title="Detailed Scoring"
              showBreakdown={true}
              showTrends={false}
            />
            
            <Card className="bg-slate-800/50 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <Settings className="w-5 h-5" />
                  Compliance Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">
                    Compliance Threshold
                  </label>
                  <div className="flex items-center gap-2">
                    <input
                      type="range"
                      min="70"
                      max="100"
                      defaultValue="90"
                      className="flex-1"
                    />
                    <span className="text-sm text-slate-400">90%</span>
                  </div>
                </div>
                
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">
                    Auto-fix Violations
                  </label>
                  <div className="flex items-center gap-2">
                    <input type="checkbox" className="rounded" />
                    <span className="text-sm text-slate-400">
                      Automatically apply high-priority suggestions
                    </span>
                  </div>
                </div>
                
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">
                    Real-time Monitoring
                  </label>
                  <div className="flex items-center gap-2">
                    <input type="checkbox" className="rounded" defaultChecked />
                    <span className="text-sm text-slate-400">
                      Monitor compliance during generation
                    </span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}
