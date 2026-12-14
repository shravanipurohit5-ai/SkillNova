import { useState } from 'react'
import { updateProfile } from '../services/api'
import AuthShell from './AuthShell'

const ACCOUNT_TYPES = [
  {
    value: 'school',
    title: 'School Student',
    description: 'Class 6–12, learning programming fundamentals',
  },
  {
    value: 'college',
    title: 'College Student',
    description: 'Degree or diploma student building skills',
  },
  {
    value: 'engineering',
    title: 'Engineering Student',
    description: 'B.Tech / BE or related engineering programmes',
  },
]

const LEVELS = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
]

const INTEREST_OPTIONS = [
  { value: 'python', label: 'Python' },
  { value: 'ai', label: 'AI' },
  { value: 'ml', label: 'ML' },
  { value: 'web', label: 'Web' },
  { value: 'android', label: 'Android' },
  { value: 'java', label: 'Java' },
]

/**
 * Post-registration student profile: account type, level, interests.
 * Protected route — requires the JWT issued at sign-up (enforced by the
 * backend /auth/me/profile endpoint, and by App routing on the client).
 */
function ProfileSetupPage({ user, token, onDone, onSkip, onBackHome }) {
  const [accountType, setAccountType] = useState(user?.account_type || '')
  const [level, setLevel] = useState(user?.level || '')
  const [interests, setInterests] = useState(user?.interests || [])
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  function toggleInterest(value) {
    setInterests((prev) =>
      prev.includes(value) ? prev.filter((i) => i !== value) : [...prev, value],
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)

    if (!accountType) {
      setError('Please select who you are (school, college, or engineering student).')
      return
    }
    if (!level) {
      setError('Please select your level (Beginner, Intermediate, or Advanced).')
      return
    }
    if (interests.length === 0) {
      setError('Please pick at least one interest — you can change these later.')
      return
    }
    if (!token) {
      setError('Your session has expired. Please log in again.')
      return
    }

    setIsLoading(true)
    try {
      const updated = await updateProfile(token, {
        account_type: accountType,
        level,
        interests,
      })
      onDone(updated)
    } catch (err) {
      setError(err.message || 'Could not save your profile. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthShell
      title={`Hi${user?.name ? ` ${user.name.split(' ')[0]}` : ''} — set up your profile`}
      subtitle="This helps SkillNova recommend projects at the right level for you."
      onBackHome={onBackHome}
    >
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <fieldset className="profile-fieldset">
          <legend>I am a…</legend>
          <div className="profile-options">
            {ACCOUNT_TYPES.map((option) => (
              <label key={option.value} className="profile-option">
                <input
                  type="radio"
                  name="account-type"
                  value={option.value}
                  checked={accountType === option.value}
                  onChange={() => setAccountType(option.value)}
                />
                <span className="profile-option-title">{option.title}</span>
                <span className="profile-option-desc">{option.description}</span>
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset className="profile-fieldset">
          <legend>My level</legend>
          <div className="profile-levels" role="radiogroup" aria-label="Level">
            {LEVELS.map((option) => (
              <button
                key={option.value}
                type="button"
                role="radio"
                aria-checked={level === option.value}
                className={level === option.value ? 'level-pill level-pill-selected' : 'level-pill'}
                onClick={() => setLevel(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
        </fieldset>

        <fieldset className="profile-fieldset">
          <legend>My interests</legend>
          <div className="interest-chips">
            {INTEREST_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                aria-pressed={interests.includes(option.value)}
                className={
                  interests.includes(option.value)
                    ? 'interest-chip interest-chip-selected'
                    : 'interest-chip'
                }
                onClick={() => toggleInterest(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
        </fieldset>

        {error && <p className="auth-error" role="alert">{error}</p>}

        <button type="submit" className="button button-primary auth-submit" disabled={isLoading}>
          {isLoading ? 'Saving…' : 'Continue to SkillNova'}
        </button>

        <button type="button" className="auth-skip" onClick={onSkip}>
          Skip for now
        </button>
      </form>
    </AuthShell>
  )
}

export default ProfileSetupPage
