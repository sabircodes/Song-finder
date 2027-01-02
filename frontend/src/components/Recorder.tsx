import { useEffect, useRef, useState } from 'react'

const SECONDS = 5

// Browsers clean up voices by default. That removes music, so switch it all off.
const MUSIC_SETTINGS = { echoCancellation: false, noiseSuppression: false, autoGainControl: false }

function explain(error: unknown) {
  const name = error instanceof DOMException ? error.name : ''
  if (name === 'NotAllowedError') return 'Microphone access is blocked. Allow it in your browser, or try a sample.'
  if (name === 'NotFoundError') return 'No microphone was found. Try a sample instead.'
  return 'The microphone could not be used. Try a sample instead.'
}

type Props = { onClip: (clip: Blob) => void; onError: (message: string) => void }

export default function Recorder({ onClip, onError }: Props) {
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null)
  const stop = useRef<() => void>(undefined)

  // Turn the microphone off if the page closes this component
  useEffect(() => () => stop.current?.(), [])

  async function listen() {
    setSecondsLeft(SECONDS)
    try {
      // Browsers only offer the microphone on HTTPS pages and on localhost
      if (!navigator.mediaDevices) throw new Error('not available')
      const stream = await navigator.mediaDevices.getUserMedia({ audio: MUSIC_SETTINGS })
      const recorder = new MediaRecorder(stream)
      const parts: Blob[] = []
      const timer = setInterval(() => setSecondsLeft((left) => Math.max((left ?? 1) - 1, 1)), 1000)
      const end = setTimeout(() => recorder.stop(), SECONDS * 1000)

      stop.current = () => {
        clearInterval(timer)
        clearTimeout(end)
        stream.getTracks().forEach((track) => track.stop())
      }
      recorder.ondataavailable = (event) => parts.push(event.data)
      recorder.onstop = () => {
        stop.current?.()
        setSecondsLeft(null)
        onClip(new Blob(parts, { type: recorder.mimeType }))
      }
      recorder.start()
    } catch (error) {
      setSecondsLeft(null)
      onError(explain(error))
    }
  }

  const listening = secondsLeft !== null
  return (
    <button className={listening ? 'listen listening' : 'listen'} onClick={listen} disabled={listening}>
      {listening ? `Listening… ${secondsLeft}` : 'Listen'}
    </button>
  )
}
