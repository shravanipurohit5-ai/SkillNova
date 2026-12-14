import { useState } from 'react'
import { signup } from '../services/api'
import AuthShell from './AuthShell'
import PasswordField from './PasswordField'
import { MailIcon, UserIcon } from './AuthIcons'
import { getPasswordHints } from '../utils/passwordHints'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function SignupPage({ onSuccess, onGoLogin, onBackHome }) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  const hints = getPasswordHints(password)
  const showMismatch = confirmPassword.length > 0 && confirmPassword !== password

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)

    if (!name.trim()) {
      setError('Please enter your full name.')
      return
    }
    if (!EMAIL_RE.test(email.trim())) {
      setError('Please enter a valid email address.')
      return
    }
    if (hints.some((h) => !h.ok)) {
      setError('Your password does not meet the requirements below.')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    setIsLoading(true)
    try {
      const data = await signup({
        name: name.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
      })
      onSuccess(data)
    } catch (err) {
      setError(err.message || 'Sign up failed. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthShell title="Create Account" onBackHome={onBackHome} minimal>
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <label htmlFor="signup-name">
          Full name
          <span className="input-icon-wrap">
            <span className="input-icon" aria-hidden="true">
              <UserIcon />
            </span>
            <input
              id="signup-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Asha Patil"
              autoComplete="name"
              required
            />
          </span>
        </label>

        <label htmlFor="signup-email">
          Email address
          <span className="input-icon-wrap">
            <span className="input-icon" aria-hidden="true">
              <MailIcon />
            </span>
            <input
              id="signup-email"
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
          id="signup-password"
          label="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="new-password"
          placeholder="Create a password"
        />
        <ul className="password-hints" aria-label="Password requirements">
          {hints.map((hint) => (
            <li key={hint.label} className={hint.ok ? 'hint-ok' : undefined}>
              {hint.ok ? '✓' : '•'} {hint.label}
            </li>
          ))}
        </ul>

        <PasswordField
          id="signup-confirm"
          label="Confirm password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          autoComplete="new-password"
          placeholder="Repeat your password"
        />
        {showMismatch && (
          <p className="auth-field-error" role="alert">Passwords do not match.</p>
        )}

        {error && <p className="auth-error" role="alert">{error}</p>}

        <button type="submit" className="button button-primary auth-submit" disabled={isLoading}>
          {isLoading ? 'Creating account…' : 'Create Account'}
        </button>
      </form>

      <p className="auth-switch">
        Already have an account?{' '}
        <a
          href="#"
          className="auth-link-button"
          onClick={(event) => {
            event.preventDefault()
            onGoLogin()
          }}
        >
          Login
        </a>
      </p>
    </AuthShell>
  )
}

export default SignupPage
