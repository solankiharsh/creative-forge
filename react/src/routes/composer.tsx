import { createFileRoute } from '@tanstack/react-router'
import { CanvaStyleEditor } from '@/components/composer'
import TopMenu from '@/components/TopMenu'

export const Route = createFileRoute('/composer')({
    component: ComposerPage,
})

function ComposerPage() {
    return (
        <div className="h-screen flex flex-col">
            <TopMenu />
            <div className="flex-1 overflow-hidden">
                <CanvaStyleEditor />
            </div>
        </div>
    )
}
