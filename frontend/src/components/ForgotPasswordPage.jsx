import { useState } from 'react'
import { forgotPassword } from '../services/api'
import AuthShell from './AuthShell'
import { MailIcon } from './AuthIcons'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

/**
 * Step 1 of password reset: enter the account email. The backend always
 * responds the same way (so it never reveals whether an account exists)
 * and only actually emails a link when a mail backend is configured on
 * the server — this page says exactly that, in both cases.
 */
function ForgotPasswordPage({ onBackHome, onGoLogin }) {
  const [email, setEmail] = useState('')
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setNotice(null)

    if (!EMAIL_RE.test(email.trim())) {
      setError('Please enter a valid email address.')
      return
    }

    setIsLoading(true)
    try {
      const data = await forgotPassword(email.trim())
      if (data.email_configured) {
        setNotice(
          'If an account exists for this email address, a password reset ' +
            'link has been sent. It expires in 30 minutes — please check ' +
            'your inbox (and spam folder).',
        )
      } else {
        setNotice(
          "Password reset emails aren't configured on this server yet, " +
            'so no email was sent. If you have forgotten your password, ' +
            'please contact the SkillNova administrator. Your account ' +
            'itself is unchanged.',
        )
      }
    } catch (err) {
      setError(err.message || 'Could not request a password reset. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthShell
      title="Forgot password?"
      subtitle="Enter the email you registered with and we'll send you a reset link."
      onBackHome={onBackHome}
    >
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <label htmlFor="forgot-email">
          Email address
          <span className="input-icon-wrap">
            <span className="input-icon" aria-hidden="true">
              <MailIcon />
            </span>
            <input
              id="forgot-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </span>
        </label>

        {notice && <p className="auth-notice" role="status">{notice}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}

        <button type="submit" className="button button-primary auth-submit" disabled={isLoading}>
          {isLoading ? 'Sending…' : 'Send reset link'}
        </button>
      </form>

      <p className="auth-switch">
        Remembered it?{' '}
        <button type="button" className="auth-link-button" onClick={onGoLogin}>
          Back to login
        </button>
      </p>
    </AuthShell>
  )
}

export default ForgotPasswordPage
