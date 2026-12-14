import useBackendHealth from '../hooks/useBackendHealth'
import { API_BASE_URL } from '../services/api'

const STATUS_TITLES = {
  loading: 'Checking backend connection…',
  online: 'Backend connected',
  offline: 'Backend unavailable',
}

function BackendStatus() {
  const { status, health, error, lastChecked, isLoading, refresh } =
    useBackendHealth()

  return (
    <section
      className={`backend-status backend-status--${status}`}
      aria-label="Backend connection status"
      aria-live="polite"
    >
      <div className="backend-status-text">
        <h2>
          <span className="status-dot" aria-hidden="true"></span>
          {STATUS_TITLES[status]}
        </h2>

        {status === 'loading' && (
          <p>Contacting the SkillNova AI API at {API_BASE_URL}…</p>
        )}

        {status === 'online' && health && (
          <p>
            {health.service} is responding (status: {health.status},
            environment: {health.environment}).
            {lastChecked &&
              ` Last checked at ${lastChecked.toLocaleTimeString()}.`}
          </p>
        )}

        {status === 'offline' && (
          <>
            <p>
              We couldn&apos;t reach the SkillNova AI server right now. If
              you&apos;re developing locally, make sure the FastAPI backend
              is running on port 8002, then try again.
            </p>
            {error && <p className="backend-status-error">{error}</p>}
          </>
        )}
      </div>

      <button
        type="button"
        className="button button-secondary backend-status-button"
        onClick={refresh}
        disabled={isLoading}
      >
        {isLoading ? 'Checking…' : status === 'online' ? 'Refresh status' : 'Try again'}
      </button>
    </section>
  )
}

export default BackendStatus
