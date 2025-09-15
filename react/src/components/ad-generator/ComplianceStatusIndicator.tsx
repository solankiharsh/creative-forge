import React from 'react'
import { motion } from 'motion/react'
import { Badge } from '@/components/ui/badge'
import { 
  CheckCircle, 
  AlertTriangle, 
  XCircle, 
  Shield,
  TrendingUp,
  TrendingDown,
  Minus
} from 'lucide-react'

interface ComplianceResult {
  level: 'green' | 'yellow' | 'red' | 'blocked'
  score: number
  violations: string[]
  suggestions: string[]
  is_compliant: boolean
}

interface ComplianceStatusIndicatorProps {
  compliance: ComplianceResult
  size?: 'sm' | 'md' | 'lg'
  showScore?: boolean
  showTrend?: boolean
  previousScore?: number
  className?: string
}

export default function ComplianceStatusIndicator({
  compliance,
  size = 'md',
  showScore = true,
  showTrend = false,
  previousScore,
  className = ''
}: ComplianceStatusIndicatorProps) {
  const getStatusConfig = (level: string) => {
    switch (level) {
      case 'green':
        return {
          icon: CheckCircle,
          color: 'text-green-500',
          bgColor: 'bg-green-500/10',
          borderColor: 'border-green-500/30',
          badgeVariant: 'default' as const,
          label: 'Compliant'
        }
      case 'yellow':
        return {
          icon: AlertTriangle,
          color: 'text-yellow-500',
          bgColor: 'bg-yellow-500/10',
          borderColor: 'border-yellow-500/30',
          badgeVariant: 'secondary' as const,
          label: 'Needs Review'
        }
      case 'red':
        return {
          icon: XCircle,
          color: 'text-red-500',
          bgColor: 'bg-red-500/10',
          borderColor: 'border-red-500/30',
          badgeVariant: 'destructive' as const,
          label: 'Non-Compliant'
        }
      case 'blocked':
        return {
          icon: Shield,
          color: 'text-red-700',
          bgColor: 'bg-red-700/10',
          borderColor: 'border-red-700/30',
          badgeVariant: 'destructive' as const,
          label: 'Blocked'
        }
      default:
        return {
          icon: Minus,
          color: 'text-gray-500',
          bgColor: 'bg-gray-500/10',
          borderColor: 'border-gray-500/30',
          badgeVariant: 'outline' as const,
          label: 'Unknown'
        }
    }
  }

  const getSizeClasses = (size: string) => {
    switch (size) {
      case 'sm':
        return {
          container: 'p-2',
          icon: 'w-3 h-3',
          text: 'text-xs',
          score: 'text-xs'
        }
      case 'lg':
        return {
          container: 'p-4',
          icon: 'w-6 h-6',
          text: 'text-base',
          score: 'text-lg'
        }
      default: // md
        return {
          container: 'p-3',
          icon: 'w-4 h-4',
          text: 'text-sm',
          score: 'text-sm'
        }
    }
  }

  const getTrendIcon = (current: number, previous?: number) => {
    if (!previous) return null
    
    if (current > previous) {
      return <TrendingUp className="w-3 h-3 text-green-500" />
    } else if (current < previous) {
      return <TrendingDown className="w-3 h-3 text-red-500" />
    }
    return <Minus className="w-3 h-3 text-gray-500" />
  }

  const config = getStatusConfig(compliance.level)
  const sizeClasses = getSizeClasses(size)
  const Icon = config.icon

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`inline-flex items-center gap-2 ${config.bgColor} ${config.borderColor} border rounded-lg ${sizeClasses.container} ${className}`}
    >
      <Icon className={`${config.icon} ${config.color}`} />
      
      <div className="flex items-center gap-2">
        <Badge variant={config.badgeVariant} className={`${sizeClasses.text} font-medium`}>
          {config.label}
        </Badge>
        
        {showScore && (
          <div className="flex items-center gap-1">
            <span className={`${config.color} ${sizeClasses.score} font-bold`}>
              {compliance.score}%
            </span>
            {showTrend && getTrendIcon(compliance.score, previousScore)}
          </div>
        )}
      </div>

      {compliance.violations.length > 0 && (
        <div className="ml-2">
          <Badge variant="destructive" className="text-xs">
            {compliance.violations.length} issue{compliance.violations.length !== 1 ? 's' : ''}
          </Badge>
        </div>
      )}
    </motion.div>
  )
}

// Compact version for inline use
export function ComplianceStatusCompact({ 
  compliance, 
  className = '' 
}: { 
  compliance: ComplianceResult
  className?: string 
}) {
  const config = getStatusConfig(compliance.level)
  const Icon = config.icon

  return (
    <div className={`inline-flex items-center gap-1 ${className}`}>
      <Icon className={`w-3 h-3 ${config.color}`} />
      <span className={`text-xs font-medium ${config.color}`}>
        {compliance.score}%
      </span>
    </div>
  )
}

// Helper function for external use
export function getStatusConfig(level: string) {
  switch (level) {
    case 'green':
      return {
        icon: CheckCircle,
        color: 'text-green-500',
        bgColor: 'bg-green-500/10',
        borderColor: 'border-green-500/30',
        badgeVariant: 'default' as const,
        label: 'Compliant'
      }
    case 'yellow':
      return {
        icon: AlertTriangle,
        color: 'text-yellow-500',
        bgColor: 'bg-yellow-500/10',
        borderColor: 'border-yellow-500/30',
        badgeVariant: 'secondary' as const,
        label: 'Needs Review'
      }
    case 'red':
      return {
        icon: XCircle,
        color: 'text-red-500',
        bgColor: 'bg-red-500/10',
        borderColor: 'border-red-500/30',
        badgeVariant: 'destructive' as const,
        label: 'Non-Compliant'
      }
    case 'blocked':
      return {
        icon: Shield,
        color: 'text-red-700',
        bgColor: 'bg-red-700/10',
        borderColor: 'border-red-700/30',
        badgeVariant: 'destructive' as const,
        label: 'Blocked'
      }
    default:
      return {
        icon: Minus,
        color: 'text-gray-500',
        bgColor: 'bg-gray-500/10',
        borderColor: 'border-gray-500/30',
        badgeVariant: 'outline' as const,
        label: 'Unknown'
      }
  }
}
