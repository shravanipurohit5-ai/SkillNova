import { useCallback, useEffect, useState } from 'react'
import {
  createProject,
  generateProjectSpec,
  getStudioProject,
  searchStudioProjects,
} from '../../services/api'

const CATEGORIES = [
  'Machine Learning',
  'Artificial Intelligence',
  'Python',
  'Java',
  'Web Development',
  'Android Development',
]
const DIFFICULTIES = ['Beginner', 'Intermediate', 'Advanced']
const TECHNOLOGIES = [
  'Python', 'Java', 'JavaScript', 'React', 'Kotlin', 'Android Studio',
  'SQLite', 'PostgreSQL', 'Scikit-learn', 'Pandas', 'NumPy', 'TensorFlow', 'Django',
]

function specToMarkdown(spec, catalogId) {
  const lines = [
    `# ${spec.title}`, '',
    spec.summary || '', '',
    `**Category:** ${spec.category || '—'} · **Difficulty:** ${spec.difficulty || '—'}`,
    `**Technologies:** ${(spec.technologies || []).join(', ')}`, '',
    '## Modules',
    ...(spec.modules || []).map((m) => `- **${m.name}** — ${m.description}`), '',
    '## Data Entities',
    ...(spec.entities || []).map((e) => `- ${e}`), '',
    '## API Endpoints',
    ...(spec.endpoints || []).map((e) => `- \`${e.method} ${e.path}\` — ${e.description}`), '',
    '## Folder Structure',
    '```', ...(spec.folder_structure || []), '```', '',
    '## Dependencies',
    ...(spec.dependencies || []).map((d) => `- ${d}`), '',
    '## Prerequisites',
    ...(spec.prerequisites || []).map((p) => `- ${p}`), '',
    '## Setup',
    ...(spec.setup_steps || []).map((s, i) => `${i + 1}. ${s}`), '',
    '## Run',
    ...(spec.run_steps || []).map((s, i) => `${i + 1}. ${s}`), '',
    '## Testing',
    ...(spec.test_steps || []).map((s, i) => `${i + 1}. ${s}`), '',
    '## Assumptions',
    ...(spec.assumptions || []).map((a) => `- ${a}`), '',
    '---',
    `Catalog project: ${catalogId || '—'} · AI-generated specification (not verified code).`,
  ]
  return lines.join('\n')
}

