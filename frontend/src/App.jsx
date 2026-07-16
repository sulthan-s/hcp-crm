import React from 'react'
import InteractionForm from './components/InteractionForm'
import ChatPanel from './components/ChatPanel'

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <div className="eyebrow">HCP Module</div>
          <h1>Log HCP Interaction</h1>
        </div>
      </header>

      <div className="screen-grid">
        <InteractionForm />
        <ChatPanel />
      </div>
    </div>
  )
}
