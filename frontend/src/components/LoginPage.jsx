import { useState } from 'react'
import { login } from '../services/api'
import AuthShell from './AuthShell'
import PasswordField from './PasswordField'
import { MailIcon } from './AuthIcons'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function LoginPage({ onSuccess, onGoSignup, onBackHome, onForgot, initialNotice }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(false)
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)

    if (!EMAIL_RE.test(email.trim())) {
      setError('Please enter a valid email address.')
      return
    }
    if (!password) {
      setError('Please enter your password.')
      return
    }

    setIsLoading(true)
    try {
      const data = await login({
        email: email.trim(),
        password,
        remember_me: rememberMe,
      })
      onSuccess(data, rememberMe)
    } catch (err) {
      setError(err.message || 'Login failed. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthShell title="Welcome Back" onBackHome={onBackHome} minimal>
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <label htmlFor="login-email">
          Email address
          <span className="input-icon-wrap">
            <span className="input-icon" aria-hidden="true">
              <MailIcon />
            </span>
            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </span>
        </label>

        <PasswordField
          id="login-password"
          label="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          placeholder="Your password"
        />

        <div className="auth-row">
          <label className="auth-checkbox" htmlFor="login-remember">
            <input
              id="login-remember"
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
            />
            Remember me
          </label>
          <button type="button" className="auth-link-button" onClick={onForgot}>
            Forgot password?
          </button>
        </div>

        {initialNotice && <p className="auth-notice" role="status">{initialNotice}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}

        <button type="submit" className="button button-primary auth-submit" disabled={isLoading}>
          {isLoading ? 'Logging in…' : 'Login'}
        </button>
      </form>

      <p className="auth-switch">
        Don&apos;t have an account?{' '}
        <a
          href="#"
          className="auth-link-button"
          onClick={(event) => {
            event.preventDefault()
            onGoSignup()
          }}
        >
          Create Account
        </a>
      </p>
    </AuthShell>
  )
}

export default LoginPage
