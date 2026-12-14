/**
 * Shared layout for Login / Sign Up / Profile Setup pages:
 * deep-navy backdrop, centred secondary card, SkillNova brand header.
 * Presentation only — each page supplies its own form as children.
 */
function AuthShell({ title, subtitle, onBackHome, minimal = false, children }) {
  return (
    <div className="auth-page">
      <div className="auth-topbar">
        <button type="button" className="auth-back-link" onClick={onBackHome}>
          ← Back to home
        </button>
      </div>

      <main className={minimal ? 'auth-card auth-card-minimal' : 'auth-card'}>
        <div className="auth-brand">
          <span className="brand-mark" aria-hidden="true">SN</span>
          <span className="auth-brand-name">SkillNova AI</span>
        </div>
        {!minimal && (
          <p className="auth-tagline">Discover. Learn. Build. Upgrade.</p>
        )}

        <h1 className="auth-title">{title}</h1>
        {!minimal && subtitle && <p className="auth-subtitle">{subtitle}</p>}

        {children}
      </main>
    </div>
  )
}

export default AuthShell
