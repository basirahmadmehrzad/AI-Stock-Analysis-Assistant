import { useEffect, useRef, useState } from 'react'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

const suggestions = [
  'What is Apple stock doing today?',
  'Summarize recent NVIDIA news',
  'Should I buy Tesla right now?',
  'Compare AAPL vs MSFT performance'
]

export default function ChatView() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // FIX: every chat gets its own id, so different visitors don't share one
  // conversation on the backend (before it was always 'thread_1')
  const threadId = useRef(crypto.randomUUID?.() ?? Date.now().toString())

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const sendMessage = async () => {
    const trimmedInput = input.trim()
    if (!trimmedInput || loading) return

    const userMessage: Message = { role: 'user', content: trimmedInput }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    const assistantMessage: Message = { role: 'assistant', content: '' }
    setMessages(prev => [...prev, assistantMessage])

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: { content: trimmedInput, id: Date.now().toString(), role: 'user' },
          threadId: threadId.current, // FIX: was 'thread_1'
          responseId: Date.now().toString()
        })
      })

      // FIX: also treat an error status (like 500) as a failure
      if (!response.ok || !response.body) {
        throw new Error('Bad response from server')
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        // FIX: { stream: true } stops special characters from breaking
        // when they are split across two chunks
        const chunk = decoder.decode(value, { stream: true })
        setMessages(prev => {
          const updated = [...prev]
          updated[updated.length - 1] = {
            role: 'assistant',
            content: updated[updated.length - 1].content + chunk
          }
          return updated
        })
      }
    } catch {
      // FIX: removed the unused "error" variable (the linter complained)
      setMessages(prev => {
        const updated = [...prev]
        updated[updated.length - 1] = {
          role: 'assistant',
          content: 'Error: Could not get a response. Make sure the backend is running on localhost:8888.'
        }
        return updated
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="chat-container">
      <div className="messages-area">
        {messages.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">💬</div>
            <h2>Ask anything about the market</h2>
            <p>Get quick insights, explanations, and market summaries for your favorite tickers.</p>
            <div className="suggestions">
              {suggestions.map(suggestion => (
                <button
                  key={suggestion}
                  type="button"
                  className="suggestion-chip"
                  onClick={() => setInput(suggestion)}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="messages-list">
            {messages.map((msg, i) => (
              <div
                key={i}
                className={`message-item message-${msg.role}`}
              >
                <div className="message-avatar">
                  {msg.role === 'user' ? '👤' : '🤖'}
                </div>
                <div className="message-content">
                  <div className={`message-bubble message-bubble-${msg.role}`}>
                    {msg.content || (loading && i === messages.length - 1 ? (
                      <span className="typing-indicator">
                        <span></span>
                        <span></span>
                        <span></span>
                      </span>
                    ) : '')}
                  </div>
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <div className="input-area">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              sendMessage()
            }
          }}
          placeholder="Ask about any stock... (e.g., AAPL, TSLA, NVDA)"
          disabled={loading}
          className="message-input"
        />
        <button
          type="button"
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          className="send-button"
        >
          {loading ? '⏳' : '→'}
        </button>
      </div>
    </div>
  )
}