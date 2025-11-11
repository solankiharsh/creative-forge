import MaterialManager from '@/components/material/MaterialManager'
import { MiniNavbar } from '@/components/ui/mini-navbar'
import { ResizablePanel, ResizablePanelGroup } from '@/components/ui/resizable'
import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/assets')({
  component: Home,
})

function Home() {
  return (
    <div className="flex flex-col w-screen h-screen">
      <MiniNavbar />
      <ResizablePanelGroup
        direction="horizontal"
        className="w-screen h-screen"
        autoSaveId="creativeforge-chat-panel"
      >
        <ResizablePanel className="relative" defaultSize={100}>
          <MaterialManager />
        </ResizablePanel>

        {/* <ResizableHandle /> */}

        {/* <ResizablePanel defaultSize={25} minSize={25}>
            <div className="flex-1 flex-grow bg-accent/50 w-full">
              <ChatInterface
                canvasId={canvasId}
                sessionList={sessionList}
                setSessionList={setSessionList}
                sessionId={sessionId}
              />
            </div>
          </ResizablePanel> */}
      </ResizablePanelGroup>
    </div>
  )
}
