import { useState } from 'react'
import { EyeIcon, EyeOffIcon, LockIcon } from './AuthIcons'

/**
 * Labelled password input with a lock icon on the left and a single eye
 * icon inside the field on the right:
 *   eye icon shown      -> password masked with dots (default)
 *   eye-off icon shown  -> password displayed as readable text
 * There is only this one icon button — no separate text toggle.
 * The value itself is never stored here — it only renders it.
 */
function PasswordField({ id, label, value, onChange, autoComplete, placeholder }) {
  const [showPassword, setShowPassword] = useState(false)

  return (
    <span className="password-field">
      <label htmlFor={id}>{label}</label>
      <span className="input-icon-wrap password-input-wrap">
        <span className="input-icon" aria-hidden="true">
          <LockIcon />
        </span>
        <input
          id={id}
          type={showPassword ? 'text' : 'password'}
          value={value}
          onChange={onChange}
          autoComplete={autoComplete}
          placeholder={placeholder}
          required
        />
        <button
          type="button"
          className="password-eye-button"
          aria-label="Show password"
          aria-pressed={showPassword}
          onClick={() => setShowPassword((v) => !v)}
        >
          {showPassword ? <EyeOffIcon /> : <EyeIcon />}
        </button>
      </span>
    </span>
  )
}

export default PasswordField
