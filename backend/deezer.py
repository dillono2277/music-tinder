"""Requests client for the public Deezer API."""

import requests

BASE_URL = "https://api.deezer.com"


class DeezerError(RuntimeError):
    """Upstream request or response failure."""


def deezer_request(endpoint, **params):
    try:
        response = requests.get(BASE_URL + endpoint, params=params, timeout=6)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise DeezerError(f"Deezer request failed for {endpoint}") from exc

    if not isinstance(payload, dict) or "error" in payload:
        raise DeezerError(f"Invalid Deezer response for {endpoint}")
    return payload


def _items(endpoint, limit, index=0, **params):
    """Read a bounded page. Only send requests to the configured API host."""
    items = []
    while len(items) < limit:
        page = deezer_request(endpoint, limit=limit - len(items), index=index, **params)
        rows = page.get("data")
        if not isinstance(rows, list):
            raise DeezerError(f"Missing Deezer data for {endpoint}")
        items.extend(rows)
        if not rows or not page.get("next"):
            break
        index += len(rows)
    return [row for row in items[:limit] if isinstance(row, dict)]


def search_artists(query, limit=10, index=0):
    return _items("/search/artist", limit, index, q=query)


def search_tracks(query, limit=10, index=0):
    return _items("/search", limit, index, q=query)


def get_artist(artist_id):
    return deezer_request(f"/artist/{artist_id}")


def get_related_artists(artist_id, limit=5, index=0):
    return _items(f"/artist/{artist_id}/related", limit, index)


def get_top_tracks(artist_id, limit=10):
    return _items(f"/artist/{artist_id}/top", limit)


def get_artist_radio(artist_id, limit=20):
    return _items(f"/artist/{artist_id}/radio", limit)


def get_artist_albums(artist_id, limit=15):
    return _items(f"/artist/{artist_id}/albums", limit)


def get_album_tracks(album_id, limit=25):
    return _items(f"/album/{album_id}/tracks", limit)


def get_track(track_id):
    return deezer_request(f"/track/{track_id}")


def get_album(album_id):
    return deezer_request(f"/album/{album_id}")


def get_genres():
    return _items("/genre", 100)


def get_genre_artists(genre_id, limit=10, index=0):
    return _items(f"/genre/{genre_id}/artists", limit, index)
