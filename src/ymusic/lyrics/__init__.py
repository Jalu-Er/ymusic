"""Lyrics subsystem package."""

from ymusic.lyrics.exceptions import (
    LyricsError,
    LyricsNetworkError,
    LyricsNotFoundError,
)
from ymusic.lyrics.model import Lyrics
from ymusic.lyrics.service import LyricsService

__all__ = [
    "Lyrics",
    "LyricsError",
    "LyricsNetworkError",
    "LyricsNotFoundError",
    "LyricsService",
]
