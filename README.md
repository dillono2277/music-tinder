# Music Tinder

## React frontend

Start FastAPI from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python -m uvicorn backend.main:app
```

In a second terminal, run the frontend and open the local URL Vite prints.

```powershell
cd frontend
npm ci
npm run dev
```

Vite forwards `/api` requests to FastAPI on port 8000. Search for artists or
pick genres, then choose **Get recommendations**. Use the audio controls
to play a Deezer preview. Refreshing returns to the preference form.
Submitting it starts a new session and clears the shared queue and history.

## Backend

FastAPI prototype for one local listener. Preferences, queued tracks, artist
weights and swipe history live in one Python process. Run one worker. Restarting
the server or successfully posting new preferences resets the session.

## Run locally

From the repo root in PowerShell with Python 3.11, run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn backend.main:app
```

Open [interactive API docs](http://127.0.0.1:8000/docs) or use a second
PowerShell terminal. The example starts a session, retrieves the current
track, likes it and displays the next track.

```powershell
$base = 'http://127.0.0.1:8000'
Invoke-RestMethod "$base/genres"
Invoke-RestMethod "$base/artists/search?q=Daft%20Punk"
Invoke-RestMethod "$base/preferences" -Method Post -ContentType 'application/json' -Body '{"artist_ids":[27],"genre_ids":[152]}'
$song = Invoke-RestMethod "$base/recommendations/next"
$song
if ($song) {
    $feedback = @{track_id=$song.id; action='like'} | ConvertTo-Json
    Invoke-RestMethod "$base/swipe" -Method Post -ContentType 'application/json' -Body $feedback
    Invoke-RestMethod "$base/songs/liked"
}
```

## API behavior

- Discover artists with `GET /genres/{id}/artists`, `GET /artists/search?q=...`
  and `GET /artists/{id}/related`. Track search uses `GET /tracks/search?q=...`.
  These lists accept `index` (zero-based offset) and `limit` (1–50).
- `POST /preferences` accepts up to ten positive artist IDs and ten positive
  genre IDs. Include at least one ID. `GET /preferences` returns the selection.
- `GET /recommendations/next` returns the current song until you swipe.
  `GET /recommendations/queue` includes that song first.
- `POST /swipe` accepts `like`, `dislike`, `skip` or `already_heard` and
  returns the next song. Stale track IDs return 409. Inspect history with
  `GET /songs/liked`, `GET /songs/disliked` and `GET /songs/already-heard`.
- An empty queue returns `null` for the current song. Use
  `POST /recommendations/generate` to retry or top up without losing history.
  Upstream failures can return 502. If an automatic refill fails, the swipe
  still counts and remaining tracks stay available.

## Discovery

Related artists and genre matches contribute to a combined artist score.
The backend samples artists and mixes top tracks, random album cuts and
radio results. It filters missing or malformed preview URLs, unreadable tracks,
duplicates and previously swiped IDs. Weighted selection avoids consecutive
tracks from the same artist when alternatives exist. Likes and dislikes adjust
future batches within a bounded range. Skips and already-heard marks are neutral.

Batches target 30 tracks. A swipe below five remaining triggers a synchronous
refill. If it adds fewer than five songs, automatic retries pause to avoid
repeated requests for an exhausted catalog. Onboarding and refills may take
several seconds. Preview playback depends on Deezer availability and region.
Verify Deezer's permitted usage before public deployment.

## Offline tests

```powershell
.\.venv\Scripts\python -m pip install -e ".[test]"
.\.venv\Scripts\python -m pytest -q
```

The original CLI demo is available with `python -m backend.cli` or
`music-tinder` after package installation.
