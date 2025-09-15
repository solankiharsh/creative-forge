import React, { useState, useEffect } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  AlertTriangle, 
  CheckCircle, 
  XCircle, 
  Clock, 
  TrendingUp,
  Shield,
  Bell,
  FileText,
  BarChart3,
  RefreshCw
} from 'lucide-react'

interface ComplianceAlert {
  id: string
  content_id: string
  content_type: string
  alert_type: string
  severity: string
  message: string
  violations: string[]
  timestamp: string
  resolved: boolean
}

interface ComplianceStats {
  total_checks: number
  active_alerts: number
  level_distribution: {
    green: number
    yellow: number
    red: number
    blocked: number
  }
  compliance_rate: number
  last_updated: string
}

interface ComplianceMonitorProps {
  className?: string
}

export default function ComplianceMonitor({ className }: ComplianceMonitorProps) {
  const [alerts, setAlerts] = useState<ComplianceAlert[]>([])
  const [stats, setStats] = useState<ComplianceStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  const fetchAlerts = async () => {
    try {
      const response = await fetch('/api/compliance/alerts')
      if (response.ok) {
        const data = await response.json()
        setAlerts(data)
      }
    } catch (error) {
      console.error('Error fetching alerts:', error)
    }
  }

  const fetchStats = async () => {
    try {
      const response = await fetch('/api/compliance/stats')
      if (response.ok) {
        const data = await response.json()
        setStats(data)
      }
    } catch (error) {
      console.error('Error fetching stats:', error)
    }
  }

  const refreshData = async () => {
    setRefreshing(true)
    await Promise.all([fetchAlerts(), fetchStats()])
    setRefreshing(false)
  }

  const resolveAlert = async (alertId: string) => {
    try {
      const response = await fetch(`/api/compliance/alerts/${alertId}/resolve`, {
        method: 'POST'
      })
      if (response.ok) {
        await fetchAlerts()
      }
    } catch (error) {
      console.error('Error resolving alert:', error)
    }
  }

  useEffect(() => {
    const loadData = async () => {
      setLoading(true)
      await Promise.all([fetchAlerts(), fetchStats()])
      setLoading(false)
    }
    
    loadData()
    
    // Auto-refresh every 30 seconds
    const interval = setInterval(loadData, 30000)
    return () => clearInterval(interval)
  }, [])

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'bg-red-500'
      case 'high': return 'bg-orange-500'
      case 'medium': return 'bg-yellow-500'
      case 'low': return 'bg-blue-500'
      default: return 'bg-gray-500'
    }
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'critical': return <XCircle className="w-4 h-4" />
      case 'high': return <AlertTriangle className="w-4 h-4" />
      case 'medium': return <Clock className="w-4 h-4" />
      case 'low': return <Bell className="w-4 h-4" />
      default: return <Bell className="w-4 h-4" />
    }
  }

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString()
  }

  if (loading) {
    return (
      <Card className={className}>
        <CardContent className="p-6">
          <div className="flex items-center justify-center">
            <RefreshCw className="w-6 h-6 animate-spin mr-2" />
            <span>Loading compliance data...</span>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className={className}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Shield className="w-5 h-5" />
            Compliance Monitor
          </CardTitle>
          <Button
            variant="outline"
            size="sm"
            onClick={refreshData}
            disabled={refreshing}
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue="overview" className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="alerts">Alerts ({alerts.length})</TabsTrigger>
            <TabsTrigger value="stats">Statistics</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-4">
            {stats && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-slate-800 p-4 rounded-lg">
                  <div className="flex items-center gap-2 mb-2">
                    <BarChart3 className="w-4 h-4 text-blue-400" />
                    <span className="text-sm text-slate-300">Total Checks</span>
                  </div>
                  <div className="text-2xl font-bold text-white">{stats.total_checks}</div>
                </div>
                
                <div className="bg-slate-800 p-4 rounded-lg">
                  <div className="flex items-center gap-2 mb-2">
                    <Bell className="w-4 h-4 text-orange-400" />
                    <span className="text-sm text-slate-300">Active Alerts</span>
                  </div>
                  <div className="text-2xl font-bold text-white">{stats.active_alerts}</div>
                </div>
                
                <div className="bg-slate-800 p-4 rounded-lg">
                  <div className="flex items-center gap-2 mb-2">
                    <TrendingUp className="w-4 h-4 text-green-400" />
                    <span className="text-sm text-slate-300">Compliance Rate</span>
                  </div>
                  <div className="text-2xl font-bold text-white">{stats.compliance_rate.toFixed(1)}%</div>
                </div>
                
                <div className="bg-slate-800 p-4 rounded-lg">
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle className="w-4 h-4 text-green-400" />
                    <span className="text-sm text-slate-300">Green Level</span>
                  </div>
                  <div className="text-2xl font-bold text-white">{stats.level_distribution.green}</div>
                </div>
              </div>
            )}

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-green-400">{stats?.level_distribution.green || 0}</div>
                <div className="text-sm text-slate-400">Green</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-yellow-400">{stats?.level_distribution.yellow || 0}</div>
                <div className="text-sm text-slate-400">Yellow</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-red-400">{stats?.level_distribution.red || 0}</div>
                <div className="text-sm text-slate-400">Red</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-red-600">{stats?.level_distribution.blocked || 0}</div>
                <div className="text-sm text-slate-400">Blocked</div>
              </div>
            </div>
          </TabsContent>

          <TabsContent value="alerts" className="space-y-4">
            {alerts.length === 0 ? (
              <div className="text-center py-8">
                <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-white mb-2">No Active Alerts</h3>
                <p className="text-slate-400">All content is compliant!</p>
              </div>
            ) : (
              <div className="space-y-3">
                {alerts.map((alert) => (
                  <motion.div
                    key={alert.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="bg-slate-800 border border-slate-700 rounded-lg p-4"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className={`p-2 rounded-full ${getSeverityColor(alert.severity)}`}>
                          {getSeverityIcon(alert.severity)}
                        </div>
                        <div>
                          <div className="flex items-center gap-2 mb-1">
                            <Badge variant="outline" className="text-xs">
                              {alert.content_type}
                            </Badge>
                            <Badge 
                              variant="outline" 
                              className={`text-xs ${
                                alert.severity === 'critical' ? 'border-red-500 text-red-400' :
                                alert.severity === 'high' ? 'border-orange-500 text-orange-400' :
                                alert.severity === 'medium' ? 'border-yellow-500 text-yellow-400' :
                                'border-blue-500 text-blue-400'
                              }`}
                            >
                              {alert.severity}
                            </Badge>
                          </div>
                          <h4 className="font-semibold text-white">{alert.message}</h4>
                        </div>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => resolveAlert(alert.id)}
                      >
                        Resolve
                      </Button>
                    </div>
                    
                    <div className="text-sm text-slate-400 mb-2">
                      Content ID: {alert.content_id} • {formatTimestamp(alert.timestamp)}
                    </div>
                    
                    {alert.violations.length > 0 && (
                      <div className="bg-slate-900 rounded p-3">
                        <div className="text-sm font-medium text-slate-300 mb-2">Violations:</div>
                        <ul className="space-y-1">
                          {alert.violations.map((violation, index) => (
                            <li key={index} className="text-sm text-slate-400 flex items-start gap-2">
                              <span className="text-red-400 mt-1">•</span>
                              {violation}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </motion.div>
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="stats" className="space-y-4">
            {stats && (
              <div className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <Card className="bg-slate-800 border-slate-700">
                    <CardHeader>
                      <CardTitle className="text-lg">Compliance Distribution</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3">
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Green (90-100%)</span>
                          <span className="text-green-400 font-semibold">{stats.level_distribution.green}</span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Yellow (70-89%)</span>
                          <span className="text-yellow-400 font-semibold">{stats.level_distribution.yellow}</span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Red (0-69%)</span>
                          <span className="text-red-400 font-semibold">{stats.level_distribution.red}</span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Blocked</span>
                          <span className="text-red-600 font-semibold">{stats.level_distribution.blocked}</span>
                        </div>
                      </div>
                    </CardContent>
                  </Card>

                  <Card className="bg-slate-800 border-slate-700">
                    <CardHeader>
                      <CardTitle className="text-lg">Performance Metrics</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3">
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Total Checks</span>
                          <span className="text-white font-semibold">{stats.total_checks}</span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Active Alerts</span>
                          <span className="text-orange-400 font-semibold">{stats.active_alerts}</span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Compliance Rate</span>
                          <span className="text-green-400 font-semibold">{stats.compliance_rate.toFixed(1)}%</span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-slate-300">Last Updated</span>
                          <span className="text-slate-400 text-sm">{formatTimestamp(stats.last_updated)}</span>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              </div>
            )}
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  )
}
