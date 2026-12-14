import { useEffect, useState } from 'react'
import { deleteMyProject, getMyProjects, updateMyProject } from '../../services/api'
import { STATUS_LABELS } from '../../utils/studentLabels'

const STATUS_FILTERS = ['', 'saved', 'in_progress', 'completed']

function SpecSections({ spec }) {
  if (!spec) return null
  const list = (title, items) =>
    items?.length ? (
      <div className="dash-spec-section" key={title}>
        <h4>{title}</h4>
        <ul>{items.map((item, i) => <li key={i}>{item}</li>)}</ul>
      </div>
    ) : null
  return (
    <>
      {list('Modules', (spec.modules || []).map((m) => `${m.name} — ${m.description}`))}
      {list('API endpoints', (spec.endpoints || []).map((e) => `${e.method} ${e.path} — ${e.description}`))}
      {list('Setup steps', spec.setup_steps)}
      {list('Run steps', spec.run_steps)}
      {list('Test steps', spec.test_steps)}
      {list('Assumptions', spec.assumptions)}
    </>
  )
}

function MyProjectsPage({ token, navigate }) {
  const [projects, setProjects] = useState(null)
  const [error, setError] = useState(null)
  const [statusFilter, setStatusFilter] = useState('')
  const [selected, setSelected] = useState(null)
  const [editing, setEditing] = useState(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)
  const [notice, setNotice] = useState(null)

  async function load() {
    setError(null)
    try {
      setProjects(await getMyProjects(token))
    } catch (err) {
      setProjects(null)
      setError(err.message || 'Could not load your projects.')
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  const visible = (projects || []).filter(
    (p) => !statusFilter || p.status === statusFilter,
  )

  async function handleSaveEdit(event) {
    event.preventDefault()
    if (!editing) return
    setError(null)
    try {
      const updated = await updateMyProject(token, editing.id, {
        title: editing.title.trim(),
        description: editing.description || '',
        status: editing.status,
      })
      setProjects((prev) => prev.map((p) => (p.id === updated.id ? updated : p)))
      setEditing(null)
      setSelected((prev) => (prev?.id === updated.id ? updated : prev))
      setNotice(`“${updated.title}” updated.`)
    } catch (err) {
      setError(err.message || 'Could not update the project.')
    }
  }

  async function handleDelete(project) {
    setError(null)
    try {
      await deleteMyProject(token, project.id)
      setProjects((prev) => prev.filter((p) => p.id !== project.id))
      setConfirmDeleteId(null)
      setSelected((prev) => (prev?.id === project.id ? null : prev))
      setNotice(`“${project.title}” deleted.`)
    } catch (err) {
      setError(err.message || 'Could not delete the project.')
    }
  }

  return (
    <div className="dash-page">
      <section className="dash-card">
        <div className="dash-row-between">
          <div>
            <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>My Projects</h1>
            <p className="dash-muted" style={{ marginTop: '0.35rem' }}>
              Your saved and generated projects — visible only to your account.
            </p>
          </div>
          <label className="dash-field" htmlFor="my-projects-filter" style={{ minWidth: '11rem' }}>
            Status
            <select
              id="my-projects-filter"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              {STATUS_FILTERS.filter(Boolean).map((s) => (
                <option key={s} value={s}>{STATUS_LABELS[s]}</option>
              ))}
            </select>
          </label>
        </div>
      </section>

      {notice && <p className="auth-notice" role="status">{notice}</p>}
      {error && <p className="auth-error" role="alert">{error}</p>}

      {projects === null && !error ? (
        <p className="dash-muted">Loading your projects…</p>
      ) : visible.length === 0 ? (
        <div className="dash-empty">
          {projects?.length
            ? 'No projects with this status yet.'
            : 'You have no saved projects yet. Generate a project specification in Project Studio and save it here.'}
          <div style={{ marginTop: '0.9rem' }}>
            <button type="button" className="button button-primary dash-button-small" onClick={() => navigate('studio')}>
              Open Project Studio
            </button>
          </div>
        </div>
      ) : (
        <div className="dash-grid-cards">
          {visible.map((project) => (
            <article className="dash-card dash-project-card" key={project.id}>
              <div className="dash-row-between">
                <h3>{project.title}</h3>
                <span className={`dash-badge dash-badge-${project.status}`}>
                  {STATUS_LABELS[project.status] || project.status}
                </span>
              </div>
              <p className="dash-muted" style={{ fontSize: '0.9rem' }}>
                {[project.category, project.difficulty].filter(Boolean).join(' · ') || 'Project'}
                {' · '}
                {project.created_at ? new Date(project.created_at).toLocaleDateString() : ''}
                {' · '}
                {project.source === 'ai_spec' ? 'AI specification' : 'Catalog project'}
              </p>
              <p className="dash-muted" style={{ fontSize: '0.95rem' }}>{project.description}</p>
              <div className="dash-chip-row">
                {project.technologies.map((t) => <span className="dash-chip" key={t}>{t}</span>)}
              </div>
              <div className="dash-actions">
                <button type="button" className="button button-secondary dash-button-small" onClick={() => setSelected(project)}>
                  Open
                </button>
                <button
                  type="button"
                  className="button button-secondary dash-button-small"
                  onClick={() => setEditing({ ...project })}
                >
                  Edit
                </button>
                {confirmDeleteId === project.id ? (
                  <>
                    <button
                      type="button"
                      className="button button-primary dash-button-small"
                      onClick={() => handleDelete(project)}
                    >
                      Confirm delete
                    </button>
                    <button
                      type="button"
                      className="button button-secondary dash-button-small"
                      onClick={() => setConfirmDeleteId(null)}
                    >
                      Cancel
                    </button>
                  </>
                ) : (
                  <button
                    type="button"
                    className="button button-secondary dash-button-small dash-button-danger"
                    onClick={() => setConfirmDeleteId(project.id)}
                  >
                    Delete
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      {selected && (
        <div className="dash-modal-scrim" role="presentation">
          <div className="dash-modal" role="dialog" aria-modal="true" aria-label={selected.title}>
            <div className="dash-row-between">
              <h2>{selected.title}</h2>
              <button type="button" className="button button-secondary dash-button-small" onClick={() => setSelected(null)}>
                Close
              </button>
            </div>
            <div className="dash-chip-row">
              <span className={`dash-badge dash-badge-${selected.status}`}>
                {STATUS_LABELS[selected.status] || selected.status}
              </span>
              {selected.category && <span className="dash-chip">{selected.category}</span>}
              {selected.difficulty && <span className="dash-chip dash-chip-purple">{selected.difficulty}</span>}
              {selected.technologies.map((t) => <span className="dash-chip" key={t}>{t}</span>)}
            </div>
            <p className="dash-muted">{selected.description}</p>
            {selected.spec?.summary && <p className="dash-muted">{selected.spec.summary}</p>}
            <SpecSections spec={selected.spec} />
            {!selected.spec && (
              <p className="dash-muted">
                This project was saved from the catalog. Generate a specification
                for it in Project Studio to see modules, endpoints, and setup steps.
              </p>
            )}
            <p className="dash-muted" style={{ fontSize: '0.88rem' }}>
              Source: {selected.source === 'ai_spec' ? 'AI-generated specification (not verified code)' : 'Sample catalog project'}
              {selected.catalog_id ? ` · catalog id: ${selected.catalog_id}` : ''}
            </p>
          </div>
        </div>
      )}

      {editing && (
        <div className="dash-modal-scrim" role="presentation">
          <form className="dash-modal" role="dialog" aria-modal="true" aria-label="Edit project" onSubmit={handleSaveEdit}>
            <h2>Edit Project</h2>
            <label className="dash-field" htmlFor="edit-title">
              Title
              <input
                id="edit-title"
                type="text"
                value={editing.title}
                onChange={(e) => setEditing({ ...editing, title: e.target.value })}
                required
              />
            </label>
            <label className="dash-field" htmlFor="edit-description">
              Description
              <textarea
                id="edit-description"
                rows={4}
                value={editing.description || ''}
                onChange={(e) => setEditing({ ...editing, description: e.target.value })}
              />
            </label>
            <label className="dash-field" htmlFor="edit-status">
              Status
              <select
                id="edit-status"
                value={editing.status}
                onChange={(e) => setEditing({ ...editing, status: e.target.value })}
              >
                <option value="saved">Saved</option>
                <option value="in_progress">In Progress</option>
                <option value="completed">Completed</option>
              </select>
            </label>
            <div className="dash-actions">
              <button type="submit" className="button button-primary dash-button-small">Save changes</button>
              <button type="button" className="button button-secondary dash-button-small" onClick={() => setEditing(null)}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}

export default MyProjectsPage
