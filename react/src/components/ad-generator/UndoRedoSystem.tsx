import React, { useState, useCallback, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  Undo2, 
  Redo2, 
  History, 
  Trash2, 
  Clock,
  Save,
  RotateCcw
} from 'lucide-react'

interface GenerationState {
  id: string
  timestamp: Date
  type: 'headlines' | 'ads' | 'ideas' | 'visual'
  data: any
  description: string
}

interface UndoRedoSystemProps {
  onRestoreState: (state: GenerationState) => void
  className?: string
}

export default function UndoRedoSystem({ onRestoreState, className }: UndoRedoSystemProps) {
  const [history, setHistory] = useState<GenerationState[]>([])
  const [currentIndex, setCurrentIndex] = useState(-1)
  const [isUndoRedoMode, setIsUndoRedoMode] = useState(false)
  const maxHistorySize = 50

  // Add new state to history
  const addToHistory = useCallback((state: Omit<GenerationState, 'id' | 'timestamp'>) => {
    const newState: GenerationState = {
      ...state,
      id: `state_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date()
    }

    setHistory(prev => {
      // Remove any states after current index (when branching)
      const newHistory = prev.slice(0, currentIndex + 1)
      
      // Add new state
      const updatedHistory = [...newHistory, newState]
      
      // Limit history size
      if (updatedHistory.length > maxHistorySize) {
        return updatedHistory.slice(-maxHistorySize)
      }
      
      return updatedHistory
    })
    
    setCurrentIndex(prev => Math.min(prev + 1, maxHistorySize - 1))
  }, [currentIndex])

  // Undo to previous state
  const undo = useCallback(() => {
    if (currentIndex > 0) {
      const newIndex = currentIndex - 1
      setCurrentIndex(newIndex)
      const state = history[newIndex]
      onRestoreState(state)
      setIsUndoRedoMode(true)
    }
  }, [currentIndex, history, onRestoreState])

  // Redo to next state
  const redo = useCallback(() => {
    if (currentIndex < history.length - 1) {
      const newIndex = currentIndex + 1
      setCurrentIndex(newIndex)
      const state = history[newIndex]
      onRestoreState(state)
      setIsUndoRedoMode(true)
    }
  }, [currentIndex, history, onRestoreState])

  // Clear history
  const clearHistory = useCallback(() => {
    setHistory([])
    setCurrentIndex(-1)
  }, [])

  // Get current state
  const getCurrentState = useCallback(() => {
    return currentIndex >= 0 ? history[currentIndex] : null
  }, [currentIndex, history])

  // Check if undo/redo is available
  const canUndo = currentIndex > 0
  const canRedo = currentIndex < history.length - 1

  // Format timestamp
  const formatTimestamp = (date: Date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  // Get type icon
  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'headlines': return '📝'
      case 'ads': return '📱'
      case 'ideas': return '💡'
      case 'visual': return '🎨'
      default: return '📄'
    }
  }

  // Get type color
  const getTypeColor = (type: string) => {
    switch (type) {
      case 'headlines': return 'bg-blue-500'
      case 'ads': return 'bg-green-500'
      case 'ideas': return 'bg-purple-500'
      case 'visual': return 'bg-orange-500'
      default: return 'bg-gray-500'
    }
  }

  return (
    <div className={className}>
      <div className="space-y-4">
        {/* Undo/Redo Controls */}
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={undo}
            disabled={!canUndo}
            className="flex items-center gap-2"
          >
            <Undo2 className="w-4 h-4" />
            Undo
          </Button>
          
          <Button
            variant="outline"
            size="sm"
            onClick={redo}
            disabled={!canRedo}
            className="flex items-center gap-2"
          >
            <Redo2 className="w-4 h-4" />
            Redo
          </Button>
          
          <div className="flex-1" />
          
          <Button
            variant="ghost"
            size="sm"
            onClick={clearHistory}
            className="flex items-center gap-2 text-slate-400 hover:text-red-400"
          >
            <Trash2 className="w-4 h-4" />
            Clear
          </Button>
        </div>

        {/* History Status */}
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <History className="w-4 h-4" />
          <span>
            {history.length} states • Current: {currentIndex + 1}
          </span>
          {isUndoRedoMode && (
            <Badge variant="outline" className="text-xs">
              <RotateCcw className="w-3 h-3 mr-1" />
              Restored
            </Badge>
          )}
        </div>

        {/* History Timeline */}
        {history.length > 0 && (
          <div className="space-y-2 max-h-64 overflow-y-auto">
            <h4 className="text-sm font-medium text-slate-300">History Timeline</h4>
            <div className="space-y-1">
              {history.map((state, index) => (
                <motion.div
                  key={state.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className={`
                    flex items-center gap-3 p-2 rounded-lg cursor-pointer transition-colors
                    ${index === currentIndex 
                      ? 'bg-blue-900/30 border border-blue-700/50' 
                      : 'bg-slate-800 hover:bg-slate-700'
                    }
                  `}
                  onClick={() => {
                    setCurrentIndex(index)
                    onRestoreState(state)
                    setIsUndoRedoMode(true)
                  }}
                >
                  <div className={`
                    w-2 h-2 rounded-full
                    ${index === currentIndex ? 'bg-blue-400' : 'bg-slate-500'}
                  `} />
                  
                  <div className={`
                    w-6 h-6 rounded-full flex items-center justify-center text-xs
                    ${getTypeColor(state.type)}
                  `}>
                    {getTypeIcon(state.type)}
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="text-sm text-white truncate">
                      {state.description}
                    </div>
                    <div className="text-xs text-slate-400">
                      {formatTimestamp(state.timestamp)}
                    </div>
                  </div>
                  
                  {index === currentIndex && (
                    <Badge variant="outline" className="text-xs">
                      Current
                    </Badge>
                  )}
                </motion.div>
              ))}
            </div>
          </div>
        )}

        {/* Empty State */}
        {history.length === 0 && (
          <div className="text-center py-8">
            <Clock className="w-12 h-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-slate-400 mb-2">No History Yet</h3>
            <p className="text-sm text-slate-500">
              Start generating content to build your history timeline
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

// Hook for managing undo/redo functionality
export function useUndoRedo() {
  const [history, setHistory] = useState<GenerationState[]>([])
  const [currentIndex, setCurrentIndex] = useState(-1)
  const maxHistorySize = 50

  const addToHistory = useCallback((state: Omit<GenerationState, 'id' | 'timestamp'>) => {
    const newState: GenerationState = {
      ...state,
      id: `state_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date()
    }

    setHistory(prev => {
      const newHistory = prev.slice(0, currentIndex + 1)
      const updatedHistory = [...newHistory, newState]
      
      if (updatedHistory.length > maxHistorySize) {
        return updatedHistory.slice(-maxHistorySize)
      }
      
      return updatedHistory
    })
    
    setCurrentIndex(prev => Math.min(prev + 1, maxHistorySize - 1))
  }, [currentIndex])

  const undo = useCallback(() => {
    if (currentIndex > 0) {
      setCurrentIndex(prev => prev - 1)
      return history[currentIndex - 1]
    }
    return null
  }, [currentIndex, history])

  const redo = useCallback(() => {
    if (currentIndex < history.length - 1) {
      setCurrentIndex(prev => prev + 1)
      return history[currentIndex + 1]
    }
    return null
  }, [currentIndex, history])

  const canUndo = currentIndex > 0
  const canRedo = currentIndex < history.length - 1

  const getCurrentState = useCallback(() => {
    return currentIndex >= 0 ? history[currentIndex] : null
  }, [currentIndex, history])

  return {
    history,
    currentIndex,
    addToHistory,
    undo,
    redo,
    canUndo,
    canRedo,
    getCurrentState
  }
}
