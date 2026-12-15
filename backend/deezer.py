"""Small client for the public Deezer API."""

import requests

BASE_URL = "https://api.deezer.com"


def deezer_request(endpoint, **params):
    response = requests.get(BASE_URL + endpoint, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if "error" in data:
        raise RuntimeError(data["error"])

    return data


def search_artists(query, limit=10):
    return deezer_request("/search/artist", q=query, limit=limit)["data"]


def search_tracks(query, limit=10):
    return deezer_request("/search", q=query, limit=limit)["data"]


def get_artist(artist_id):
    return deezer_request(f"/artist/{artist_id}")


def get_related_artists(artist_id, limit=5):
    return deezer_request(f"/artist/{artist_id}/related", limit=limit)["data"]


def get_top_tracks(artist_id, limit=10):
    return deezer_request(f"/artist/{artist_id}/top", limit=limit)["data"]


def get_artist_radio(artist_id, limit=20):
    return deezer_request(f"/artist/{artist_id}/radio", limit=limit)["data"]


def get_track(track_id):
    return deezer_request(f"/track/{track_id}")


def get_album(album_id):
    return deezer_request(f"/album/{album_id}")


def get_genres():
    return deezer_request("/genre")["data"]


def get_genre_artists(genre_id, limit=10):
    return deezer_request(f"/genre/{genre_id}/artists", limit=limit)["data"]
