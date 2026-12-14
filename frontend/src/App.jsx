import { useEffect, useState } from 'react'
import Navbar from './components/Navbar'
import Hero from './components/Hero'
import FeatureGrid from './components/FeatureGrid'
import ProjectRecommendations from './components/ProjectRecommendations'
import Tutorials from './components/Tutorials'
import AiAssistant from './components/AiAssistant'
import BackendStatus from './components/BackendStatus'
import LoginPage from './components/LoginPage'
import SignupPage from './components/SignupPage'
import ProfileSetupPage from './components/ProfileSetupPage'
import ForgotPasswordPage from './components/ForgotPasswordPage'
import ResetPasswordPage from './components/ResetPasswordPage'
import { fetchMe, logout as apiLogout } from './services/api'
import './App.css'

const TOKEN_KEY = 'skillnova_access_token'
const USER_KEY = 'skillnova_user'

function readStoredAuth() {
  try {
    const token =
      localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY)
    const rawUser =
      localStorage.getItem(USER_KEY) || sessionStorage.getItem(USER_KEY)
    return { token, user: rawUser ? JSON.parse(rawUser) : null }
  } catch {
    return { token: null, user: null }
  }
}

function storeAuth(token, user, remember) {
  const persistent = remember ? localStorage : sessionStorage
  const other = remember ? sessionStorage : localStorage
  other.removeItem(TOKEN_KEY)
  other.removeItem(USER_KEY)
  persistent.setItem(TOKEN_KEY, token)
  persistent.setItem(USER_KEY, JSON.stringify(user))
}

function storeUser(user) {
  // Refresh the cached user in whichever storage holds the token.
  const target = localStorage.getItem(TOKEN_KEY) ? localStorage : sessionStorage
  target.setItem(USER_KEY, JSON.stringify(user))
}

function clearAuth() {
  for (const storage of [localStorage, sessionStorage]) {
    storage.removeItem(TOKEN_KEY)
    storage.removeItem(USER_KEY)
  }
}

const ACCOUNT_LABELS = {
  school: 'School Student',
  college: 'College Student',
  engineering: 'Engineering Student',
}
const LEVEL_LABELS = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
}
const INTEREST_LABELS = {
  python: 'Python',
  ai: 'AI',
  ml: 'ML',
  web: 'Web',
  android: 'Android',
  java: 'Java',
}

// Password-reset emails link here: /?reset_token=... (parsed once on load)
const INITIAL_RESET_TOKEN = new URLSearchParams(window.location.search).get('reset_token')

