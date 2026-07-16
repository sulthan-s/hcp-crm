import React, { useState, useRef, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { addChatUserMessage, sendChatMessage } from '../store/interactionSlice'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { chatMessages, status, form } = useSelector((s) => s.interaction)
  const [draft, setDraft] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [chatMessages])

  const handleSend = () => {
    if (!draft.trim()) return
    dispatch(addChatUserMessage(draft))
    dispatch(sendChatMessage({ message: draft, interactionId: form.id }))
    setDraft('')
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="card chat-panel">
      <div className="chat-header">
        <span className="dot" />
        <div>
          <div style={{ fontSize: 13.5, fontWeight: 600 }}>AI Assistant</div>
          <div style={{ fontSize: 11.5, color: 'var(--color-text-muted)' }}>Log interaction via chat</div>
        </div>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {chatMessages.map((m, idx) => (
          <div key={idx} className={`chat-bubble ${m.role}`}>
            {m.content}
          </div>
        ))}
        {status === 'loading' && (
          <div className="chat-bubble assistant">Thinking…</div>
        )}
      </div>

      <div className="chat-input-row">
        <input
          type="text"
          placeholder="Describe interaction..."
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button onClick={handleSend} disabled={status === 'loading'}>
          Log
        </button>
      </div>
    </div>
  )
}
