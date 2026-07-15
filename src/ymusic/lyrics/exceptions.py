"""Exceptions for the lyrics subsystem."""


class LyricsError(Exception):
    """Base exception for all lyrics-related errors."""


class LyricsNotFoundError(LyricsError):
    """Raised when lyrics cannot be found for the requested song."""


class LyricsNetworkError(LyricsError):
    """Raised when a network failure or timeout prevents lyrics retrieval."""
