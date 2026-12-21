export type Choice = { id: number; name: string }
export type Song = {
  id: number
  title: string
  artist: string
  album: string
  cover: string
  preview: string
  source: string
}

export async function api<T>(path: string, body?: object): Promise<T> {
  const response = await fetch('/api' + path, body && {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('Cannot reach the API. Check that FastAPI is running on port 8000.')
  }
  const data = await response.json()
  if (!response.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed (' + response.status + ')')
  }
  return data
}
