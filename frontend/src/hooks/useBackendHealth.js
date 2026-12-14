import { useCallback, useEffect, useRef, useState } from 'react'
import { fetchHealth } from '../services/api'

/**
 * Checks the FastAPI backend health endpoint on mount (and on demand
 * via `refresh`). Exposes loading / online / offline states so the UI
 * can show progress, success, or a friendly unavailable message.
 */
function useBackendHealth() {
  const [status, setStatus] = useState('loading') // loading | online | offline
  const [health, setHealth] = useState(null)
  const [error, setError] = useState(null)
  const [lastChecked, setLastChecked] = useState(null)
  const controllerRef = useRef(null)

  const refresh = useCallback(async () => {
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller

    setStatus('loading')
    try {
      const data = await fetchHealth(controller.signal)
      if (controller.signal.aborted) return
      setHealth(data)
      setStatus('online')
      setError(null)
      setLastChecked(new Date())
    } catch (err) {
      if (err.name === 'AbortError') return
      setHealth(null)
      setStatus('offline')
      setError(err.message)
      setLastChecked(new Date())
    }
  }, [])

  useEffect(() => {
    refresh()
    return () => controllerRef.current?.abort()
  }, [refresh])

  return {
    status,
    health,
    error,
    lastChecked,
    isLoading: status === 'loading',
    refresh,
  }
}

export default useBackendHealth
