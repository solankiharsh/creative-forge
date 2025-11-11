import { SocketProvider } from '@/contexts/socket'
import { AuthProvider } from '@/contexts/AuthContext'
import { ImageInteractionProvider } from '@/contexts/ImageInteractionContext'
import { StrictMode } from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import '@/assets/style/index.css'

const rootElement = document.getElementById('root')!
if (!rootElement.innerHTML) {
  const root = ReactDOM.createRoot(rootElement)
  root.render(
    <StrictMode>
      <AuthProvider>
        <SocketProvider>
          <ImageInteractionProvider>
            <App />
          </ImageInteractionProvider>
        </SocketProvider>
      </AuthProvider>
    </StrictMode>
  )
}
