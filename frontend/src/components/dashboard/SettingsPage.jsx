import { ACCOUNT_LABELS, INTEREST_LABELS, LEVEL_LABELS } from '../../utils/studentLabels'

function tokenExpiryLabel(token) {
  try {
    const payload = JSON.parse(
      atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')),
    )
    if (!payload.exp) return null
    return new Date(payload.exp * 1000).toLocaleString()
  } catch {
    return null
  }
}

function SettingsPage({ user, token, onLogout, onGoForgot, navigate }) {
  const expires = tokenExpiryLabel(token || '')

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>Settings</h1>
        <p className="dash-muted" style={{ marginTop: '0.4rem' }}>
          Account and session settings for your SkillNova AI student account.
        </p>
      </section>

      <section className="dash-card" aria-label="Account settings">
        <h2 style={{ marginBottom: '0.6rem' }}>Account</h2>
        <div className="dash-list-row">
          <span className="dash-muted">Name</span>
          <strong>{user?.name}</strong>
        </div>
        <div className="dash-list-row">
          <span className="dash-muted">Email (login)</span>
          <strong>{user?.email}</strong>
        </div>
        <div className="dash-list-row">
          <span className="dash-muted">Student type</span>
          <strong>{user?.account_type ? ACCOUNT_LABELS[user.account_type] || user.account_type : 'Not set'}</strong>
        </div>
        <div className="dash-list-row">
          <span className="dash-muted">Level</span>
          <strong>{user?.level ? LEVEL_LABELS[user.level] || user.level : 'Not set'}</strong>
        </div>
        <div className="dash-list-row">
          <span className="dash-muted">Interests</span>
          <strong>
            {user?.interests?.length
              ? user.interests.map((i) => INTEREST_LABELS[i] || i).join(', ')
              : 'Not set'}
          </strong>
        </div>
        <div className="dash-actions">
          <button type="button" className="button button-secondary dash-button-small" onClick={() => navigate('profile')}>
            Edit profile
          </button>
        </div>
      </section>

      <section className="dash-card" aria-label="Session settings">
        <h2 style={{ marginBottom: '0.6rem' }}>Session</h2>
        <div className="dash-list-row">
          <span className="dash-muted">Signed in as</span>
          <strong>{user?.email}</strong>
        </div>
        <div className="dash-list-row">
          <span className="dash-muted">Session expires</span>
          <strong>{expires || '—'}</strong>
        </div>
        <p className="dash-muted" style={{ marginTop: '0.8rem', fontSize: '0.92rem' }}>
          Logging out revokes this session on the server immediately.
          Password resets sign out all sessions.
        </p>
        <div className="dash-actions">
          <button type="button" className="button button-secondary dash-button-small dash-button-danger" onClick={onLogout}>
            Log out
          </button>
        </div>
      </section>

      <section className="dash-card" aria-label="Password settings">
        <h2 style={{ marginBottom: '0.6rem' }}>Password</h2>
        <p className="dash-muted">
          Password changes use the verified email reset flow: request a
          reset link, open it from your inbox, and set a new password.
          For security, changing your password signs out all other sessions.
        </p>
        <div className="dash-actions">
          <button type="button" className="button button-secondary dash-button-small" onClick={onGoForgot}>
            Request password reset by email
          </button>
        </div>
      </section>
    </div>
  )
}

export default SettingsPage
