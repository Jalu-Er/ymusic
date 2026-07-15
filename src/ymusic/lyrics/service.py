"""Lyrics service utilizing LRCLIB public API with metadata normalization.

Provides reliable lyrics retrieval through progressive metadata
normalization and retry strategy. The provider implementation is
hidden behind LyricsService — Application and UI remain agnostic.
"""

import asyncio
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Final, cast

from ymusic.lyrics.exceptions import (
    LyricsError,
    LyricsNetworkError,
    LyricsNotFoundError,
)
from ymusic.lyrics.model import Lyrics
from ymusic.lyrics.normalizer import build_lookup_variants

logger = logging.getLogger("ymusic.lyrics")

# LRCLIB public API — no API key required, supports plain + synced lyrics
DEFAULT_API_URL: Final[str] = "https://lrclib.net/api"

_REQUEST_TIMEOUT: Final[float] = 8.0


class LyricsService:
    """Service for retrieving plain text song lyrics.

    Uses LRCLIB as the primary provider with progressive metadata
    normalization to maximize retrieval success. All provider details
    are encapsulated — callers only see (artist, title) -> Lyrics.
    """

    def __init__(self, api_url: str = DEFAULT_API_URL) -> None:
        """Initialize the lyrics service.

        Args:
            api_url: The base URL of the lyrics API provider.
        """
        self.api_url = api_url

    async def get_lyrics(
        self,
        artist: str,
        title: str,
    ) -> Lyrics | None:
        """Retrieve plain text lyrics for a given artist and song title.

        Performs progressive metadata normalization and retries with
        cleaned variants to maximize retrieval success. Duplicate
        lookups are avoided through deduplication.

        Args:
            artist: The artist name (may contain YouTube noise).
            title: The song title (may contain YouTube noise).

        Returns:
            Lyrics object if found, or None if unavailable.

        Raises:
            LyricsNotFoundError: When no lyrics are found after
                all normalization variants are exhausted.
            LyricsNetworkError: When a network failure prevents
                all lookup attempts.
            LyricsError: When an unexpected error occurs.
        """
        if not artist.strip() or not title.strip():
            logger.warning("Empty artist or title provided for lyrics lookup.")
            return None

        variants = build_lookup_variants(artist, title)
        last_error: Exception | None = None

        for attempt_artist, attempt_title in variants:
            try:
                result = await self._search_lyrics(attempt_artist, attempt_title)
                if result:
                    logger.info(
                        "Lyrics found for: %s - %s (queried as: %s - %s)",
                        artist,
                        title,
                        attempt_artist,
                        attempt_title,
                    )
                    return result
            except LyricsNotFoundError:
                logger.debug(
                    "No results for variant: %s - %s",
                    attempt_artist,
                    attempt_title,
                )
                continue
            except (LyricsNetworkError, LyricsError) as e:
                last_error = e
                logger.warning(
                    "Network/API error for variant %s - %s: %s",
                    attempt_artist,
                    attempt_title,
                    e,
                )
                # On network errors, do not retry more variants —
                # the issue is connectivity, not metadata.
                break

        if isinstance(last_error, LyricsNetworkError):
            raise last_error
        if isinstance(last_error, LyricsError):
            raise last_error

        raise LyricsNotFoundError(f"Lyrics not found for {artist} - {title}")

    async def _search_lyrics(self, artist: str, title: str) -> Lyrics | None:
        """Execute a single lyrics search against the LRCLIB API.

        Uses the /api/search endpoint with track_name and artist_name
        query parameters.

        Args:
            artist: The artist name for this attempt.
            title: The song title for this attempt.

        Returns:
            Lyrics object if found and non-empty, or None.

        Raises:
            LyricsNotFoundError: When no results match.
            LyricsNetworkError: When a network failure occurs.
            LyricsError: When an unexpected error occurs.
        """
        params = urllib.parse.urlencode({"track_name": title, "artist_name": artist})
        url = f"{self.api_url}/search?{params}"

        logger.info(
            "Searching lyrics: %s - %s",
            artist,
            title,
        )

        try:
            raw_data = await self._fetch(url)
            parsed: object = json.loads(raw_data)

            if not isinstance(parsed, list) or not parsed:
                raise LyricsNotFoundError(f"No results for {artist} - {title}")

            results = cast(list[dict[str, str | int | None]], parsed)

            # Pick the first result that has plain lyrics
            for entry in results:
                text = str(entry.get("plainLyrics") or "")
                if text.strip():
                    return Lyrics(
                        artist=str(entry.get("artistName", artist)),
                        title=str(entry.get("trackName", title)),
                        text=text.strip(),
                    )

            raise LyricsNotFoundError(
                f"No plain lyrics in results for {artist} - {title}"
            )

        except LyricsNotFoundError:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise LyricsNotFoundError(
                    f"Lyrics not found for {artist} - {title}"
                ) from e
            logger.error(
                "HTTP error %s for %s - %s: %s",
                e.code,
                artist,
                title,
                e.reason,
            )
            raise LyricsNetworkError(f"HTTP error {e.code}: {e.reason}") from e
        except urllib.error.URLError as e:
            logger.error(
                "Network error for %s - %s: %s",
                artist,
                title,
                e.reason,
            )
            raise LyricsNetworkError(f"Connection error: {e.reason}") from e
        except TimeoutError as e:
            logger.error(
                "Timeout for %s - %s: %s",
                artist,
                title,
                e,
            )
            raise LyricsNetworkError("Connection timeout") from e
        except json.JSONDecodeError as e:
            logger.error(
                "Invalid JSON for %s - %s: %s",
                artist,
                title,
                e,
            )
            raise LyricsError("Invalid response format") from e
        except Exception as e:
            logger.exception(
                "Unexpected error for %s - %s: %s",
                artist,
                title,
                e,
            )
            raise LyricsError(f"Unexpected error: {e}") from e

    async def _fetch(self, url: str) -> str:
        """Perform a blocking HTTP GET in a thread.

        Args:
            url: The full URL to fetch.

        Returns:
            The response body as a string.
        """
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "ymusic/0.1.0 (terminal-music)"},
        )

        def _blocking_fetch() -> str:
            with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
                return response.read().decode("utf-8")

        return await asyncio.to_thread(_blocking_fetch)
