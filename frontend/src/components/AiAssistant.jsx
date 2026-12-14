import { useEffect, useState } from 'react'
import { chatWithAssistant, fetchAiStatus } from '../services/api'

const LANGUAGE_OPTIONS = [
  { value: 'en', label: 'English' },
  { value: 'mr', label: 'Marathi' },
  { value: 'hi', label: 'Hindi' },
]

const EXAMPLE_PROMPTS = [
  'Explain Python loops with a tiny example',
  'What is machine learning in simple words?',
  'Give me a practice exercise for functions in Python',
]

function AiAssistant() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hi! I am the SkillNova AI Assistant, running locally on this machine. Ask me about programming, Python, AI or ML concepts.',
    },
  ])
  const [input, setInput] = useState('')
  const [language, setLanguage] = useState('en')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [aiStatus, setAiStatus] = useState(null) // null = checking

  async function refreshStatus() {
    try {
      setAiStatus(await fetchAiStatus())
    } catch {
      setAiStatus({
        available: false,
        model: '',
        message: 'Could not reach the SkillNova backend to check local AI status.',
      })
    }
  }

  useEffect(() => {
    refreshStatus()
  }, [])

  async function sendMessage(text) {
    const message = text.trim()
    if (!message || isLoading) return

    setMessages((prev) => [...prev, { role: 'user', text: message }])
    setInput('')
    setError(null)
    setIsLoading(true)
    try {
      const data = await chatWithAssistant({ message, language })
      setMessages((prev) => [...prev, { role: 'assistant', text: data.reply }])
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    sendMessage(input)
  }

  return (
    <section className="ai-assistant" id="ai-assistant-section" aria-label="AI Learning Assistant">
      <div className="ai-assistant-head">
        <div>
          <h2>AI Assistant</h2>
          <p className="ai-assistant-intro">
            Ask questions about programming, Python, AI and ML concepts —
            answered locally by Ollama on this machine, in English, Marathi,
            or Hindi. The first reply may take a few seconds while the model loads.
          </p>
        </div>
        <span
          className={
            aiStatus === null
              ? 'ai-status ai-status-checking'
              : aiStatus.available
                ? 'ai-status ai-status-online'
                : 'ai-status ai-status-offline'
          }
          role="status"
        >
          {aiStatus === null
            ? 'Checking local AI…'
            : aiStatus.available
              ? `Local AI ready · ${aiStatus.model}`
              : 'Local AI unavailable'}
        </span>
      </div>

      {aiStatus && !aiStatus.available && (
        <p className="tutorial-setup-notice" role="status">
          The local AI isn&apos;t reachable right now. {aiStatus.message}{' '}
          <button type="button" className="quick-topic-button" onClick={refreshStatus}>
            Retry check
          </button>
        </p>
      )}

      <div className="chat-messages" aria-live="polite">
        {messages.map((message, index) => (
          <p
            key={`${message.role}-${index}`}
            className={
              message.role === 'user' ? 'chat-bubble chat-bubble-user' : 'chat-bubble chat-bubble-assistant'
            }
          >
            {message.text}
          </p>
        ))}
        {isLoading && <p className="chat-bubble chat-bubble-assistant chat-thinking">Thinking…</p>}
      </div>

      {error && (
        <p className="tutorial-error" role="alert">
          {error}
        </p>
      )}

      <div className="quick-topics" aria-label="Example questions">
        <span>Try asking:</span>
        {EXAMPLE_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            className="quick-topic-button"
            onClick={() => sendMessage(prompt)}
            disabled={isLoading}
          >
            {prompt}
          </button>
        ))}
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <label htmlFor="ai-message">
          Your question
          <textarea
            id="ai-message"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="e.g. Explain what a list is in Python with an example"
            rows={3}
            maxLength={2000}
            required
          />
        </label>

        <label htmlFor="ai-language">
          Reply language
          <select
            id="ai-language"
            value={language}
            onChange={(event) => setLanguage(event.target.value)}
          >
            {LANGUAGE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <button type="submit" className="button button-primary" disabled={isLoading}>
          {isLoading ? 'Thinking…' : 'Ask AI'}
        </button>
      </form>
    </section>
  )
}

export default AiAssistant
