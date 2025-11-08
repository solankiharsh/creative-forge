import { Input } from '@/components/ui/input'
import { MiniNavbar } from '../ui/mini-navbar'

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

  return (
    <>
      <MiniNavbar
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
            {/* Share and Export buttons moved to CanvasViewMenu */}
          </div>
        }
      />

      {/* ShareCanvasDialog moved to CanvasViewMenu */}
    </>
  )
}

export default CanvasHeader
