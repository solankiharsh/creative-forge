import React, { useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { 
  Command, 
  Plus, 
  RotateCcw, 
  Download, 
  Settings, 
  Eye,
  FileText,
  Image,
  Brain,
  Database,
  TestTube,
  Shield
} from 'lucide-react'

interface KeyboardShortcutsProps {
  onGenerate: () => void
  onRegenerate: (type: string) => void
  onExport: () => void
  onOpenSettings: () => void
  onTogglePreview: () => void
  onSwitchTab: (tab: string) => void
  isGenerating: boolean
  className?: string
}

interface Shortcut {
  key: string
  description: string
  icon: React.ReactNode
  category: string
  action: () => void
}

export default function KeyboardShortcuts({
  onGenerate,
  onRegenerate,
  onExport,
  onOpenSettings,
  onTogglePreview,
  onSwitchTab,
  isGenerating,
  className
}: KeyboardShortcutsProps) {
  
  const shortcuts: Shortcut[] = [
    // Generation shortcuts
    {
      key: 'Ctrl+Enter',
      description: 'Generate content',
      icon: <Plus className="w-4 h-4" />,
      category: 'Generation',
      action: onGenerate
    },
    {
      key: 'Ctrl+R',
      description: 'Regenerate headlines',
      icon: <RotateCcw className="w-4 h-4" />,
      category: 'Generation',
      action: () => onRegenerate('headlines')
    },
    {
      key: 'Ctrl+Shift+R',
      description: 'Regenerate social ads',
      icon: <RotateCcw className="w-4 h-4" />,
      category: 'Generation',
      action: () => onRegenerate('ads')
    },
    {
      key: 'Ctrl+Alt+R',
      description: 'Regenerate big ideas',
      icon: <RotateCcw className="w-4 h-4" />,
      category: 'Generation',
      action: () => onRegenerate('ideas')
    },
    
    // Navigation shortcuts
    {
      key: 'Ctrl+1',
      description: 'Switch to Generate tab',
      icon: <FileText className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('generate')
    },
    {
      key: 'Ctrl+2',
      description: 'Switch to Visual Ads tab',
      icon: <Image className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('visual')
    },
    {
      key: 'Ctrl+3',
      description: 'Switch to Context tab',
      icon: <Brain className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('context')
    },
    {
      key: 'Ctrl+4',
      description: 'Switch to Memory tab',
      icon: <Database className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('memory')
    },
    {
      key: 'Ctrl+5',
      description: 'Switch to A/B Testing tab',
      icon: <TestTube className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('testing')
    },
    {
      key: 'Ctrl+6',
      description: 'Switch to Compliance tab',
      icon: <Shield className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('compliance')
    },
    {
      key: 'Ctrl+7',
      description: 'Switch to Settings tab',
      icon: <Settings className="w-4 h-4" />,
      category: 'Navigation',
      action: () => onSwitchTab('settings')
    },
    
    // Utility shortcuts
    {
      key: 'Ctrl+E',
      description: 'Export content',
      icon: <Download className="w-4 h-4" />,
      category: 'Utility',
      action: onExport
    },
    {
      key: 'Ctrl+P',
      description: 'Toggle preview',
      icon: <Eye className="w-4 h-4" />,
      category: 'Utility',
      action: onTogglePreview
    },
    {
      key: 'Ctrl+,',
      description: 'Open settings',
      icon: <Settings className="w-4 h-4" />,
      category: 'Utility',
      action: onOpenSettings
    },
    {
      key: '?',
      description: 'Show shortcuts help',
      icon: <Command className="w-4 h-4" />,
      category: 'Utility',
      action: () => {} // This will be handled by the parent
    }
  ]

  const handleKeyDown = useCallback((event: KeyboardEvent) => {
    // Don't trigger shortcuts when typing in input fields
    if (
      event.target instanceof HTMLInputElement ||
      event.target instanceof HTMLTextAreaElement ||
      event.target instanceof HTMLSelectElement
    ) {
      return
    }

    const { ctrlKey, shiftKey, altKey, key } = event

    // Generation shortcuts
    if (ctrlKey && key === 'Enter' && !isGenerating) {
      event.preventDefault()
      onGenerate()
    }
    
    if (ctrlKey && key === 'r') {
      event.preventDefault()
      if (shiftKey) {
        onRegenerate('ads')
      } else if (altKey) {
        onRegenerate('ideas')
      } else {
        onRegenerate('headlines')
      }
    }

    // Navigation shortcuts
    if (ctrlKey && key >= '1' && key <= '7') {
      event.preventDefault()
      const tabMap = {
        '1': 'generate',
        '2': 'visual',
        '3': 'context',
        '4': 'memory',
        '5': 'testing',
        '6': 'compliance',
        '7': 'settings'
      }
      onSwitchTab(tabMap[key as keyof typeof tabMap])
    }

    // Utility shortcuts
    if (ctrlKey && key === 'e') {
      event.preventDefault()
      onExport()
    }
    
    if (ctrlKey && key === 'p') {
      event.preventDefault()
      onTogglePreview()
    }
    
    if (ctrlKey && key === ',') {
      event.preventDefault()
      onOpenSettings()
    }
  }, [onGenerate, onRegenerate, onExport, onOpenSettings, onTogglePreview, onSwitchTab, isGenerating])

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [handleKeyDown])

  const categories = [...new Set(shortcuts.map(s => s.category))]

  return (
    <div className={className}>
      <div className="space-y-6">
        <div className="text-center">
          <h3 className="text-lg font-semibold text-white mb-2">Keyboard Shortcuts</h3>
          <p className="text-sm text-slate-400">Speed up your workflow with these shortcuts</p>
        </div>

        {categories.map((category) => (
          <div key={category} className="space-y-3">
            <h4 className="text-sm font-medium text-slate-300 uppercase tracking-wide">
              {category}
            </h4>
            <div className="grid grid-cols-1 gap-2">
              {shortcuts
                .filter(shortcut => shortcut.category === category)
                .map((shortcut, index) => (
                  <motion.div
                    key={shortcut.key}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.05 }}
                    className="flex items-center justify-between p-3 bg-slate-800 rounded-lg border border-slate-700 hover:border-slate-600 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-slate-700 rounded-md">
                        {shortcut.icon}
                      </div>
                      <span className="text-sm text-slate-300">
                        {shortcut.description}
                      </span>
                    </div>
                    <div className="flex items-center gap-1">
                      {shortcut.key.split('+').map((key, i) => (
                        <React.Fragment key={i}>
                          <kbd className="px-2 py-1 text-xs font-mono bg-slate-700 text-slate-300 rounded border border-slate-600">
                            {key}
                          </kbd>
                          {i < shortcut.key.split('+').length - 1 && (
                            <span className="text-slate-500 mx-1">+</span>
                          )}
                        </React.Fragment>
                      ))}
                    </div>
                  </motion.div>
                ))}
            </div>
          </div>
        ))}

        <div className="mt-6 p-4 bg-slate-800 rounded-lg border border-slate-700">
          <div className="flex items-center gap-2 mb-2">
            <Command className="w-4 h-4 text-blue-400" />
            <span className="text-sm font-medium text-white">Pro Tip</span>
          </div>
          <p className="text-xs text-slate-400">
            Press <kbd className="px-1 py-0.5 text-xs font-mono bg-slate-700 text-slate-300 rounded border border-slate-600">?</kbd> anywhere in the app to toggle this help panel
          </p>
        </div>
      </div>
    </div>
  )
}

// Hook for managing keyboard shortcuts state
export function useKeyboardShortcuts() {
  const [showShortcuts, setShowShortcuts] = React.useState(false)

  const toggleShortcuts = useCallback(() => {
    setShowShortcuts(prev => !prev)
  }, [])

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === '?' && !event.ctrlKey && !event.altKey && !event.shiftKey) {
        // Don't trigger when typing in input fields
        if (
          event.target instanceof HTMLInputElement ||
          event.target instanceof HTMLTextAreaElement ||
          event.target instanceof HTMLSelectElement
        ) {
          return
        }
        event.preventDefault()
        toggleShortcuts()
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [toggleShortcuts])

  return { showShortcuts, toggleShortcuts }
}
