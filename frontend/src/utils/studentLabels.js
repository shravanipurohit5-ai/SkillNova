export const ACCOUNT_LABELS = {
  school: 'School Student',
  college: 'College Student',
  engineering: 'Engineering Student',
}

export const LEVEL_LABELS = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
}

export const INTEREST_LABELS = {
  python: 'Python',
  ai: 'AI',
  ml: 'ML',
  web: 'Web',
  android: 'Android',
  java: 'Java',
}

export const STATUS_LABELS = {
  saved: 'Saved',
  in_progress: 'In Progress',
  completed: 'Completed',
}

export function levelToCapitalized(level) {
  return level ? LEVEL_LABELS[level] || null : null
}