function downloadTextFile(filename, text) {
  const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function SpecList({ title, items }) {
  if (!items?.length) return null
  return (
    <div className="dash-spec-section">
      <h4>{title}</h4>
      <ul>{items.map((item, i) => <li key={i}>{item}</li>)}</ul>
    </div>
  )
}

function ProjectStudioPage({ token, presetQuery, navigate }) {
  const [query, setQuery] = useState(presetQuery || '')
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [technology, setTechnology] = useState('')
  const [results, setResults] = useState(null)
  const [datasetNotice, setDatasetNotice] = useState('')
  const [error, setError] = useState(null)
  const [isSearching, setIsSearching] = useState(false)

  const [detail, setDetail] = useState(null)
  const [detailError, setDetailError] = useState(null)

  const [generatingId, setGeneratingId] = useState(null)
  const [specData, setSpecData] = useState(null)
  const [specError, setSpecError] = useState(null)
  const [savedNotice, setSavedNotice] = useState(null)
  const [isSaving, setIsSaving] = useState(false)

  const doSearch = useCallback(
    async (overrides = {}) => {
      setIsSearching(true)
      setError(null)
      try {
        const data = await searchStudioProjects({
          query: overrides.query ?? query.trim(),
          category: overrides.category ?? (category || undefined),
          difficulty: overrides.difficulty ?? (difficulty || undefined),
          technology: overrides.technology ?? (technology || undefined),
          limit: 20,
        })
        setResults(data.projects)
        setDatasetNotice(data.dataset_notice || '')
      } catch (err) {
        setResults([])
        setError(err.message || 'Search failed. Please try again.')
      } finally {
        setIsSearching(false)
      }
    },
    [query, category, difficulty, technology],
  )

  // Initial catalog browse + preset searches from Overview recommendations.
  useEffect(() => {
    doSearch(presetQuery ? { query: presetQuery } : { query: '' })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [presetQuery])

  async function handleSearch(event) {
    event.preventDefault()
    doSearch()
  }

  async function handleDetails(projectId) {
    setDetailError(null)
    setDetail(null)
    try {
      setDetail(await getStudioProject(projectId))
    } catch (err) {
      setDetailError(err.message)
    }
  }

  async function handleGenerate(projectId) {
    setGeneratingId(projectId)
    setSpecError(null)
    setSpecData(null)
    setSavedNotice(null)
    try {
      const data = await generateProjectSpec(token, {
        project_id: projectId,
        language: 'en',
      })
      setSpecData(data)
    } catch (err) {
      setSpecError(err.message || 'Generation failed. Please try again.')
    } finally {
      setGeneratingId(null)
    }
  }

  async function handleSaveSpec() {
    if (!specData) return
    setIsSaving(true)
    setSpecError(null)
    const spec = specData.spec
    const difficultyValue = spec.difficulty
      ? spec.difficulty.charAt(0).toUpperCase() + spec.difficulty.slice(1).toLowerCase()
      : null
    try {
      const saved = await createProject(token, {
        title: spec.title,
        description: spec.summary || '',
        category: spec.category || null,
        difficulty: ['Beginner', 'Intermediate', 'Advanced'].includes(difficultyValue)
          ? difficultyValue
          : null,
        technologies: spec.technologies || [],
        status: 'saved',
        source: 'ai_spec',
        catalog_id: specData.catalog_id,
        spec: spec,
      })
      setSavedNotice(`Saved to My Projects: “${saved.title}”`)
    } catch (err) {
      setSpecError(err.message || 'Could not save the project. Please try again.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>Project Studio</h1>
        <p className="dash-muted" style={{ marginTop: '0.4rem' }}>
          Search the project catalog in your own words, filter by category,
          difficulty, and technology — then generate an AI project
          specification for a project you like.
        </p>
        {datasetNotice && <p className="dataset-notice">{datasetNotice}</p>}

        <form className="dash-form-grid" onSubmit={handleSearch} style={{ marginTop: '1.25rem' }}>
          <label className="dash-field" htmlFor="studio-query" style={{ gridColumn: 'span 2' }}>
            Describe your project idea
            <input
              id="studio-query"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. attendance system with reports, or machine learning recommender"
            />
          </label>
          <label className="dash-field" htmlFor="studio-category">
            Category
            <select id="studio-category" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">Any category</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </label>
          <label className="dash-field" htmlFor="studio-difficulty">
            Difficulty
            <select id="studio-difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="">Any level</option>
              {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </label>
          <label className="dash-field" htmlFor="studio-technology">
            Technology
            <select id="studio-technology" value={technology} onChange={(e) => setTechnology(e.target.value)}>
              <option value="">Any technology</option>
              {TECHNOLOGIES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </label>
          <button type="submit" className="button button-primary dash-button-small" disabled={isSearching}>
            {isSearching ? 'Searching…' : 'Search Projects'}
          </button>
        </form>
      </section>

      {error && <p className="auth-error" role="alert">{error}</p>}

      <section aria-label="Search results">
        {isSearching ? (
          <p className="dash-muted">Searching the catalog…</p>
        ) : results === null ? (
          <p className="dash-muted">Loading projects…</p>
        ) : results.length === 0 ? (
          <div className="dash-empty">
            No projects match those filters yet. Try different keywords or
            clear the category / difficulty / technology filters.
          </div>
        ) : (
          <div className="dash-grid-cards">
            {results.map((project) => (
              <article className="dash-card dash-project-card" key={project.id}>
                <h3>{project.title}</h3>
                <p className="dash-muted" style={{ fontSize: '0.9rem' }}>
                  {project.category} · {project.difficulty}
                  {project.score != null && ` · ${Math.round(project.score * 100)}% relevance`}
                </p>
                <p className="dash-muted" style={{ fontSize: '0.95rem' }}>{project.description}</p>
                <div className="dash-chip-row">
                  {project.technologies.map((t) => (
                    <span className="dash-chip" key={t}>{t}</span>
                  ))}
                </div>
                <div className="dash-actions">
                  <button
                    type="button"
                    className="button button-secondary dash-button-small"
                    onClick={() => handleDetails(project.id)}
                  >
                    Details
                  </button>
                  <button
                    type="button"
                    className="button button-primary dash-button-small"
                    disabled={generatingId === project.id}
                    onClick={() => handleGenerate(project.id)}
                  >
                    {generatingId === project.id ? 'Generating…' : 'Generate Project'}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {detailError && <p className="auth-error" role="alert">{detailError}</p>}
      {detail && (
        <section className="dash-card" aria-label="Project details">
          <div className="dash-row-between">
            <h2>{detail.title}</h2>
            <button type="button" className="button button-secondary dash-button-small" onClick={() => setDetail(null)}>
              Close
            </button>
          </div>
          <p className="dash-muted" style={{ marginTop: '0.5rem' }}>{detail.overview}</p>
          <div className="dash-chip-row" style={{ marginTop: '0.8rem' }}>
            <span className="dash-chip">{detail.category}</span>
            <span className="dash-chip dash-chip-purple">{detail.difficulty}</span>
            {detail.technologies.map((t) => <span className="dash-chip" key={t}>{t}</span>)}
          </div>
          <div className="dash-spec-section">
            <h4>Prerequisites (required skills)</h4>
            <ul>{detail.required_skills.map((s) => <li key={s}>{s}</li>)}</ul>
          </div>
        </section>
      )}

      {specError && <p className="auth-error" role="alert">{specError}</p>}
      {generatingId && (
        <p className="dash-muted" role="status">
          Generating your project specification with the local AI model — this can take a minute…
        </p>
      )}

      {specData && (
        <section className="dash-card" aria-label="Generated project specification">
          <div className="dash-row-between">
            <h2>{specData.spec.title}</h2>
            <span className="dash-badge dash-badge-in_progress">AI-generated specification · not verified code</span>
          </div>
          <p className="dash-muted" style={{ marginTop: '0.5rem' }}>
            {specData.spec.summary}
          </p>
          <p className="dash-muted" style={{ marginTop: '0.4rem', fontSize: '0.88rem' }}>
            {specData.spec.category} · {specData.spec.difficulty} · generated by {specData.provider} ({specData.model})
          </p>
          <div className="dash-chip-row" style={{ marginTop: '0.7rem' }}>
            {(specData.spec.technologies || []).map((t) => <span className="dash-chip" key={t}>{t}</span>)}
          </div>

          <SpecList title="Modules" items={(specData.spec.modules || []).map((m) => `${m.name} — ${m.description}`)} />
          <SpecList title="Data entities" items={specData.spec.entities} />
          <SpecList title="API endpoints" items={(specData.spec.endpoints || []).map((e) => `${e.method} ${e.path} — ${e.description}`)} />
          <div className="dash-spec-section">
            <h4>Folder structure</h4>
            <pre className="dash-code-block">{(specData.spec.folder_structure || []).join('\n')}</pre>
          </div>
          <SpecList title="Dependencies" items={specData.spec.dependencies} />
          <SpecList title="Prerequisites" items={specData.spec.prerequisites} />
          <SpecList title="Setup steps" items={specData.spec.setup_steps} />
          <SpecList title="Run steps" items={specData.spec.run_steps} />
          <SpecList title="Test steps" items={specData.spec.test_steps} />
          <SpecList title="Assumptions" items={specData.spec.assumptions} />

          {savedNotice ? (
            <p className="auth-notice" role="status" style={{ marginTop: '1.25rem' }}>{savedNotice}</p>
          ) : (
            <div className="dash-actions" style={{ marginTop: '1.25rem' }}>
              <button type="button" className="button button-primary dash-button-small" disabled={isSaving} onClick={handleSaveSpec}>
                {isSaving ? 'Saving…' : 'Save to My Projects'}
              </button>
              <button
                type="button"
                className="button button-secondary dash-button-small"
                onClick={() => downloadTextFile(`${specData.catalog_id || 'project'}-specification.md`, specToMarkdown(specData.spec, specData.catalog_id))}
              >
                Download Specification (.md)
              </button>
              <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('myprojects')}>
                Go to My Projects
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  )
}

export default ProjectStudioPage
