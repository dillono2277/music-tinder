import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  AudioLines,
  Compass,
  Heart,
  History,
  ListMusic,
  SkipForward,
  SlidersHorizontal,
  X,
  CircleCheck,
} from 'lucide-react'
import { api, type Song } from './api'
import { Preferences, type Selection } from './Preferences'
import './style.css'

// Each button sends its action value to POST /swipe.
const actions = [
  { label: 'Dislike', icon: X, action: 'dislike' },
  { label: 'Already heard', icon: CircleCheck, action: 'already_heard' },
  { label: 'Skip', icon: SkipForward, action: 'skip' },
  { label: 'Like', icon: Heart, action: 'like' },
]

// The backend exposes a history endpoint for each reaction except skip.
const categories = ['liked', 'disliked', 'already-heard']

// History and the upcoming queue share the same song layout.
function Rows({ songs }: { songs: Song[] }) {
  return (
    <section>
      {songs.map((song) => (
        <div className="row" key={song.id}>
          {song.cover && <img className="cover" src={song.cover} alt="" loading="lazy" />}
          <div>
            <strong>{song.title}</strong>
            <span>{song.artist}</span>
          </div>
          <span className="genre">{song.album}</span>
        </div>
      ))}
    </section>
  )
}

function Player({
  song,
  busy,
  react,
}: {
  song: Song
  busy: boolean
  react: (action: string) => void
}) {
  // App keys the player by song ID so each new preview starts with a fresh error state.
  const [failed, setFailed] = useState(false)

  return (
    <section className="player">
      {song.cover ? (
        <img className="cover" src={song.cover} alt="" />
      ) : (
        <AudioLines size={100} />
      )}
      <div className="details">
        <span className="badge">Source · {song.source}</span>
        <div aria-live="polite">
          <h2>{song.title}</h2>
          <div className="artist">{song.artist}</div>
        </div>
        {song.album && <span>{song.album}</span>}

        <audio
          controls
          preload="metadata"
          src={song.preview}
          onError={() => setFailed(true)}
        />
        {failed && <p role="status">Preview unavailable. Try another song.</p>}

        <div className="actions">
          {actions.map(({ label, icon: Icon, action }) => (
            <button key={action} disabled={busy} onClick={() => react(action)}>
              <Icon />
              {label}
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}

function App() {
  const [selection, setSelection] = useState<Selection>()
  const [page, setPage] = useState<'preferences' | 'discover' | 'history'>('preferences')

  const [queue, setQueue] = useState<Song[]>([])
  const [history, setHistory] = useState<Song[]>([])
  const [category, setCategory] = useState('liked')

  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [expanded, setExpanded] = useState(false)

  // The API includes the current song at the front of the queue.
  const [current, ...upcoming] = queue

  // The status message doubles as a flag to disable controls during requests.
  async function run(message: string, request: () => Promise<void>) {
    setBusy(message)
    setError('')

    try {
      await request()
    } catch (error) {
      setError((error as Error).message)
    } finally {
      setBusy('')
    }
  }

  async function discover() {
    setQueue(await api<Song[]>('/recommendations/queue'))
    setPage('discover')
  }

  function start(next: Selection) {
    // Wait for FastAPI to accept the new session before clearing the previous queue.
    run('Building your queue. This can take a few seconds…', async () => {
      await api('/preferences', {
        artist_ids: next.artists.map((a) => a.id),
        genre_ids: next.genres.map((g) => g.id),
      })

      setSelection(next)
      setQueue([])
      setExpanded(false)
      setPage('discover')
      await discover()
    })
  }

  function swipe(action: string) {
    run('Updating your queue…', async () => {
      const next = await api<Song | null>('/swipe', { track_id: current.id, action })

      // Show the next song immediately, then fetch the full queue after any automatic refill.
      setQueue(next ? [next] : [])
      await discover()
    })
  }

  function showHistory(group: string) {
    run('Loading history…', async () => {
      setHistory(await api<Song[]>('/songs/' + group))
      setCategory(group)
      setPage('history')
    })
  }

  return (
    <>
      <header>
        <div className="bar">
          <strong className="brand">
            <AudioLines size={32} strokeWidth={3} />
            SoundSwipe
          </strong>

          {/* Navigation becomes available after the first successful preference submission. */}
          {selection && (
            <>
              <nav>
                <button
                  disabled={!!busy}
                  aria-pressed={page === 'discover'}
                  onClick={() => run('Loading queue…', discover)}
                >
                  <Compass />
                  Discover
                </button>
                <button
                  disabled={!!busy}
                  aria-pressed={page === 'history'}
                  onClick={() => showHistory(category)}
                >
                  <History />
                  History
                </button>
              </nav>
              <button
                disabled={!!busy}
                className="settings"
                aria-label="Preferences"
                onClick={() => {
                  setPage('preferences')
                  setError('')
                }}
              >
                <SlidersHorizontal />
                <span>Preferences</span>
              </button>
            </>
          )}
        </div>
      </header>

      <main>
        {busy && <p role="status">{busy}</p>}
        {error && (
          <div role="alert">
            {error}
            {page === 'discover' && (
              <button onClick={() => run('Loading queue…', discover)}>Reload queue</button>
            )}
          </div>
        )}

        {page === 'preferences' && (
          <Preferences
            initial={selection ?? { artists: [], genres: [] }}
            busy={!!busy}
            onStart={start}
          />
        )}

        {page === 'history' && (
          <>
            <h1>History</h1>
            <div className="choices">
              {categories.map((group) => (
                <button
                  key={group}
                  disabled={!!busy}
                  aria-pressed={category === group}
                  onClick={() => showHistory(group)}
                >
                  {group.replace('-', ' ')}
                </button>
              ))}
            </div>
            {history.length ? <Rows songs={history} /> : <p>No songs here yet.</p>}
          </>
        )}

        {page === 'discover' && (
          <>
            <h1>Discover</h1>
            {current ? (
              <Player key={current.id} song={current} busy={!!busy} react={swipe} />
            ) : (
              !busy &&
              !error && (
                <section className="empty">
                  <h2>No songs in the queue</h2>
                  <button
                    onClick={() =>
                      run('Finding more songs…', async () => {
                        setQueue(await api<Song[]>('/recommendations/generate', {}))
                      })
                    }
                  >
                    Find more songs
                  </button>
                </section>
              )
            )}

            {upcoming.length > 0 && (
              <>
                <div className="heading queue">
                  <h3>
                    <ListMusic />
                    Up next
                  </h3>
                  {upcoming.length > 3 && (
                    <button onClick={() => setExpanded(!expanded)}>
                      {expanded ? 'Show less' : 'View all (' + upcoming.length + ')'}
                    </button>
                  )}
                </div>
                <Rows songs={expanded ? upcoming : upcoming.slice(0, 3)} />
              </>
            )}
          </>
        )}
      </main>
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