function App() {
  const [view, setView] = useState(INITIAL_RESET_TOKEN ? 'reset' : 'home') // home | login | signup | setup | forgot | reset
  const [loginNotice, setLoginNotice] = useState(null)
  const [token, setToken] = useState(() => readStoredAuth().token)
  const [user, setUser] = useState(() => readStoredAuth().user)

  // Scroll to top whenever the visible view changes.
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [view])

  // Remove the reset token from the URL once captured (single-use link).
  useEffect(() => {
    if (INITIAL_RESET_TOKEN) {
      window.history.replaceState({}, '', window.location.pathname)
    }
  }, [])

  // Verify a stored token against the backend; drop it if it is no
  // longer valid (expired account/session) instead of trusting cache.
  useEffect(() => {
    if (!token) return undefined
    let cancelled = false
    fetchMe(token)
      .then((freshUser) => {
        if (cancelled) return
        setUser(freshUser)
        storeUser(freshUser)
      })
      .catch(() => {
        if (cancelled) return
        clearAuth()
        setToken(null)
        setUser(null)
      })
    return () => {
      cancelled = true
    }
  }, [token])

  function handleLoginSuccess(data, remember) {
    storeAuth(data.access_token, data.user, remember)
    setToken(data.access_token)
    setUser(data.user)
    setLoginNotice(null)
    setView('home')
  }

  function handleSignupSuccess(data) {
    // Registration goes straight to the protected profile-setup step.
    storeAuth(data.access_token, data.user, true)
    setToken(data.access_token)
    setUser(data.user)
    setView('setup')
  }

  function handleProfileDone(updatedUser) {
    setUser(updatedUser)
    storeUser(updatedUser)
    setView('home')
  }

  async function handleLogout() {
    // Secure logout: revoke the token server-side first (best effort),
    // then always clear the local session.
    if (token) {
      try {
        await apiLogout(token)
      } catch {
        // Token may already be expired/revoked — local clear still applies.
      }
    }
    clearAuth()
    setToken(null)
    setUser(null)
    setView('home')
  }

  // Student-dashboard guard: workspace sections need a logged-in student.
  function requireAuth(event) {
    if (user) return true
    event?.preventDefault()
    setLoginNotice('Please log in to access your student dashboard.')
    setView('login')
    return false
  }

  function goSetup() {
    setView(token ? 'setup' : 'login')
  }

  const goHome = () => setView('home')

  if (view === 'login') {
    return (
      <LoginPage
        onSuccess={handleLoginSuccess}
        onGoSignup={() => setView('signup')}
        onBackHome={goHome}
        onForgot={() => setView('forgot')}
        initialNotice={loginNotice}
      />
    )
  }

  if (view === 'forgot') {
    return (
      <ForgotPasswordPage
        onBackHome={goHome}
        onGoLogin={() => setView('login')}
      />
    )
  }

  if (view === 'reset') {
    return (
      <ResetPasswordPage
        token={INITIAL_RESET_TOKEN}
        onSuccess={(message) => {
          setLoginNotice(message)
          setView('login')
        }}
        onBackHome={goHome}
      />
    )
  }

  if (view === 'signup') {
    return (
      <SignupPage
        onSuccess={handleSignupSuccess}
        onGoLogin={() => setView('login')}
        onBackHome={goHome}
      />
    )
  }

  if (view === 'setup') {
    // Protected view: reachable only with a valid session token.
    if (!token) {
      return (
        <LoginPage
          onSuccess={handleLoginSuccess}
          onGoSignup={() => setView('signup')}
          onBackHome={goHome}
          onForgot={() => setView('forgot')}
          initialNotice={loginNotice}
        />
      )
    }
    return (
      <ProfileSetupPage
        user={user}
        token={token}
        onDone={handleProfileDone}
        onSkip={goHome}
        onBackHome={goHome}
      />
    )
  }

  return (
    <Navbar
      user={user}
      onLogin={() => setView('login')}
      onSignup={() => setView('signup')}
      onLogout={handleLogout}
      onSetupProfile={goSetup}
      onProtectedLink={(event) => requireAuth(event)}
    >
      <main>
        <Hero
          onExploreProjects={(e) => requireAuth(e)}
          onMeetAssistant={(e) => requireAuth(e)}
        />
        {user && (
          <section className="welcome-banner" aria-label="Your student profile">
            <div>
              <h2>Welcome{user.name ? `, ${user.name.split(' ')[0]}` : ''}!</h2>
              <p>
                {user.account_type
                  ? `${ACCOUNT_LABELS[user.account_type] || user.account_type}` +
                    (user.level ? ` · ${LEVEL_LABELS[user.level] || user.level} level` : '')
                  : 'Complete your student profile so recommendations match your level.'}
                {user.interests?.length > 0 &&
                  ` Interests: ${user.interests
                    .map((i) => INTEREST_LABELS[i] || i)
                    .join(', ')}.`}
              </p>
            </div>
            {!user.account_type && (
              <button type="button" className="button button-secondary" onClick={goSetup}>
                Set up my profile
              </button>
            )}
          </section>
        )}
        <FeatureGrid />
        {user ? (
          <>
            <ProjectRecommendations />
            <Tutorials />
            <AiAssistant />
          </>
        ) : (
          <section className="welcome-banner login-wall" aria-label="Student dashboard (protected)">
            <div>
              <h2>Your student dashboard awaits</h2>
              <p>
                Log in (or create a free account) to use Project Discovery,
                Tutorials, and the AI Assistant — your profile and personal
                data stay private to your account.
              </p>
            </div>
            <div className="login-wall-actions">
              <button type="button" className="button button-primary" onClick={() => setView('login')}>
                Login
              </button>
              <button type="button" className="button button-secondary" onClick={() => setView('signup')}>
                Create account
              </button>
            </div>
          </section>
        )}
        <BackendStatus />
      </main>
      <footer className="footer">
        <p>SkillNova AI — Discover. Learn. Build. Upgrade.</p>
      </footer>
    </Navbar>
  )
}

export default App
