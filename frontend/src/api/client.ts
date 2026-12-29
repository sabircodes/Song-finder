export type Health = { database: boolean; redis: boolean; worker: boolean }

export async function getHealth(): Promise<Health> {
  const res = await fetch('/api/health')
  if (!res.ok) throw new Error(`API returned ${res.status}`)
  return res.json()
}
