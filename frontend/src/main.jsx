import React from 'react'
import ReactDOM from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource-variable/jetbrains-mono'
import { QueryClientProvider } from '@tanstack/react-query'
import App from './App900.jsx'
import { createQueryClient } from './lib/queryClient.ts'
// Design tokens shared with the Android companion (shared/ui).
import '../../shared/ui/tokens.css'
import './unified900.css'
import { applyTheme, getTheme } from './lib/theme.ts'

applyTheme(getTheme())

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <QueryClientProvider client={createQueryClient()}>
      <App />
    </QueryClientProvider>
  </React.StrictMode>,
)
