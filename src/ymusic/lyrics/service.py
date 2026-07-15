"""Lyrics service utilizing public lyrics APIs."""

import asyncio
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Final

from ymusic.lyrics.exceptions import (
    LyricsError,
    LyricsNetworkError,
    LyricsNotFoundError,
)
from ymusic.lyrics.model import Lyrics

logger = logging.getLogger("ymusic.lyrics")

# Isolated base URL for the lyrics provider
DEFAULT_API_URL: Final[str] = "https://api.lyrics.ovh/v1"


class LyricsService:
    """Service for retrieving plain text song lyrics."""

    def __init__(self, api_url: str = DEFAULT_API_URL) -> None:
        """Initialize the lyrics service.

        Args:
            api_url: The base URL of the lyrics API provider.
        """
        self.api_url = api_url

    async def get_lyrics(self, artist: str, title: str) -> Lyrics | None:
        """Retrieve plain text lyrics for a given artist and song title.

        Args:
            artist: The artist name.
            title: The song title.

        Returns:
            Lyrics | None: The lyrics object if found, or None if unavailable.
        """
        if not artist.strip() or not title.strip():
            logger.warning("Empty artist or title provided for lyrics lookup.")
            return None

        # Build url path: self.api_url / artist / title
        safe_artist = urllib.parse.quote(artist.strip())
        safe_title = urllib.parse.quote(title.strip())
        url = f"{self.api_url}/{safe_artist}/{safe_title}"

        logger.info("Looking up lyrics for: %s - %s", artist, title)

        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "ymusic/0.1.0"},
            )

            # Define blocking opener to execute in a thread
            def _fetch() -> str:
                with urllib.request.urlopen(req, timeout=5.0) as response:
                    return response.read().decode("utf-8")

            raw_data = await asyncio.to_thread(_fetch)
            parsed = json.loads(raw_data)
            text = parsed.get("lyrics")

            if not text or not text.strip():
                logger.info("Lyrics returned empty for: %s - %s", artist, title)
                return None

            return Lyrics(
                artist=artist.strip(),
                title=title.strip(),
                text=text.strip(),
            )

        except urllib.error.HTTPError as e:
            if e.code == 404:
                logger.info("Lyrics not found (404) for: %s - %s", artist, title)
                raise LyricsNotFoundError(
                    f"Lyrics not found for {artist} - {title}"
                ) from e
            logger.error(
                "HTTP error %s when fetching lyrics for %s - %s: %s",
                e.code,
                artist,
                title,
                e.reason,
            )
            raise LyricsNetworkError(f"HTTP error {e.code}: {e.reason}") from e
        except urllib.error.URLError as e:
            logger.error(
                "Network connection error when fetching lyrics for %s - %s: %s",
                artist,
                title,
                e.reason,
            )
            raise LyricsNetworkError(f"Connection error: {e.reason}") from e
        except TimeoutError as e:
            logger.error(
                "Timeout when fetching lyrics for %s - %s: %s",
                artist,
                title,
                e,
            )
            raise LyricsNetworkError("Connection timeout") from e
        except json.JSONDecodeError as e:
            logger.error(
                "Invalid JSON response when fetching lyrics for %s - %s: %s",
                artist,
                title,
                e,
            )
            raise LyricsError("Invalid response format") from e
        except Exception as e:
            logger.exception(
                "Unexpected error when fetching lyrics for %s - %s: %s",
                artist,
                title,
                e,
            )
            raise LyricsError(f"Unexpected error: {e}") from e
