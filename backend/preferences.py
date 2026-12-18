"""Onboarding and feedback models."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DeezerId = Annotated[int, Field(strict=True, gt=0)]


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artist_ids: list[DeezerId] = Field(default_factory=list, max_length=10)
    genre_ids: list[DeezerId] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def validate_selection(self):
        if not self.artist_ids and not self.genre_ids:
            raise ValueError("Select at least one artist or genre")
        self.artist_ids = list(dict.fromkeys(self.artist_ids))
        self.genre_ids = list(dict.fromkeys(self.genre_ids))
        return self


class Swipe(BaseModel):
    model_config = ConfigDict(extra="forbid")
    track_id: DeezerId
    action: Literal["like", "dislike", "skip", "already_heard"]
