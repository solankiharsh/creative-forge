import { createFileRoute } from '@tanstack/react-router'
import CustomGPTCreator from '../components/agent_studio/CustomGPTCreator'
import TopMenu from '../components/TopMenu'

export const Route = createFileRoute('/custom-gpt')({
  component: CustomGPTPage,
})

function CustomGPTPage() {
  return (
    <div>
      <TopMenu />
      <CustomGPTCreator />
    </div>
  )
}
