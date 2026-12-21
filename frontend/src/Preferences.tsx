import { useEffect, useState } from 'react'
import { Search, X } from 'lucide-react'
import { api, type Choice } from './api'

export type Selection = { artists: Choice[]; genres: Choice[] }

// Match by ID because separate searches can return new objects for the same artist.
function toggle(items: Choice[], item: Choice) {
  return items.some((i) => i.id === item.id)
    ? items.filter((i) => i.id !== item.id)
    : [...items, item]
}

export function Preferences({
  initial,
  busy,
  onStart,
}: {
  initial: Selection
  busy: boolean
  onStart: (selection: Selection) => void
}) {
  // Keep edits local until the listener starts a new session.
  const [artists, setArtists] = useState(initial.artists)
  const [genres, setGenres] = useState(initial.genres)

  const [options, setOptions] = useState<Choice[]>([])
  const [genreStatus, setGenreStatus] = useState('Loading genres…')

  const [query, setQuery] = useState('')
  const [results, setResults] = useState<Choice[]>([])
  const [searchStatus, setSearchStatus] = useState('')

  // Load genres when the form opens and reuse this request for retries.
  async function loadGenres() {
    setGenreStatus('Loading genres…')
    try {
      const list = await api<Choice[]>('/genres')
      setOptions(list)
      setGenreStatus(list.length ? '' : 'No genres available.')
    } catch (error) {
      setGenreStatus((error as Error).message)
    }
  }

  useEffect(() => {
    void loadGenres()
  }, [])

  // Only replace the search results so artists picked in earlier searches stay selected.
  async function search() {
    setResults([])
    setSearchStatus('Searching…')
    try {
      const matches = await api<Choice[]>(
        '/artists/search?q=' + encodeURIComponent(query.trim()),
      )
      setResults(matches)
      setSearchStatus(matches.length ? '' : 'No artists found. Try another name.')
    } catch (error) {
      setSearchStatus((error as Error).message)
    }
  }

  const searching = searchStatus === 'Searching…'

  return (
    <section className="onboarding">
      <h1>Which artists or genres do you like?</h1>
      <p>Pick at least one to get recommendations. Choose up to 10 of each.</p>

      <fieldset disabled={busy}>
        <h3>Artists</h3>
        <form
          onSubmit={(event) => {
            event.preventDefault()
            void search()
          }}
        >
          <input
            type="search"
            aria-label="Artist name"
            placeholder="Search for an artist"
            maxLength={150}
            value={query}
            disabled={searching}
            onChange={(event) => {
              setQuery(event.target.value)
              setResults([])
              setSearchStatus('')
            }}
          />
          <button disabled={!query.trim() || searching}>
            <Search />
            Search
          </button>
        </form>

        {searchStatus && <p role="status">{searchStatus}</p>}

        <div className="choices">
          {artists.map((item) => (
            <button
              key={item.id}
              aria-pressed="true"
              onClick={() => setArtists(toggle(artists, item))}
            >
              {item.name}
              <X />
            </button>
          ))}

          {/* Selected artists already have a removal button above. */}
          {results
            .filter((item) => !artists.some((a) => a.id === item.id))
            .map((item) => (
              <button
                key={item.id}
                disabled={artists.length >= 10}
                onClick={() => setArtists(toggle(artists, item))}
              >
                {item.name}
              </button>
            ))}
        </div>

        <h3>Genres</h3>
        {genreStatus && (
          <p role="status">
            {genreStatus}
            {genreStatus !== 'Loading genres…' && <button onClick={loadGenres}>Retry</button>}
          </p>
        )}
        <div className="choices">
          {/* At the API limit, keep selected genres clickable so they can be removed. */}
          {options.map((item) => {
            const selected = genres.some((g) => g.id === item.id)
            return (
              <button
                key={item.id}
                aria-pressed={selected}
                disabled={!selected && genres.length >= 10}
                onClick={() => setGenres(toggle(genres, item))}
              >
                {item.name}
              </button>
            )
          })}
        </div>

        <p>Starting a new session clears the previous queue and history.</p>
        <button
          className="save"
          disabled={!artists.length && !genres.length}
          onClick={() => onStart({ artists, genres })}
        >
          {busy ? 'Finding songs…' : 'Get recommendations'}
        </button>
      </fieldset>
    </section>
  )
}
