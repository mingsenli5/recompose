import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// The typeface's files come with the app (no internet needed).
import '@fontsource-variable/atkinson-hyperlegible-next'
import './index.css'
import App from './App.tsx'
import { loadTheme } from './theme'

loadTheme()

// One shared TanStack Query client for the whole app.
const queryClient = new QueryClient()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)
