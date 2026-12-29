import { useEffect, useState } from 'react'
import { getHealth, type Health } from '../api/client'

export default function StatusPanel() {
  const [health, setHealth] = useState<Health | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setFailed(true))
  }, [])

  if (failed) return <p>API: not reachable. Is Docker running?</p>
  if (!health) return <p>Checking...</p>

  return (
    <ul>
      <li>API: running</li>
      {Object.entries(health).map(([name, ok]) => (
        <li key={name}>
          {name}: {ok ? 'running' : 'NOT running'}
        </li>
      ))}
    </ul>
  )
}
