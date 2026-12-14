import { useEffect, useState } from 'react'
import { getMyProjects, recommendProjects } from '../../services/api'
import {
  ACCOUNT_LABELS,
  INTEREST_LABELS,
  LEVEL_LABELS,
  STATUS_LABELS,
  levelToCapitalized,
} from '../../utils/studentLabels'

const INTEREST_SEARCH_TERMS = {
  python: 'Python programming',
  ai: 'Artificial Intelligence',
  ml: 'Machine Learning',
  web: 'Web Development',
  android: 'Android app',
  java: 'Java programming',
}

function OverviewPage({ user, token, navigate, openStudioWithQuery }) {
  const [projects, setProjects] = useState(null)
  const [projectsError, setProjectsError] = useState(null)
  const [recommendations, setRecommendations] = useState(null)
  const [recError, setRecError] = useState(null)

  useEffect(() => {
    let cancelled = false
    getMyProjects(token)
      .then((data) => { if (!cancelled) setProjects(data) })
      .catch((err) => { if (!cancelled) setProjectsError(err.message) })
    return () => { cancelled = true }
  }, [token])

  useEffect(() => {
    let cancelled = false
    const interestsText = (user?.interests || [])
      .map((i) => INTEREST_SEARCH_TERMS[i] || i)
      .join(', ')
    recommendProjects({
      interests: interestsText || 'student software projects',
      skills: user?.interests || [],
      preferred_difficulty: levelToCapitalized(user?.level),
      limit: 5,
    })
      .then((data) => { if (!cancelled) setRecommendations(data) })
      .catch((err) => { if (!cancelled) setRecError(err.message) })
    return () => { cancelled = true }
  }, [user])

  const total = projects?.length ?? 0
  const completed = (projects || []).filter((p) => p.status === 'completed').length
  const saved = (projects || []).filter((p) => p.status === 'saved').length
  const progress = total > 0 ? Math.round((completed / total) * 100) : 0
  const recent = [...(projects || [])].slice(0, 5)

  const profileLine = user?.account_type
    ? `${ACCOUNT_LABELS[user.account_type] || user.account_type}` +
      (user.level ? ` · ${LEVEL_LABELS[user.level] || user.level} level` : '') +
      (user.interests?.length
        ? ` · Interested in ${user.interests.map((i) => INTEREST_LABELS[i] || i).join(', ')}`
        : '')
    : null

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.7rem', letterSpacing: '-0.02em' }}>
          Welcome{user?.name ? `, ${user.name.split(' ')[0]}` : ''}!
        </h1>
        {profileLine ? (
          <p className="dash-muted" style={{ marginTop: '0.4rem' }}>{profileLine}</p>
        ) : (
          <div className="dash-row-between" style={{ marginTop: '0.4rem' }}>
            <p className="dash-muted">
              Complete your student profile so recommendations match your level.
            </p>
            <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('profile')}>
              Set up profile
            </button>
          </div>
        )}
      </section>

      <section className="dash-grid-stats" aria-label="Your project statistics">
        <div className="dash-card">
          <div className="dash-stat-label">Total Projects</div>
          <div className="dash-stat-value">{projects === null ? '…' : total}</div>
        </div>
        <div className="dash-card">
          <div className="dash-stat-label">Completed Projects</div>
          <div className="dash-stat-value">{projects === null ? '…' : completed}</div>
        </div>
        <div className="dash-card">
          <div className="dash-stat-label">Saved Projects</div>
          <div className="dash-stat-value">{projects === null ? '…' : saved}</div>
        </div>
        <div className="dash-card">
          <div className="dash-stat-label">Learning Progress</div>
          <div className="dash-stat-value">{projects === null ? '…' : `${progress}%`}</div>
          <div className="dash-progress" role="progressbar" aria-valuenow={progress} aria-valuemin="0" aria-valuemax="100">
            <div className="dash-progress-fill" style={{ width: `${progress}%` }} />
          </div>
          <p className="dash-muted" style={{ fontSize: '0.85rem', marginTop: '0.45rem' }}>
            {total > 0 ? `${completed} of ${total} projects completed` : 'Complete a project to see progress'}
          </p>
        </div>
      </section>

      {projectsError && <p className="auth-error" role="alert">{projectsError}</p>}

      <section className="dash-card" aria-label="Quick actions">
        <h2 style={{ marginBottom: '1rem' }}>Quick Actions</h2>
        <div className="dash-actions" style={{ marginTop: 0, paddingTop: 0 }}>
          <button type="button" className="button button-primary dash-button-small" onClick={() => navigate('studio')}>
            New Project
          </button>
          <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('assistant')}>
            Ask AI Assistant
          </button>
          <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('rag')}>
            Upload Notes (RAG)
          </button>
          <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('learn')}>
            Continue Learning
          </button>
          <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('n8n')}>
            Test n8n Connection
          </button>
        </div>
      </section>

      <section className="dash-card" aria-label="Recent projects">
        <div className="dash-row-between" style={{ marginBottom: '0.5rem' }}>
          <h2>Recent Projects</h2>
          {total > 0 && (
            <button type="button" className="auth-link-button" onClick={() => navigate('myprojects')}>
              View all
            </button>
          )}
        </div>
        {projects === null && !projectsError ? (
          <p className="dash-muted">Loading your projects…</p>
        ) : recent.length === 0 ? (
          <div className="dash-empty">
            No projects yet. Search the catalog in Project Studio, generate a
            specification, and save it here.
            <div style={{ marginTop: '0.9rem' }}>
              <button type="button" className="button button-primary dash-button-small" onClick={() => navigate('studio')}>
                Open Project Studio
              </button>
            </div>
          </div>
        ) : (
          recent.map((project) => (
            <div className="dash-list-row" key={project.id}>
              <div>
                <strong>{project.title}</strong>
                <div className="dash-muted" style={{ fontSize: '0.88rem' }}>
                  {project.category || 'Project'} ·{' '}
                  {project.created_at ? new Date(project.created_at).toLocaleDateString() : ''}
                </div>
              </div>
              <span className={`dash-badge dash-badge-${project.status}`}>
                {STATUS_LABELS[project.status] || project.status}
              </span>
            </div>
          ))
        )}
      </section>

      <section className="dash-card" aria-label="Recommended projects">
        <h2>Recommended Projects</h2>
        {recommendations?.dataset_notice && (
          <p className="dataset-notice" style={{ marginTop: '0.4rem' }}>
            {recommendations.dataset_notice}
          </p>
        )}
        {recError ? (
          <p className="auth-error" role="alert" style={{ marginTop: '1rem' }}>{recError}</p>
        ) : !recommendations ? (
          <p className="dash-muted" style={{ marginTop: '0.7rem' }}>Finding projects for you…</p>
        ) : recommendations.recommendations.length === 0 ? (
          <p className="dash-muted" style={{ marginTop: '0.7rem' }}>
            No recommendations right now — try a search in Project Studio.
          </p>
        ) : (
          <div className="dash-grid-cards" style={{ marginTop: '1rem' }}>
            {recommendations.recommendations.map((project) => (
              <article className="dash-card dash-project-card" key={project.title}>
                <div className="dash-row-between">
                  <h3>{project.title}</h3>
                  <span className="dash-badge dash-badge-saved">
                    {Math.round(project.score * 100)}% match
                  </span>
                </div>
                <p className="dash-muted" style={{ fontSize: '0.9rem' }}>
                  {project.category} · {project.difficulty}
                </p>
                <p className="dash-muted" style={{ fontSize: '0.95rem' }}>{project.description}</p>
                <div className="dash-actions">
                  <button
                    type="button"
                    className="button button-secondary dash-button-small"
                    onClick={() => openStudioWithQuery(project.title)}
                  >
                    Open in Project Studio
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

export default OverviewPage
