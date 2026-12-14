import { useEffect, useState } from 'react'
import { n8nStatus, testN8nConnection } from '../../services/api'

const SAMPLE_WORKFLOWS = [
  {
    name: 'Project Generation',
    event: 'project_spec_generated',
    description:
      'Fires when a student generates an AI project specification in Project Studio — e.g. to log the request, notify a teacher, or kick off follow-up research.',
    payload: {
      event: 'project_spec_generated',
      source: 'SkillNova AI',
      timestamp: '2026-12-14T10:00:00+00:00',
      data: { catalog_id: 'student-attendance-system', title: 'Student Attendance System' },
    },
  },
  {
    name: 'Notifications',
    event: 'project_created',
    description:
      'Fires when a student saves a project to My Projects — e.g. to send a confirmation message or update an external tracker.',
    payload: {
      event: 'project_created',
      source: 'SkillNova AI',
      timestamp: '2026-12-14T10:05:00+00:00',
      data: { project_id: 12, title: 'Attendance App v2', source: 'ai_spec', status: 'saved' },
    },
  },
  {
    name: 'Learning Updates',
    event: 'project_created',
    description:
      'Same real event, different workflow branch: e.g. schedule study reminders when a project is saved, or summarise new projects into a weekly learning digest.',
    payload: {
      event: 'project_created',
      source: 'SkillNova AI',
      timestamp: '2026-12-14T10:10:00+00:00',
      data: { project_id: 13, title: 'House Price Predictor', source: 'catalog', status: 'saved' },
    },
  },
]

function N8nPage({ token }) {
  const [status, setStatus] = useState(null)
  const [statusError, setStatusError] = useState(null)
  const [testResult, setTestResult] = useState(null)
  const [isTesting, setIsTesting] = useState(false)

  useEffect(() => {
    let cancelled = false
    n8nStatus(token)
      .then((data) => { if (!cancelled) setStatus(data) })
      .catch((err) => { if (!cancelled) setStatusError(err.message) })
    return () => { cancelled = true }
  }, [token])

  async function handleTest() {
    setIsTesting(true)
    setStatusError(null)
    try {
      setTestResult(await testN8nConnection(token))
    } catch (err) {
      setTestResult({
        configured: Boolean(status?.configured),
        connected: false,
        status_code: null,
        message: err.message || 'Connection test failed.',
      })
    } finally {
      setIsTesting(false)
    }
  }

  const configured = status?.configured

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>n8n Automation</h1>
        <p className="dash-muted" style={{ marginTop: '0.4rem' }}>
          Connect your n8n workflows to SkillNova AI. The webhook is called
          from the Python backend only — its URL and secret never reach the
          browser.
        </p>
      </section>

      <section className="dash-card" aria-label="Connection status">
        <div className="dash-row-between">
          <h2>Workflow Status</h2>
          <span className={`dash-badge ${testResult ? (testResult.connected ? 'dash-badge-completed' : 'dash-badge-saved') : ''}`}>
            {testResult
              ? testResult.connected
                ? 'Connected'
                : 'Not connected'
              : 'Not tested yet'}
          </span>
        </div>
        {statusError && <p className="auth-error" role="alert" style={{ marginTop: '1rem' }}>{statusError}</p>}
        {!status ? (
          <p className="dash-muted" style={{ marginTop: '0.8rem' }}>Checking configuration…</p>
        ) : (
          <div style={{ marginTop: '0.8rem' }}>
            <div className="dash-list-row">
              <span className="dash-muted">Webhook configured on server</span>
              <strong>{configured ? 'Yes' : 'No'}</strong>
            </div>
            <div className="dash-list-row">
              <span className="dash-muted">Webhook host</span>
              <strong>{status.webhook_host || '—'}</strong>
            </div>
            <div className="dash-list-row">
              <span className="dash-muted">Connection</span>
              <strong>
                {testResult
                  ? testResult.connected
                    ? `Connected${testResult.status_code ? ` (HTTP ${testResult.status_code})` : ''}`
                    : 'Test failed — see result below'
                  : 'Not tested yet'}
              </strong>
            </div>
            <p className="dash-muted" style={{ marginTop: '0.7rem', fontSize: '0.92rem' }}>{status.message}</p>
          </div>
        )}

        <div className="dash-actions">
          <button
            type="button"
            className="button button-primary dash-button-small"
            disabled={isTesting || !status}
            onClick={handleTest}
          >
            {isTesting ? 'Testing…' : 'Test Connection'}
          </button>
        </div>

        {testResult && (
          <div style={{ marginTop: '1.2rem' }}>
            <h3 style={{ marginBottom: '0.5rem' }}>Last test result</h3>
            <p className={testResult.connected ? 'auth-notice' : 'auth-error'} role="status">
              {testResult.connected ? '✓ ' : '✗ '}
              {testResult.message}
              {testResult.status_code ? ` (HTTP ${testResult.status_code})` : ''}
            </p>
          </div>
        )}
      </section>

      <section className="dash-card" aria-label="Connect n8n">
        <h2 style={{ marginBottom: '0.6rem' }}>Connect n8n</h2>
        <ol className="dash-muted" style={{ paddingLeft: '1.25rem', lineHeight: 1.7 }}>
          <li>In n8n, add a <strong>Webhook</strong> node (HTTP Method: POST) to your workflow and activate/publish the workflow.</li>
          <li>Copy the <strong>Production URL</strong> from the webhook node.</li>
          <li>
            In <code>backend/.env</code> on this machine, set the webhook URL
            (and optionally a shared secret — SkillNova sends it as the{' '}
            <code>X-SkillNova-Secret</code> header; verify it in your n8n
            workflow), then restart the backend:
            <pre className="dash-code-block" style={{ marginTop: '0.7rem' }}>
{`SKILLNOVA_N8N_WEBHOOK_URL=https://your-n8n-host/webhook/skillnova-events
SKILLNOVA_N8N_WEBHOOK_SECRET=choose-a-long-random-secret`}
            </pre>
          </li>
          <li>Come back here and click <strong>Test Connection</strong>. “Connected” is shown only after n8n actually responds with HTTP 2xx.</li>
        </ol>
        <p className="dash-muted" style={{ fontSize: '0.9rem' }}>
          Note: n8n <em>test</em> webhooks only listen while you click
          “Listen for test event” — use the Production URL for real events.
        </p>
      </section>

      <section aria-label="Sample workflows">
        <h2 style={{ marginBottom: '1rem' }}>Sample Workflows</h2>
        <div className="dash-grid-cards">
          {SAMPLE_WORKFLOWS.map((workflow) => (
            <article className="dash-card dash-project-card" key={workflow.name}>
              <div className="dash-row-between">
                <h3>{workflow.name}</h3>
                <span className="dash-chip">{workflow.event}</span>
              </div>
              <p className="dash-muted" style={{ fontSize: '0.95rem' }}>{workflow.description}</p>
              <p className="dash-muted" style={{ fontSize: '0.82rem' }}>
                Example payload (illustrative — real events are sent only when a webhook is configured):
              </p>
              <pre className="dash-code-block">{JSON.stringify(workflow.payload, null, 2)}</pre>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}

export default N8nPage
