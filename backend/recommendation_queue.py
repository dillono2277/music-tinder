"""A single in-memory discovery session."""

from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from . import deezer, recommender
from .preferences import Preferences, Swipe

TARGET = 30
LOW_WATER = 5


class SessionConflict(Exception):
    pass


@dataclass
class Session:
    preferences: Optional[Preferences] = None
    queue: deque = field(default_factory=deque)
    seen: set = field(default_factory=set)
    history: dict = field(default_factory=lambda: {
        "like": [], "dislike": [], "skip": [], "already_heard": []
    })
    weights: dict = field(default_factory=dict)
    last_artist: Optional[int] = None
    refill_pending: bool = True

    def refill(self):
        if not self.preferences:
            raise SessionConflict("Submit preferences first")
        
        if len(self.queue) >= TARGET:
            return
        
        excluded = self.seen.union(song["id"] for song in self.queue)

        previous = self.queue[-1]["artist_id"] if self.queue else self.last_artist
       
        songs = recommender.generate(
            self.preferences, excluded, TARGET - len(self.queue), previous, self.weights
        )
       
        self.queue.extend(songs)
       
        # Avoid retrying an exhausted catalog on every subsequent swipe.
        self.refill_pending = len(songs) >= LOW_WATER or not self.seen

    def current(self):
        return self.queue[0] if self.queue else None

    def swipe(self, feedback: Swipe):
        current = self.current()
        if current is None or current["id"] != feedback.track_id:
            raise SessionConflict("Swipe must match the current track")
        
        song = self.queue.popleft()

        self.seen.add(song["id"])
        self.history[feedback.action].append(song)

        artist = self.last_artist = song["artist_id"]

        delta = {"like": 0.2, "dislike": -0.1}.get(feedback.action, 0)

        if delta:
            self.weights[artist] = min(2, max(0.5, self.weights.get(artist, 1) + delta))

        if len(self.queue) < LOW_WATER and self.refill_pending:
            try:
                self.refill()
            except deezer.DeezerError:
                # Feedback succeeded. Keep serving queued tracks until a manual retry.
                self.refill_pending = False

        return self.current()
