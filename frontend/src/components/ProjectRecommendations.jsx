import { useState } from 'react'
import { recommendProjects } from '../services/api'

const DIFFICULTY_OPTIONS = ['', 'Beginner', 'Intermediate', 'Advanced']

function ProjectRecommendations() {
  const [interests, setInterests] = useState('')
  const [skillsText, setSkillsText] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    const skills = skillsText
      .split(',')
      .map((skill) => skill.trim())
      .filter(Boolean)

    setIsLoading(true)
    setError(null)
    try {
      const data = await recommendProjects({
        interests: interests.trim(),
        skills,
        preferred_difficulty: difficulty || null,
        limit: 5,
      })
      setResult(data)
    } catch (err) {
      setResult(null)
      setError(
        err.name === 'AbortError'
          ? 'The recommendation request was cancelled.'
          : err.message,
      )
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <section className="project-discovery" id="project-recommendations" aria-label="Project Discovery">
      <p className="sample-badge">Sample data</p>
      <h2>Project Discovery</h2>
      <p className="project-discovery-intro">
        Tell us what you are interested in and what you already know — the
        Python recommendation engine will rank matching projects. Results
        currently use a small sample catalog (see note below).
      </p>

      <form className="recommendation-form" onSubmit={handleSubmit}>
        <label htmlFor="pd-interests">
          Your interests
          <input
            id="pd-interests"
            type="text"
            value={interests}
            onChange={(event) => setInterests(event.target.value)}
            placeholder="e.g. machine learning, data, movies"
            maxLength={500}
          />
        </label>

        <label htmlFor="pd-skills">
          Your skills (comma-separated)
          <input
            id="pd-skills"
            type="text"
            value={skillsText}
            onChange={(event) => setSkillsText(event.target.value)}
            placeholder="e.g. Python, Pandas"
          />
        </label>

        <label htmlFor="pd-difficulty">
          Preferred difficulty
          <select
            id="pd-difficulty"
            value={difficulty}
            onChange={(event) => setDifficulty(event.target.value)}
          >
            {DIFFICULTY_OPTIONS.map((option) => (
              <option key={option || 'any'} value={option}>
                {option || 'Any level'}
              </option>
            ))}
          </select>
        </label>

        <button type="submit" className="button button-primary" disabled={isLoading}>
          {isLoading ? 'Finding projects…' : 'Find projects'}
        </button>
      </form>

      {error && (
        <p className="recommendation-error" role="alert">
          {error}
        </p>
      )}

      {result && (
        <>
          <p className="dataset-notice">
            {result.dataset_notice ?? 'Sample data for demonstration/testing.'}
          </p>
          {result.recommendations.length === 0 ? (
            <p>No projects matched yet — try adding more interests or skills.</p>
          ) : (
            <ol className="recommendation-list">
              {result.recommendations.map((project) => (
                <li className="recommendation-card" key={project.title}>
                  <div className="recommendation-card-head">
                    <h3>{project.title}</h3>
                    <span className="recommendation-score">
                      {Math.round(project.score * 100)}% match
                    </span>
                  </div>
                  <p className="recommendation-meta">
                    {project.category} · {project.difficulty} ·{' '}
                    {project.technologies.join(', ')}
                  </p>
                  <p>{project.description}</p>
                  <ul className="recommendation-reasons">
                    {project.match_reasons.map((reason) => (
                      <li key={reason}>{reason}</li>
                    ))}
                  </ul>
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </section>
  )
}

export default ProjectRecommendations
