"""Run with python -m uvicorn backend.main:app (one worker)."""

from threading import Lock
from typing import Annotated

from fastapi import FastAPI, Path, Query
from fastapi.responses import JSONResponse

from . import deezer
from .preferences import Preferences, Swipe
from .recommendation_queue import Session, SessionConflict

app = FastAPI(title="Music Tinder")
session = Session()
lock = Lock()

Limit = Annotated[int, Query(ge=1, le=50)]
Index = Annotated[int, Query(ge=0)]
Search = Annotated[str, Query(min_length=1, max_length=150, pattern=r"\S")]
ResourceId = Annotated[int, Path(gt=0)]


@app.exception_handler(deezer.DeezerError)
async def upstream_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=502)


@app.exception_handler(SessionConflict)
async def session_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.get("/genres")
def genres():
    return [genre for genre in deezer.get_genres() if genre.get("id")]


@app.get("/genres/{genre_id}/artists")
def genre_artists(genre_id: ResourceId, limit: Limit = 10, index: Index = 0):
    return deezer.get_genre_artists(genre_id, limit, index)


@app.get("/artists/search")
def artists(q: Search, limit: Limit = 10, index: Index = 0):
    return deezer.search_artists(q.strip(), limit, index)


@app.get("/tracks/search")
def tracks(q: Search, limit: Limit = 10, index: Index = 0):
    return deezer.search_tracks(q.strip(), limit, index)


@app.get("/artists/{artist_id}/related")
def related(artist_id: ResourceId, limit: Limit = 5, index: Index = 0):
    return deezer.get_related_artists(artist_id, limit, index)


@app.post("/preferences")
def onboard(preferences: Preferences):
    global session
    with lock:
        replacement = Session(preferences)
        replacement.refill()
        session = replacement
        return preferences


@app.get("/preferences")
def preferences():
    with lock:
        return session.preferences


@app.post("/recommendations/generate")
def generate():
    with lock:
        session.refill()
        return list(session.queue)


@app.get("/recommendations/next")
def next_song():
    with lock:
        return session.current()


@app.get("/recommendations/queue")
def queue():
    with lock:
        return list(session.queue)


@app.post("/swipe")
def swipe(feedback: Swipe):
    with lock:
        return session.swipe(feedback)


@app.get("/songs/liked")
def liked():
    with lock:
        return session.history["like"].copy()


@app.get("/songs/disliked")
def disliked():
    with lock:
        return session.history["dislike"].copy()


@app.get("/songs/already-heard")
def already_heard():
    with lock:
        return session.history["already_heard"].copy()
