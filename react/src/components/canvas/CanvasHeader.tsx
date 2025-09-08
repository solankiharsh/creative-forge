import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Share2 } from 'lucide-react'
import { useState } from 'react'
import CanvasExport from './CanvasExport'
import TopMenu from '../TopMenu'
import ShareCanvasDialog from './ShareCanvasDialog'

type CanvasHeaderProps = {
  canvasName: string
  canvasId: string
  onNameChange: (name: string) => void
  onNameSave: () => void
}

const CanvasHeader: React.FC<CanvasHeaderProps> = ({
  canvasName,
  canvasId,
  onNameChange,
  onNameSave,
}) => {
  const [showShareDialog, setShowShareDialog] = useState(false)

  return (
    <>
      <TopMenu
        middle={
          <Input
            className="text-sm text-muted-foreground text-center bg-transparent border-none shadow-none w-fit h-7 hover:bg-primary-foreground transition-all"
            value={canvasName}
            onChange={(e) => onNameChange(e.target.value)}
            onBlur={onNameSave}
          />
        }
        right={
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="ghost"
              className="text-white hover:text-blue-300 hover:bg-slate-800/50 px-3 py-2"
              onClick={() => setShowShareDialog(true)}
            >
              <Share2 className="size-4" />
              Share
            </Button>
            <CanvasExport />
          </div>
        }
      />

      <ShareCanvasDialog
        open={showShareDialog}
        onOpenChange={setShowShareDialog}
        canvasId={canvasId}
        canvasName={canvasName}
      />
    </>
  )
}

export default CanvasHeader
