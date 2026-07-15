"""Lyrics domain models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lyrics:
    """Represents plain text song lyrics."""

    artist: str
    title: str
    text: str
