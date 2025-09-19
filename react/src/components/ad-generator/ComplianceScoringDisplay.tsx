import React from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { 
  BarChart3, 
  TrendingUp, 
  TrendingDown, 
  Target,
  Shield,
  AlertTriangle,
  CheckCircle,
  XCircle
} from 'lucide-react'

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface ComplianceScoringDisplayProps {
  complianceResults: Record<string, ComplianceResult>
  title?: string
  showBreakdown?: boolean
  showTrends?: boolean
  previousResults?: Record<string, ComplianceResult>
  className?: string
}

export default function ComplianceScoringDisplay({
  complianceResults,
  title = "Compliance Overview",
  showBreakdown = true,
  showTrends = false,
  previousResults,
  className = ''
}: ComplianceScoringDisplayProps) {
  
  const getOverallStats = () => {
    const results = Object.values(complianceResults)
    const total = results.length
    const compliant = results.filter(r => r.is_compliant).length
    const averageScore = results.reduce((sum, r) => sum + r.score, 0) / total || 0
    const violations = results.reduce((sum, r) => sum + r.violations.length, 0)
    
    // Count by level
    const levelCounts = {
      green: results.filter(r => r.level === 'green').length,
      yellow: results.filter(r => r.level === 'yellow').length,
      red: results.filter(r => r.level === 'red').length,
      blocked: results.filter(r => r.level === 'blocked').length
    }

    return { total, compliant, averageScore, violations, levelCounts }
  }

  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-500'
    if (score >= 70) return 'text-yellow-500'
    if (score >= 50) return 'text-orange-500'
    return 'text-red-500'
  }

  const getScoreBarColor = (score: number) => {
    if (score >= 90) return 'bg-green-500'
    if (score >= 70) return 'bg-yellow-500'
    if (score >= 50) return 'bg-orange-500'
    return 'bg-red-500'
  }

  const getTrendIcon = (current: number, previous?: number) => {
    if (!previous) return null
    
    if (current > previous) {
      return <TrendingUp className="w-4 h-4 text-green-500" />
    } else if (current < previous) {
      return <TrendingDown className="w-4 h-4 text-red-500" />
    }
    return null
  }

  const stats = getOverallStats()
  const previousStats = previousResults ? getOverallStats() : null

  return (
    <Card className={`bg-slate-800/50 border-slate-700 ${className}`}>
      <CardHeader>
        <CardTitle className="text-white flex items-center gap-2">
          <BarChart3 className="w-5 h-5" />
          {title}
        </CardTitle>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {/* Overall Score */}
        <div className="text-center">
          <div className="relative inline-block">
            <div className="text-4xl font-bold text-white mb-2">
              {Math.round(stats.averageScore)}%
            </div>
            {showTrends && previousStats && (
              <div className="absolute -top-2 -right-2">
                {getTrendIcon(stats.averageScore, previousStats.averageScore)}
              </div>
            )}
          </div>
          <div className="w-full max-w-xs mx-auto">
            <Progress 
              value={stats.averageScore} 
              className="h-3"
            />
          </div>
          <p className="text-slate-400 text-sm mt-2">
            Average Compliance Score
          </p>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="text-center p-3 bg-slate-700/30 rounded-lg">
            <div className="text-2xl font-bold text-white">{stats.total}</div>
            <div className="text-xs text-slate-400">Total Items</div>
          </div>
          <div className="text-center p-3 bg-slate-700/30 rounded-lg">
            <div className="text-2xl font-bold text-green-400">{stats.compliant}</div>
            <div className="text-xs text-slate-400">Compliant</div>
          </div>
          <div className="text-center p-3 bg-slate-700/30 rounded-lg">
            <div className="text-2xl font-bold text-red-400">{stats.violations}</div>
            <div className="text-xs text-slate-400">Violations</div>
          </div>
          <div className="text-center p-3 bg-slate-700/30 rounded-lg">
            <div className="text-2xl font-bold text-blue-400">
              {Math.round((stats.compliant / stats.total) * 100)}%
            </div>
            <div className="text-xs text-slate-400">Success Rate</div>
          </div>
        </div>

        {/* Compliance Level Breakdown */}
        <div className="space-y-3">
          <h4 className="text-sm font-medium text-slate-300">Compliance Levels</h4>
          <div className="space-y-2">
            <div className="flex items-center justify-between p-2 bg-green-900/20 border border-green-700/30 rounded">
              <div className="flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-green-500" />
                <span className="text-sm text-green-300">Compliant</span>
              </div>
              <Badge variant="default" className="bg-green-600">
                {stats.levelCounts.green}
              </Badge>
            </div>
            
            <div className="flex items-center justify-between p-2 bg-yellow-900/20 border border-yellow-700/30 rounded">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-yellow-500" />
                <span className="text-sm text-yellow-300">Needs Review</span>
              </div>
              <Badge variant="secondary" className="bg-yellow-600">
                {stats.levelCounts.yellow}
              </Badge>
            </div>
            
            <div className="flex items-center justify-between p-2 bg-red-900/20 border border-red-700/30 rounded">
              <div className="flex items-center gap-2">
                <XCircle className="w-4 h-4 text-red-500" />
                <span className="text-sm text-red-300">Non-Compliant</span>
              </div>
              <Badge variant="destructive">
                {stats.levelCounts.red}
              </Badge>
            </div>
            
            {stats.levelCounts.blocked > 0 && (
              <div className="flex items-center justify-between p-2 bg-red-900/20 border border-red-700/30 rounded">
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4 text-red-700" />
                  <span className="text-sm text-red-300">Blocked</span>
                </div>
                <Badge variant="destructive" className="bg-red-800">
                  {stats.levelCounts.blocked}
                </Badge>
              </div>
            )}
          </div>
        </div>

        {/* Individual Item Breakdown */}
        {showBreakdown && (
          <div className="space-y-3">
            <h4 className="text-sm font-medium text-slate-300">Item Breakdown</h4>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {Object.entries(complianceResults).map(([key, result]) => (
                <motion.div
                  key={key}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex items-center justify-between p-2 bg-slate-700/30 rounded border border-slate-600"
                >
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${
                      result.level === 'green' ? 'bg-green-500' :
                      result.level === 'yellow' ? 'bg-yellow-500' :
                      result.level === 'red' ? 'bg-red-500' : 'bg-red-700'
                    }`} />
                    <span className="text-sm text-slate-300 capitalize">
                      {key.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`text-sm font-medium ${getScoreColor(result.score)}`}>
                      {result.score}%
                    </span>
                    {result.violations.length > 0 && (
                      <Badge variant="destructive" className="text-xs">
                        {result.violations.length}
                      </Badge>
                    )}
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        )}

        {/* Recommendations */}
        {stats.violations > 0 && (
          <div className="p-3 bg-yellow-900/20 border border-yellow-700/30 rounded-lg">
            <h4 className="text-sm font-medium text-yellow-300 mb-2 flex items-center gap-1">
              <Target className="w-4 h-4" />
              Recommendations
            </h4>
            <ul className="text-xs text-yellow-200 space-y-1">
              <li>• Review {stats.violations} violation{stats.violations !== 1 ? 's' : ''} found</li>
              <li>• Focus on improving {stats.levelCounts.yellow + stats.levelCounts.red} item{stats.levelCounts.yellow + stats.levelCounts.red !== 1 ? 's' : ''} with low scores</li>
              <li>• Consider using compliance suggestions for improvement</li>
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
