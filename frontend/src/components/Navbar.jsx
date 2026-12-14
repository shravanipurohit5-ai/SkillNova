import { useState } from 'react'

function NavIcon({ children }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {children}
    </svg>
  )
}

// Same destinations as the previous top navigation; presentation only.
const NAV_LINKS = [
  {
    label: 'Dashboard',
    href: '#home',
    icon: (
      <NavIcon>
        <path d="M3 10.5 12 3l9 7.5" />
        <path d="M5 9.5V21h14V9.5" />
        <path d="M9.5 21v-6h5v6" />
      </NavIcon>
    ),
  },
  {
    label: 'Projects',
    href: '#projects',
    protected: true,
    icon: (
      <NavIcon>
        <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      </NavIcon>
    ),
  },
  {
    label: 'Tutorials',
    href: '#tutorials',
    protected: true,
    icon: (
      <NavIcon>
        <circle cx="12" cy="12" r="9" />
        <path d="M10 8.5 15.5 12 10 15.5z" />
      </NavIcon>
    ),
  },
  {
    label: 'TechPulse',
    href: '#techpulse',
    icon: (
      <NavIcon>
        <path d="M3 12h4l2.5-6 4 12L16 12h5" />
      </NavIcon>
    ),
  },
  {
    label: 'AI Assistant',
    href: '#ai-assistant',
    protected: true,
    icon: (
      <NavIcon>
        <rect x="7" y="7" width="10" height="10" rx="2" />
        <path d="M10 2v3M14 2v3M10 19v3M14 19v3M2 10h3M2 14h3M19 10h3M19 14h3" />
      </NavIcon>
    ),
  },
]

/**
 * App shell: professional sidebar navigation (desktop) that becomes an
 * off-canvas drawer on small screens, plus a slim top bar. The previous
 * mobile-menu behaviour (toggle button + close on navigate) is preserved.
 */
function Navbar({ children, user, onLogin, onSignup, onLogout, onSetupProfile, onProtectedLink }) {
  const [isMenuOpen, setIsMenuOpen] = useState(false)
  const closeMenu = () => setIsMenuOpen(false)

  const initials = user?.name
    ? user.name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]?.toUpperCase()).join('')
    : ''

  return (
    <>
      <aside
        className={isMenuOpen ? 'sidebar sidebar-open' : 'sidebar'}
        aria-label="Sidebar"
      >
        <a className="brand" href="#home" aria-label="SkillNova AI home" onClick={closeMenu}>
          <span className="brand-mark" aria-hidden="true">SN</span>
          <span>SkillNova AI</span>
        </a>

        <nav id="primary-navigation" className="nav-links" aria-label="Primary">
          {NAV_LINKS.map((link) => (
            <a
              key={link.label}
              href={link.href}
              onClick={(event) => {
                closeMenu()
                if (link.protected) onProtectedLink?.(event)
              }}
            >
              <span className="nav-icon" aria-hidden="true">{link.icon}</span>
              {link.label}
            </a>
          ))}
        </nav>

        <div className="sidebar-footer">
          {user ? (
            <div className="sidebar-user">
              <span className="user-avatar" aria-hidden="true">{initials || '?'}</span>
              <span className="sidebar-user-info">
                <span className="sidebar-user-name">{user.name}</span>
                <span className="sidebar-user-email">{user.email}</span>
              </span>
              <button
                type="button"
                className="button button-secondary sidebar-auth-button"
                onClick={() => { closeMenu(); onSetupProfile?.() }}
              >
                My profile
              </button>
              <button
                type="button"
                className="button button-secondary sidebar-auth-button"
                onClick={() => { closeMenu(); onLogout?.() }}
              >
                Log out
              </button>
            </div>
          ) : (
            <div className="sidebar-auth">
              <button
                type="button"
                className="button button-primary sidebar-auth-button"
                onClick={() => { closeMenu(); onSignup?.() }}
              >
                Sign Up
              </button>
              <button
                type="button"
                className="button button-secondary sidebar-auth-button"
                onClick={() => { closeMenu(); onLogin?.() }}
              >
                Login
              </button>
            </div>
          )}
          <p className="sidebar-tagline">
            Discover. Learn. Build. Upgrade.
          </p>
        </div>
      </aside>

      {isMenuOpen && (
        <button
          type="button"
          className="sidebar-scrim"
          aria-label="Close navigation menu"
          onClick={closeMenu}
        />
      )}

      <div className="content-column">
        <header className="topbar">
          <button
            type="button"
            className="menu-toggle"
            aria-expanded={isMenuOpen}
            aria-controls="primary-navigation"
            aria-label="Toggle navigation menu"
            onClick={() => setIsMenuOpen((open) => !open)}
          >
            <span></span>
            <span></span>
            <span></span>
          </button>

          <a className="brand brand-mobile" href="#home" aria-label="SkillNova AI home">
            <span className="brand-mark" aria-hidden="true">SN</span>
            <span>SkillNova AI</span>
          </a>

          <span className="topbar-title">Student Dashboard</span>

          {user ? (
            <a className="button button-primary topbar-cta" href="#ai-assistant">
              AI Assistant
            </a>
          ) : (
            <button type="button" className="button button-primary topbar-cta" onClick={onLogin}>
              Login
            </button>
          )}
        </header>

        {children}
      </div>
    </>
  )
}

export default Navbar
