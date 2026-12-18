#Note: review tests.
from unittest.mock import Mock

import pytest
import requests
from fastapi.testclient import TestClient

from backend import deezer, main, recommender
from backend.preferences import Preferences, Swipe
from backend.recommendation_queue import Session


def track(i, artist=10):
    return {
        "id": i, "title": f"Track {i}", "artist": {"id": artist, "name": "Artist"},
        "preview": f"https://audio.example/{i}",
    }


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(requests, "get", unexpected)
    monkeypatch.setattr(main, "session", Session())


def test_paginated_search(monkeypatch):
    get = Mock(side_effect=[
        Mock(json=lambda: {"data": [{"id": 7}], "next": "ignored"}),
        Mock(json=lambda: {"data": [{"id": 8}]}),
    ])
    monkeypatch.setattr(requests, "get", get)
    assert deezer.search_artists("artist", 2, 4) == [{"id": 7}, {"id": 8}]
    get.assert_called_with("https://api.deezer.com/search/artist",
                           params={"index": 5, "limit": 1, "q": "artist"}, timeout=6)


@pytest.mark.parametrize("failure", [
    requests.Timeout(), requests.HTTPError(), {"error": {}}, None, {}, {"data": None},
    ValueError("bad json"),
])
def test_bad_upstream(monkeypatch, failure):
    response = Mock()
    response.json.side_effect = [failure]
    monkeypatch.setattr(requests, "get", Mock(return_value=response))
    assert TestClient(main.app).get("/genres").status_code == 502


@pytest.mark.parametrize("change", [
    {"preview": ""}, {"preview": "file:///music"}, {"preview": "https://["},
    {"readable": False}, {"id": None}, {"artist": {}}, {"title": " "},
])
def test_invalid_tracks(change):
    assert recommender.normalize({**track(1), **change}, "top", 1) is None


def test_discovery(monkeypatch):
    monkeypatch.setattr(deezer, "get_related_artists", lambda i: [{"id": 10}] * 2)
    monkeypatch.setattr(deezer, "get_genre_artists", lambda i: [{"id": 10}])
    monkeypatch.setattr(deezer, "get_top_tracks", lambda i: [track(1), track(2), track(3)])
    monkeypatch.setattr(deezer, "get_artist_albums", lambda i: [{"id": 55, "title": "LP"}])
    monkeypatch.setattr(deezer, "get_album_tracks", lambda i: [track(i, 20)])
    monkeypatch.setattr(deezer, "get_artist_radio", lambda i: [track(4, 30), track(2)])
    prefs = Preferences(artist_ids=[1, 2], genre_ids=[3])
    songs = recommender.generate(prefs, {1}, 30, 10, {})
    assert len(songs) == 4
    assert songs[0]["artist_id"] != 10
    by_id = {s["id"]: s for s in songs}
    assert set(by_id) == {2, 3, 4, 55}
    assert by_id[2]["score"] == 4
    assert by_id[55]["album"] == "LP"
    assert by_id[4]["source"] == "radio"


def test_swipe_empty_queue():
    client = TestClient(main.app)
    response = client.post("/swipe", json={"track_id": 1, "action": "like"})
    assert response.status_code == 409
    assert not main.session.seen
    assert not main.session.history["like"]


def test_session_flow(monkeypatch):
    client = TestClient(main.app)
    assert client.post("/recommendations/generate").status_code == 409
    for body in [{}, {"artist_ids": [0]}, {"genre_ids": ["3"]}]:
        assert client.post("/preferences", json=body).status_code == 422
    assert client.get("/artists/search?q=%20").status_code == 422

    batches = Mock(side_effect=[[
        {"id": i, "artist_id": i} for i in range(1, 7)
    ], [{"id": 7, "artist_id": 7}]])
    monkeypatch.setattr(recommender, "generate", batches)
    client.post("/preferences", json={"genre_ids": [5, 5]}).raise_for_status()
    assert client.get("/preferences").json() == {"genre_ids": [5], "artist_ids": []}
    for i, action in enumerate(["like", "dislike", "already_heard", "skip"], 1):
        assert client.get("/recommendations/next").json()["id"] == i
        body = {"action": action, "track_id": i}
        assert client.post("/swipe", json=body).json()["id"] == i + 1
        assert client.post("/swipe", json=body).status_code == 409
        if i == 1:
            assert batches.call_count == 1

    assert batches.call_args.args[1] == set(range(1, 7))
    assert [s["id"] for s in client.get("/recommendations/queue").json()] == [5, 6, 7]
    for i, path in enumerate(["liked", "disliked", "already-heard"], 1):
        assert client.get("/songs/" + path).json()[0]["id"] == i
    assert main.session.seen == {1, 2, 3, 4}
    assert main.session.weights == {1: 1.2, 2: 0.9}


def test_failed_refill_preserves_feedback(monkeypatch):
    session = Session(Preferences(artist_ids=[1]))
    session.queue.append({"id": 1, "artist_id": 2})
    monkeypatch.setattr(recommender, "generate", Mock(side_effect=deezer.DeezerError()))
    assert session.swipe(Swipe(track_id=1, action="like")) is None
    assert session.history["like"][0]["id"] == 1
    assert session.seen == {1}
