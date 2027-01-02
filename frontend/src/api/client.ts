export type Song = {
  id: number
  title: string
  artist: string
  license: string
  source_url: string | null
}

// [second in the clip, second in the song]
export type Point = [number, number]

export type Match = {
  song: Song
  score: number
  votes_needed: number
  position_seconds: number
  matching_points: Point[]
  other_points: Point[]
}

export type NoMatch = { song: null; score: number; votes_needed: number }

export type Result = Match | NoMatch

async function read(res: Response) {
  if (res.ok) return res.json()
  // The API explains problems in "detail". A proxy error has no JSON at all.
  const body = await res.json().catch(() => null)
  const detail = typeof body?.detail === 'string' ? body.detail : null
  throw new Error(detail ?? 'The server is not answering. Please try again.')
}

export async function recognize(clip: Blob): Promise<Result> {
  const form = new FormData()
  form.append('clip', clip)
  return read(await fetch('/api/recognize', { method: 'POST', body: form }))
}

export async function getSongs(): Promise<Song[]> {
  return read(await fetch('/api/songs'))
}

type SongStatus = 'pending' | 'ready' | 'failed'

export async function addSong(
  form: FormData,
  adminKey: string,
): Promise<{ status: SongStatus; job_id: string | null }> {
  const headers = { 'X-Admin-Key': adminKey }
  return read(await fetch('/api/songs', { method: 'POST', body: form, headers }))
}

export async function getJob(id: string): Promise<{ song: SongStatus }> {
  return read(await fetch(`/api/jobs/${id}`))
}
