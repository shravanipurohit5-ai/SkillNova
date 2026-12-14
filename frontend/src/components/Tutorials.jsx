import { useState } from 'react'
import { searchTutorials } from '../services/api'

const LANGUAGE_OPTIONS = [
  { value: 'en', label: 'English' },
  { value: 'mr', label: 'Marathi' },
  { value: 'hi', label: 'Hindi' },
]

const DIFFICULTY_OPTIONS = [
  { value: '', label: 'Any level' },
  { value: 'Beginner', label: 'Beginner' },
  { value: 'Intermediate', label: 'Intermediate' },
  { value: 'Advanced', label: 'Advanced' },
]

const QUICK_TOPICS = ['Python', 'AI', 'ML', 'RAG', 'LangGraph']

function Tutorials() {
  const [topic, setTopic] = useState('')
  const [language, setLanguage] = useState('en')
  const [difficulty, setDifficulty] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  async function runSearch(searchTopic) {
    setIsLoading(true)
    setError(null)
    try {
      const data = await searchTutorials({
        topic: searchTopic.trim(),
        language,
        difficulty: difficulty || null,
      })
      setResult(data)
    } catch (err) {
      setResult(null)
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    runSearch(topic)
  }

  function handleQuickTopic(quickTopic) {
    setTopic(quickTopic)
    runSearch(quickTopic)
  }

  return (
    <section className="tutorials" id="tutorials-search" aria-label="YouTube Tutorial Finder">
      <h2>YouTube Tutorial Finder</h2>
      <p className="tutorials-intro">
        Enter any topic — or pick a popular one — choose your language and
        level, and we&apos;ll prepare a YouTube Search for you. Results are
        provided by YouTube Search and open on YouTube in a new tab.
      </p>

      <div className="quick-topics" aria-label="Popular topics">
        <span>Popular topics:</span>
        {QUICK_TOPICS.map((quickTopic) => (
          <button
            key={quickTopic}
            type="button"
            className="quick-topic-button"
            onClick={() => handleQuickTopic(quickTopic)}
            disabled={isLoading}
          >
            {quickTopic}
          </button>
        ))}
      </div>

      <form className="tutorial-form" onSubmit={handleSubmit}>
        <label htmlFor="tut-topic">
          Topic
          <input
            id="tut-topic"
            type="text"
            value={topic}
            onChange={(event) => setTopic(event.target.value)}
            placeholder="e.g. python pandas, machine learning"
            minLength={2}
            maxLength={100}
            required
          />
        </label>

        <label htmlFor="tut-language">
          Language
          <select
            id="tut-language"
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

        <label htmlFor="tut-difficulty">
          Difficulty level
          <select
            id="tut-difficulty"
            value={difficulty}
            onChange={(event) => setDifficulty(event.target.value)}
          >
            {DIFFICULTY_OPTIONS.map((option) => (
              <option key={option.value || 'any'} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <button type="submit" className="button button-primary" disabled={isLoading}>
          {isLoading ? 'Preparing…' : 'Search tutorials'}
        </button>
      </form>

      {error && (
        <p className="tutorial-error" role="alert">
          {error}
        </p>
      )}

      {result && (
        <div className="youtube-link-card" role="status">
          <p>
            <strong>Results are provided by YouTube Search.</strong>{' '}
            {result.message}
          </p>
          <p className="youtube-query">
            Search query: <code>{result.query}</code>
          </p>
          <a
            className="button button-primary"
            href={result.youtube_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open results on YouTube in a new tab ↗
          </a>
          <p className="youtube-link-note">
            SkillNova AI does not host, embed, or scrape YouTube videos —
            you&apos;ll browse and watch them on YouTube itself.
          </p>
        </div>
      )}
    </section>
  )
}

export default Tutorials
