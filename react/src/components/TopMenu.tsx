import { useConfigs } from '@/contexts/configs'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ChevronLeft, ImageIcon, ChevronDown, Settings, Sparkles, Palette } from 'lucide-react'
import { motion } from 'motion/react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from '@tanstack/react-router'
import { LOGO_URL } from '@/constants'
import { cn } from '@/lib/utils'
import { UserMenu } from '@/components/auth'

export default function TopMenu({
  middle,
  right,
}: {
  middle?: React.ReactNode
  right?: React.ReactNode
}) {
  const { t } = useTranslation()

  const navigate = useNavigate()
  const { setShowSettingsDialog } = useConfigs()

  return (
    <motion.div
      className="sticky top-0 z-50 flex w-full h-16 bg-slate-900/95 backdrop-blur-sm px-6 justify-between items-center select-none border-b border-slate-700/50"
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* Left Section - Logo and Navigation */}
      <div className="flex items-center gap-8">
        {/* Logo */}
        <motion.div
          className="flex items-center gap-3 cursor-pointer group"
          onClick={() => navigate({ to: '/' })}
        >
          <div className="flex items-center gap-2">
            <Sparkles className="size-6 text-blue-400" />
            <motion.div className="flex relative overflow-hidden items-start h-8">
              <motion.span className="flex items-center text-xl font-bold text-white" layout>
                Creative Forge
              </motion.span>
            </motion.div>
          </div>
        </motion.div>

        {/* Navigation Links */}
        <div className="flex items-center gap-1">
          <Button
            variant={window.location.pathname === '/templates' ? 'default' : 'ghost'}
            size="sm"
            className={cn(
              'flex items-center gap-2 font-medium text-white hover:text-blue-300 hover:bg-slate-800/50 px-4 py-2',
              window.location.pathname === '/templates' && 'bg-blue-600 text-white hover:bg-blue-700'
            )}
            onClick={() => navigate({ to: '/templates' })}
          >
            <Sparkles className="size-4" />
            Templates
          </Button>
          <Button
            variant={window.location.pathname === '/assets' ? 'default' : 'ghost'}
            size="sm"
            className={cn(
              'flex items-center gap-2 font-medium text-white hover:text-blue-300 hover:bg-slate-800/50 px-4 py-2',
              window.location.pathname === '/assets' && 'bg-blue-600 text-white hover:bg-blue-700'
            )}
            onClick={() => navigate({ to: '/assets' })}
          >
            <ImageIcon className="size-4" />
            {t('canvas:assets', 'Library')}
          </Button>
          <Button
            variant={window.location.pathname === '/composer' ? 'default' : 'ghost'}
            size="sm"
            className={cn(
              'flex items-center gap-2 font-medium text-white hover:text-blue-300 hover:bg-slate-800/50 px-4 py-2',
              window.location.pathname === '/composer' && 'bg-blue-600 text-white hover:bg-blue-700'
            )}
            onClick={() => navigate({ to: '/composer' })}
          >
            <Palette className="size-4" />
            Composer
          </Button>
        </div>
      </div>

      {/* Middle Section */}
      <div className="flex items-center gap-2">{middle}</div>

      {/* Right Section - Actions */}
      <div className="flex items-center gap-3">
        {right}

        {/* Settings Button */}
        <Button
          size="sm"
          variant="ghost"
          className="text-white hover:text-blue-300 hover:bg-slate-800/50 px-3 py-2"
          onClick={() => setShowSettingsDialog(true)}
        >
          <Settings className="size-5" />
        </Button>

        {/* User Menu */}
        <UserMenu />
      </div>
    </motion.div>
  )
}
