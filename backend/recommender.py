"""Build a bounded pool from Deezer, then rank and interleave locally."""
#Note, track count has higher weight which can cause issues
# Also, the favorites from the beginning selection are alwasy gonna be there. so if another artist has a big weight it will never look at familiar artsits from the new artist only the og favs.
# all songs from artists hold same score

import random
from collections import Counter
from urllib.parse import urlsplit

from . import deezer


def valid_id(value):
    return type(value) is int and value > 0


def clean(value):
    return value.strip() if isinstance(value, str) else ""


def normalize(track, source, score, album=None):
    artist = track.get("artist")
    preview = clean(track.get("preview"))

    try:
        url = urlsplit(preview)
    except ValueError:
        return None
    
    if (
        not valid_id(track.get("id"))
        or not clean(track.get("title"))
        or not isinstance(artist, dict)
        or not valid_id(artist.get("id"))
        or not clean(artist.get("name"))
        or not track.get("readable", True)
        or url.scheme not in ("https", "http")
        or not url.hostname
        or any(c.isspace() for c in preview)
    ):
        return None

    # check if album metadata available
    if isinstance(track.get("album"), dict):
        album = track["album"]

    album = album or {}
    return {
        "id": track["id"],
        "title": track["title"].strip(),
        "artist_id": artist["id"],
        "artist": artist["name"].strip(),
        "album": clean(album.get("title")),
        "cover": clean(album.get("cover_medium")) or clean(album.get("cover")),
        "preview": preview,
        "rank": track.get("rank") if type(track.get("rank")) is int else 0,
        "source": source,
        "score": score,
    }


def artist_counts(seeds, fetch):
    counts = Counter()

    for seed in seeds:
        # Each seed counts at most once toward a candidate's score.
        counts.update({a["id"] for a in fetch(seed) if valid_id(a.get("id"))})
    return counts


def interleave(pool, size, previous_artist):
    result = []
    while pool and len(result) < size:
        #exclude duplicates from same artist
        options = [
            t for t in pool.values() 
            if t["artist_id"] != previous_artist
        ]

        # if all the same artist, allow them
        options = options or list(pool.values())

        #weightred random selection
        track = random.choices(
            options, 
            weights=[t["score"] for t in options]
        )[0]

        result.append(pool.pop(track["id"]))
        previous_artist = track["artist_id"]
    return result


def generate(preferences, excluded, size, previous_artist, weights):
    errors = []

    def fetch(method, *args):
        # A missing radio mix should not discard usable album or top tracks.
        try:
            return method(*args)
        except deezer.DeezerError as exc:
            errors.append(exc)
            return []

    favorites = preferences.artist_ids
    # generates artist relationship count
    related = artist_counts(favorites, lambda i: fetch(deezer.get_related_artists, i))
    # genre membership counts
    genres = artist_counts(preferences.genre_ids, lambda i: fetch(deezer.get_genre_artists, i))
    
    candidates = list(dict.fromkeys([*related, *genres, *favorites]))

    #scoring wight logic
    # LIMITATION: The equation treats each related-artist connection and each genre membership as equally valuable.
    #Future: add coefficients to each varable to add more variability.
    scores = {
        i: (1 + related[i] + genres[i] + int(i in favorites)) * weights.get(i, 1)
        for i in candidates
    }

    # Sample without replacement, favoring artists shared by several seeds.
    # Highest scoring artists get priority
    ordered = sorted(candidates, key=lambda i: random.expovariate(scores[i]))

    # A job is a tuple containing a discovery strategy and an artist ID.
    radio_seeds = favorites or ordered[:2]
    jobs = [("top", i) for i in ordered[:2]]
    if ordered:
        jobs.append(("album", random.choice(ordered)))
        jobs.append(("radio", random.choice(radio_seeds)))
    jobs.extend(("top", i) for i in ordered[2:6])
    jobs.extend(("album", i) for i in ordered[:3])

    pool = {}
    for n, (source, artist_id) in enumerate(dict.fromkeys(jobs)):
        if n >= 4 and len(pool) >= size:
            break
        album = None

        #Radio can return tracks from artists outside the original candidate pool.
        if source == "radio":
            tracks = fetch(deezer.get_artist_radio, artist_id)
        elif source == "album":
            albums = [a for a in fetch(deezer.get_artist_albums, artist_id)
                      if valid_id(a.get("id"))]
            if not albums:
                continue
            album = random.choice(albums)
            tracks = fetch(deezer.get_album_tracks, album["id"])
        # get top track from artist worst case
        else:
            tracks = fetch(deezer.get_top_tracks, artist_id)

        #normalize tracks
        for raw in tracks:
            song = normalize(raw, source, scores[artist_id], album)
            if song and song["id"] not in excluded:
                actual = song["artist_id"]
                song["score"] = scores.get(actual, weights.get(actual, 1))
                pool.setdefault(song["id"], song)

    if not pool and errors:
        raise errors[0]
    return interleave(pool, size, previous_artist)
