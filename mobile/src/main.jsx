import React from 'react'
import ReactDOM from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource-variable/jetbrains-mono'
// Design tokens shared with the desktop app (shared/ui).
import '../../shared/ui/tokens.css'
import App from './App900.jsx'
import './unified900.css'
import { applyTheme, getTheme } from './theme.js'

applyTheme(getTheme())

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
