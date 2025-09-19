import React, { useState } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import { 
  AlertTriangle, 
  XCircle, 
  Shield, 
  ChevronDown, 
  ChevronRight,
  Info,
  ExternalLink,
  Copy,
  CheckCircle
} from 'lucide-react'

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface ViolationWarningsProps {
  complianceResults: Record<string, ComplianceResult>
  title?: string
  showSuggestions?: boolean
  onFixViolation?: (key: string, violation: string) => void
  className?: string
}

export default function ViolationWarnings({
  complianceResults,
  title = "Compliance Violations",
  showSuggestions = true,
  onFixViolation,
  className = ''
}: ViolationWarningsProps) {
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set())
  const [copiedText, setCopiedText] = useState<string | null>(null)

  const getViolationSeverity = (level: string) => {
    switch (level) {
      case 'blocked':
        return {
          icon: Shield,
          color: 'text-red-700',
          bgColor: 'bg-red-700/10',
          borderColor: 'border-red-700/30',
          severity: 'Critical'
        }
      case 'red':
        return {
          icon: XCircle,
          color: 'text-red-500',
          bgColor: 'bg-red-500/10',
          borderColor: 'border-red-500/30',
          severity: 'High'
        }
      case 'yellow':
        return {
          icon: AlertTriangle,
          color: 'text-yellow-500',
          bgColor: 'bg-yellow-500/10',
          borderColor: 'border-yellow-500/30',
          severity: 'Medium'
        }
      default:
        return {
          icon: Info,
          color: 'text-blue-500',
          bgColor: 'bg-blue-500/10',
          borderColor: 'border-blue-500/30',
          severity: 'Low'
        }
    }
  }

  const copyToClipboard = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedText(text)
      setTimeout(() => setCopiedText(null), 2000)
    } catch (error) {
      console.error('Failed to copy:', error)
    }
  }

  const toggleExpanded = (key: string) => {
    const newExpanded = new Set(expandedItems)
    if (newExpanded.has(key)) {
      newExpanded.delete(key)
    } else {
      newExpanded.add(key)
    }
    setExpandedItems(newExpanded)
  }

  const getViolationType = (violation: string) => {
    if (violation.toLowerCase().includes('guaranteed') || violation.toLowerCase().includes('guarantee')) {
      return 'Financial Promise'
    }
    if (violation.toLowerCase().includes('risk-free') || violation.toLowerCase().includes('safe')) {
      return 'Risk Misrepresentation'
    }
    if (violation.toLowerCase().includes('get rich') || violation.toLowerCase().includes('quick money')) {
      return 'Get Rich Quick'
    }
    if (violation.toLowerCase().includes('insider') || violation.toLowerCase().includes('secret')) {
      return 'Misleading Claims'
    }
    if (violation.toLowerCase().includes('miss out') || violation.toLowerCase().includes('limited time')) {
      return 'Emotional Manipulation'
    }
    return 'Compliance Issue'
  }

  const getViolationTypeColor = (type: string) => {
    switch (type) {
      case 'Financial Promise':
        return 'bg-red-600'
      case 'Risk Misrepresentation':
        return 'bg-orange-600'
      case 'Get Rich Quick':
        return 'bg-red-700'
      case 'Misleading Claims':
        return 'bg-purple-600'
      case 'Emotional Manipulation':
        return 'bg-pink-600'
      default:
        return 'bg-gray-600'
    }
  }

  const violations = Object.entries(complianceResults)
    .filter(([_, result]) => result.violations.length > 0)
    .flatMap(([key, result]) => 
      result.violations.map(violation => ({
        key,
        violation,
        result,
        type: getViolationType(violation)
      }))
    )

  const violationsByType = violations.reduce((acc, v) => {
    if (!acc[v.type]) acc[v.type] = []
    acc[v.type].push(v)
    return acc
  }, {} as Record<string, typeof violations>)

  if (violations.length === 0) {
    return (
      <Card className={`bg-slate-800/50 border-slate-700 ${className}`}>
        <CardContent className="p-6 text-center">
          <CheckCircle className="w-12 h-12 text-green-500 mx-auto mb-3" />
          <h3 className="text-lg font-medium text-white mb-2">No Violations Found</h3>
          <p className="text-slate-400">All content is compliant with trading platform regulations.</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className={`bg-slate-800/50 border-slate-700 ${className}`}>
      <CardHeader>
        <CardTitle className="text-white flex items-center gap-2">
          <AlertTriangle className="w-5 h-5 text-yellow-500" />
          {title}
          <Badge variant="destructive" className="ml-2">
            {violations.length} violation{violations.length !== 1 ? 's' : ''}
          </Badge>
        </CardTitle>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Summary by Type */}
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-2">
          {Object.entries(violationsByType).map(([type, typeViolations]) => (
            <div
              key={type}
              className={`p-2 rounded text-xs text-white text-center ${getViolationTypeColor(type)}`}
            >
              {type}: {typeViolations.length}
            </div>
          ))}
        </div>

        {/* Violations List */}
        <div className="space-y-3">
          {Object.entries(violationsByType).map(([type, typeViolations]) => (
            <Collapsible key={type}>
              <CollapsibleTrigger asChild>
                <Button
                  variant="ghost"
                  className="w-full justify-between p-3 bg-slate-700/30 hover:bg-slate-700/50"
                  onClick={() => toggleExpanded(type)}
                >
                  <div className="flex items-center gap-2">
                    <Badge className={`${getViolationTypeColor(type)} text-white`}>
                      {type}
                    </Badge>
                    <span className="text-slate-300">
                      {typeViolations.length} violation{typeViolations.length !== 1 ? 's' : ''}
                    </span>
                  </div>
                  {expandedItems.has(type) ? (
                    <ChevronDown className="w-4 h-4" />
                  ) : (
                    <ChevronRight className="w-4 h-4" />
                  )}
                </Button>
              </CollapsibleTrigger>
              
              <CollapsibleContent>
                <div className="space-y-2 mt-2">
                  {typeViolations.map((v, index) => {
                    const severity = getViolationSeverity(v.result.level)
                    const SeverityIcon = severity.icon
                    const isExpanded = expandedItems.has(`${type}-${index}`)
                    
                    return (
                      <motion.div
                        key={`${v.key}-${index}`}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className={`p-3 rounded-lg border ${severity.bgColor} ${severity.borderColor}`}
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <SeverityIcon className={`w-4 h-4 ${severity.color}`} />
                            <span className="text-sm font-medium text-slate-300">
                              {v.key.replace(/_/g, ' ')}
                            </span>
                            <Badge variant="outline" className="text-xs">
                              {severity.severity}
                            </Badge>
                          </div>
                          <div className="flex items-center gap-1">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => copyToClipboard(v.violation)}
                              className="p-1 text-slate-400 hover:text-white"
                            >
                              {copiedText === v.violation ? (
                                <CheckCircle className="w-3 h-3 text-green-500" />
                              ) : (
                                <Copy className="w-3 h-3" />
                              )}
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => toggleExpanded(`${type}-${index}`)}
                              className="p-1 text-slate-400 hover:text-white"
                            >
                              {isExpanded ? (
                                <ChevronDown className="w-3 h-3" />
                              ) : (
                                <ChevronRight className="w-3 h-3" />
                              )}
                            </Button>
                          </div>
                        </div>
                        
                        <p className="text-slate-200 text-sm mb-2">
                          {v.violation}
                        </p>
                        
                        <AnimatePresence>
                          {isExpanded && (
                            <motion.div
                              initial={{ opacity: 0, height: 0 }}
                              animate={{ opacity: 1, height: 'auto' }}
                              exit={{ opacity: 0, height: 0 }}
                              className="space-y-2"
                            >
                              <div className="p-2 bg-slate-800/50 rounded border border-slate-600">
                                <h5 className="text-xs font-medium text-slate-300 mb-1">Impact:</h5>
                                <p className="text-xs text-slate-400">
                                  This violation may result in regulatory penalties or platform restrictions.
                                </p>
                              </div>
                              
                              {showSuggestions && v.result.suggestions.length > 0 && (
                                <div className="p-2 bg-blue-900/20 rounded border border-blue-700/30">
                                  <h5 className="text-xs font-medium text-blue-300 mb-1">Suggestions:</h5>
                                  <ul className="text-xs text-blue-200 space-y-1">
                                    {v.result.suggestions.slice(0, 2).map((suggestion, i) => (
                                      <li key={i}>• {suggestion}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              
                              {onFixViolation && (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  onClick={() => onFixViolation(v.key, v.violation)}
                                  className="text-blue-400 border-blue-400 hover:bg-blue-900/30"
                                >
                                  <ExternalLink className="w-3 h-3 mr-1" />
                                  Fix This Issue
                                </Button>
                              )}
                            </motion.div>
                          )}
                        </AnimatePresence>
                      </motion.div>
                    )
                  })}
                </div>
              </CollapsibleContent>
            </Collapsible>
          ))}
        </div>

        {/* Action Buttons */}
        <div className="flex gap-2 pt-4 border-t border-slate-600">
          <Button
            variant="outline"
            size="sm"
            className="flex-1 text-slate-300 border-slate-600 hover:bg-slate-700"
          >
            Export Violations Report
          </Button>
          <Button
            size="sm"
            className="flex-1 bg-red-600 hover:bg-red-700"
          >
            Fix All Issues
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
