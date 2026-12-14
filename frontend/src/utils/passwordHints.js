/** Shared password-requirement hints for Sign Up / Reset forms.
 *  Mirrors the backend policy (app/schemas/auth.py) for good UX;
 *  the backend remains authoritative. */
export function getPasswordHints(password) {
  const bytes = new TextEncoder().encode(password).length
  return [
    { ok: password.length >= 8, label: 'At least 8 characters' },
    { ok: /[A-Za-z]/.test(password), label: 'One letter' },
    { ok: /[0-9]/.test(password), label: 'One digit' },
    { ok: bytes <= 72, label: '72 bytes or fewer' },
  ]
}
