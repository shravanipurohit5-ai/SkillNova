import { useState } from 'react'
import { updateProfile } from '../../services/api'
import { INTEREST_LABELS } from '../../utils/studentLabels'

const ACCOUNT_TYPES = [
  { value: 'school', title: 'School Student', description: 'Class 6–12, learning programming fundamentals' },
  { value: 'college', title: 'College Student', description: 'Degree or diploma student building skills' },
  { value: 'engineering', title: 'Engineering Student', description: 'B.Tech / BE or related engineering programmes' },
]
const LEVELS = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
]
const INTEREST_OPTIONS = Object.entries(INTEREST_LABELS).map(([value, label]) => ({ value, label }))

function ProfilePage({ user, token, onUserUpdated }) {
  const [name, setName] = useState(user?.name || '')
  const [accountType, setAccountType] = useState(user?.account_type || '')
  const [level, setLevel] = useState(user?.level || '')
  const [interests, setInterests] = useState(user?.interests || [])
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [isSaving, setIsSaving] = useState(false)

  function toggleInterest(value) {
    setInterests((prev) =>
      prev.includes(value) ? prev.filter((i) => i !== value) : [...prev, value],
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    if (!name.trim()) {
      setError('Full name must not be blank.')
      return
    }
    setIsSaving(true)
    try {
      const updated = await updateProfile(token, {
        name: name.trim(),
        ...(accountType ? { account_type: accountType } : {}),
        ...(level ? { level } : {}),
        interests,
      })
      onUserUpdated(updated)
      setNotice('Profile saved.')
    } catch (err) {
      setError(err.message || 'Could not save your profile.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>Profile</h1>
        <p className="dash-muted" style={{ marginTop: '0.4rem' }}>
          Your account email is{' '}
          <strong style={{ color: 'var(--text)' }}>{user?.email}</strong> (used to
          log in). Your projects and profile are private to this account.
        </p>

        <form className="auth-form" onSubmit={handleSubmit} noValidate style={{ marginTop: '1.4rem' }}>
          <label htmlFor="profile-name">
            Full name
            <input
              id="profile-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoComplete="name"
              required
            />
          </label>

          <fieldset className="profile-fieldset">
            <legend>I am a…</legend>
            <div className="profile-options">
              {ACCOUNT_TYPES.map((option) => (
                <label key={option.value} className="profile-option">
                  <input
                    type="radio"
                    name="profile-account-type"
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

          {notice && <p className="auth-notice" role="status">{notice}</p>}
          {error && <p className="auth-error" role="alert">{error}</p>}

          <button type="submit" className="button button-primary auth-submit" disabled={isSaving} style={{ width: 'auto', padding: '0.8rem 1.8rem' }}>
            {isSaving ? 'Saving…' : 'Save Profile'}
          </button>
        </form>
      </section>
    </div>
  )
}

export default ProfilePage
