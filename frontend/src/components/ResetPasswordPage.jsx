import { useState } from 'react'
import { resetPassword } from '../services/api'
import AuthShell from './AuthShell'
import PasswordField from './PasswordField'
import { getPasswordHints } from '../utils/passwordHints'

/**
 * Step 2 of password reset: reached from the emailed link
 * (`/?reset_token=...`). The token is single-use and expires after
 * 30 minutes (enforced by the backend). On success the app returns to
 * Login with a notice — all old sessions are signed out server-side.
 */
function ResetPasswordPage({ token, onSuccess, onBackHome }) {
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  const hints = getPasswordHints(newPassword)
  const showMismatch = confirmPassword.length > 0 && confirmPassword !== newPassword

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)

    if (hints.some((h) => !h.ok)) {
      setError('Your new password does not meet the requirements below.')
      return
    }
    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setIsLoading(true)
    try {
      const data = await resetPassword(token, newPassword, confirmPassword)
      onSuccess(data.message)
    } catch (err) {
      setError(err.message || 'Could not reset your password. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Choose a new password for your SkillNova AI account."
      onBackHome={onBackHome}
    >
      {!token ? (
        <p className="auth-error" role="alert">
          This reset link is missing its token. Please request a new
          password reset link from the login page.
        </p>
      ) : (
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <PasswordField
            id="reset-new-password"
            label="New password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            autoComplete="new-password"
            placeholder="Create a new password"
          />
          <ul className="password-hints" aria-label="Password requirements">
            {hints.map((hint) => (
              <li key={hint.label} className={hint.ok ? 'hint-ok' : undefined}>
                {hint.ok ? '✓' : '•'} {hint.label}
              </li>
            ))}
          </ul>

          <PasswordField
            id="reset-confirm-password"
            label="Confirm new password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            autoComplete="new-password"
            placeholder="Repeat your new password"
          />
          {showMismatch && (
            <p className="auth-field-error" role="alert">Passwords do not match.</p>
          )}

          {error && <p className="auth-error" role="alert">{error}</p>}

          <button type="submit" className="button button-primary auth-submit" disabled={isLoading}>
            {isLoading ? 'Resetting…' : 'Reset password'}
          </button>
        </form>
      )}
    </AuthShell>
  )
}

export default ResetPasswordPage
