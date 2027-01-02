import { useEffect, useState } from 'react'
import App from './App'
import AddSongPage from './components/AddSongPage'

/** Two pages: the address ending in #admin shows the form for adding songs. */
export default function Pages() {
  const [hash, setHash] = useState(location.hash)
  useEffect(() => {
    const update = () => setHash(location.hash)
    addEventListener('hashchange', update)
    return () => removeEventListener('hashchange', update)
  }, [])
  return hash === '#admin' ? <AddSongPage /> : <App />
}
