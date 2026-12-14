import { useEffect, useState } from 'react'
import { getMyProjects } from '../../services/api'
import Tutorials from '../Tutorials'

const CATEGORIES = [
  { name: 'Python', query: 'python', description: 'Core Python, scripts, and backend basics.' },
  { name: 'AI', query: 'artificial intelligence', description: 'AI concepts, chatbots, and smart apps.' },
  { name: 'ML', query: 'machine learning', description: 'Models, data, and Scikit-learn projects.' },
  { name: 'Web Development', query: 'web development', description: 'Frontend, backends, and full-stack apps.' },
  { name: 'Android', query: 'android app development', description: 'Mobile apps with Kotlin and Java.' },
  { name: 'Java', query: 'java programming', description: 'Java fundamentals and applications.' },
]

function LearnGrowPage({ token }) {
  const [progress, setProgress] = useState(null)
  const [progressError, setProgressError] = useState(null)

  useEffect(() => {
    let cancelled = false
    getMyProjects(token)
      .then((projects) => {
        if (cancelled) return
        const total = projects.length
        const completed = projects.filter((p) => p.status === 'completed').length
        setProgress({
          total,
          completed,
          percent: total > 0 ? Math.round((completed / total) * 100) : 0,
        })
      })
      .catch((err) => { if (!cancelled) setProgressError(err.message) })
    return () => { cancelled = true }
  }, [token])

  function goToTutorialSearch() {
    document
      .getElementById('tutorials-search')
      ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>Learn &amp; Grow</h1>
        <p className="dash-muted" style={{ marginTop: '0.4rem' }}>
          Pick a track to open the tutorial search below, and track your
          project-based learning progress.
        </p>
        <div style={{ marginTop: '1.1rem' }}>
          <div className="dash-row-between">
            <strong>Your learning progress</strong>
            <span className="dash-muted" style={{ fontSize: '0.9rem' }}>
              {progress
                ? `${progress.completed} of ${progress.total} projects completed (${progress.percent}%)`
                : '…'}
            </span>
          </div>
          <div className="dash-progress" role="progressbar" aria-valuenow={progress?.percent || 0} aria-valuemin="0" aria-valuemax="100">
            <div className="dash-progress-fill" style={{ width: `${progress?.percent || 0}%` }} />
          </div>
          {progressError && (
            <p className="auth-error" role="alert" style={{ marginTop: '0.8rem' }}>{progressError}</p>
          )}
          {progress && progress.total === 0 && (
            <p className="dash-muted" style={{ marginTop: '0.5rem', fontSize: '0.9rem' }}>
              Save and complete projects in Project Studio / My Projects and
              your progress here will grow.
            </p>
          )}
        </div>
      </section>

      <section className="dash-grid-cards" aria-label="Learning categories">
        {CATEGORIES.map((cat) => (
          <article className="dash-card dash-project-card" key={cat.name}>
            <h3>{cat.name}</h3>
            <p className="dash-muted" style={{ fontSize: '0.95rem' }}>{cat.description}</p>
            <div className="dash-actions">
              <button
                type="button"
                className="button button-secondary dash-button-small"
                onClick={goToTutorialSearch}
              >
                Find {cat.query} tutorials
              </button>
            </div>
          </article>
        ))}
      </section>

      <Tutorials />
    </div>
  )
}

export default LearnGrowPage
