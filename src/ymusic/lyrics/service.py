"""Lyrics service utilizing httpx.AsyncClient with metadata normalization.

Provides highly reliable, asynchronous lyrics retrieval through progressive
metadata normalization, connection pooling, and structured error handling.
IPv6 connection hangs are mitigated by forcing IPv4 connection routing.
"""

import asyncio
import json
import logging
import socket
import urllib.parse
from typing import Final, cast

import httpx

from ymusic.lyrics.exceptions import (
    LyricsError,
    LyricsNetworkError,
    LyricsNotFoundError,
)
from ymusic.lyrics.model import Lyrics
from ymusic.lyrics.normalizer import build_lookup_variants

logger = logging.getLogger("ymusic.lyrics")

# LRCLIB public API base URL
DEFAULT_API_URL: Final[str] = "https://lrclib.net/api"

# Conservative timeout parameters (5s connect, 5s read/write)
_REQUEST_TIMEOUT: Final[httpx.Timeout] = httpx.Timeout(
    connect=5.0, read=5.0, write=5.0, pool=5.0
)


class LyricsService:
    """Service for retrieving plain text song lyrics.

    Uses LRCLIB as the primary provider. Features connection pooling,
    Happy Eyeballs / IPv4 forcing to prevent connection hangs, and a
    structured retry mechanism for network/transient failures.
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
        cleaned variants to maximize retrieval success. Connection pooling
        and IPv4 binding are managed automatically during the lookup.

        Args:
            artist: The artist name.
            title: The song title.

        Returns:
            Lyrics object if found, or None if raw inputs are empty.

        Raises:
            LyricsNotFoundError: When no lyrics exist for any metadata variant.
            LyricsNetworkError: When connectivity issues prevent retrieval.
            LyricsError: When client/request errors or JSON decoding fails.
        """
        if not artist.strip() or not title.strip():
            logger.warning("Empty artist or title provided for lyrics lookup.")
            return None

        variants = build_lookup_variants(artist, title)
        logger.info(
            "Starting lyrics lookup. Original: '%s - %s'. Generated %d variants.",
            artist,
            title,
            len(variants),
        )

        last_error: Exception | None = None

        # Force IPv4 socket binding to prevent broken IPv6 connection routing hangs
        transport = httpx.AsyncHTTPTransport(local_address="0.0.0.0")

        async with httpx.AsyncClient(
            transport=transport, timeout=_REQUEST_TIMEOUT
        ) as client:
            for variant_idx, (attempt_artist, attempt_title) in enumerate(variants, 1):
                logger.debug(
                    "Trying variant %d/%d: '%s - %s' (Original: '%s - %s')",
                    variant_idx,
                    len(variants),
                    attempt_artist,
                    attempt_title,
                    artist,
                    title,
                )

                try:
                    result = await self._search_lyrics(
                        client,
                        attempt_artist,
                        attempt_title,
                    )
                    if result:
                        logger.info(
                            "Lyrics successfully found for original query '%s - %s' "
                            "using variant '%s - %s'.",
                            artist,
                            title,
                            attempt_artist,
                            attempt_title,
                        )
                        return result
                except LyricsNotFoundError as e:
                    logger.info(
                        "Variant %d/%d '%s - %s' returned 404/not found. Reason: %s",
                        variant_idx,
                        len(variants),
                        attempt_artist,
                        attempt_title,
                        e,
                    )
                    # For a clean 404/not found, proceed to next metadata variant
                    last_error = e
                    continue
                except (LyricsNetworkError, LyricsError) as e:
                    logger.warning(
                        "Variant %d/%d '%s - %s' failed with "
                        "network/transient error: %s",
                        variant_idx,
                        len(variants),
                        attempt_artist,
                        attempt_title,
                        e,
                    )
                    # Connectivity issues or persistent API errors halt the search loop
                    # because retrying other variants under network failure is futile.
                    last_error = e
                    break

        # Raise the last error encountered if no lyrics were found
        if isinstance(last_error, LyricsNetworkError):
            raise last_error
        if isinstance(last_error, LyricsError):
            raise last_error

        raise LyricsNotFoundError(f"Lyrics not found for {artist} - {title}")

    async def _search_lyrics(
        self,
        client: httpx.AsyncClient,
        artist: str,
        title: str,
    ) -> Lyrics | None:
        """Execute a lyrics search with retries for transient errors.

        Args:
            client: The shared AsyncClient instance.
            artist: The query artist.
            title: The query title.

        Returns:
            Lyrics object if found and non-empty, or None.
        """
        params = urllib.parse.urlencode({"track_name": title, "artist_name": artist})
        url = f"{self.api_url}/search?{params}"

        response: httpx.Response | None = None
        try:
            response = await self._execute_request_with_retry(
                client, url, artist, title
            )
            raw_data = response.text
            parsed: object = json.loads(raw_data)

            if not isinstance(parsed, list) or not parsed:
                raise LyricsNotFoundError(
                    f"Empty search results for '{artist} - {title}'"
                )

            results = cast(list[dict[str, str | int | None]], parsed)

            # Locate the first response containing plain text lyrics
            for entry in results:
                text = str(entry.get("plainLyrics") or "")
                if text.strip():
                    return Lyrics(
                        artist=str(entry.get("artistName", artist)),
                        title=str(entry.get("trackName", title)),
                        text=text.strip(),
                    )

            raise LyricsNotFoundError(
                f"No plain lyrics found in entries for '{artist} - {title}'"
            )

        except json.JSONDecodeError as e:
            snippet = response.text[:200] if response is not None else "N/A"
            logger.error(
                "JSON decode failure for query '%s - %s'. Response snippet: %s",
                artist,
                title,
                snippet,
                exc_info=True,
            )
            raise LyricsError("Malformed JSON response from lyrics provider") from e

        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            if status_code == 404:
                raise LyricsNotFoundError(
                    f"Lyrics not found (HTTP 404) for '{artist} - {title}'"
                ) from e
            elif status_code == 400:
                raise LyricsError(
                    f"Malformed request to provider (HTTP 400): {e.response.text}"
                ) from e
            elif status_code >= 500:
                raise LyricsNetworkError(
                    f"Provider unavailable (HTTP {status_code}): "
                    f"{e.response.reason_phrase}"
                ) from e
            else:
                raise LyricsError(
                    f"Unexpected HTTP status {status_code}: {e.response.reason_phrase}"
                ) from e

        except httpx.TimeoutException as e:
            raise LyricsNetworkError(
                f"Request timed out for '{artist} - {title}': {e}"
            ) from e

        except httpx.ConnectError as e:
            underlying = e.__cause__
            if isinstance(underlying, socket.gaierror):
                raise LyricsNetworkError(
                    f"DNS resolution failure: {underlying.strerror}"
                ) from e
            elif isinstance(underlying, ConnectionRefusedError):
                raise LyricsNetworkError(
                    f"Connection refused by provider for '{artist} - {title}'"
                ) from e
            else:
                raise LyricsNetworkError(
                    f"Failed to connect to provider: {underlying or e}"
                ) from e

        except httpx.NetworkError as e:
            raise LyricsNetworkError(f"Network communication failure: {e}") from e

    async def _execute_request_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        artist: str,
        title: str,
    ) -> httpx.Response:
        """Perform HTTP request, retrying only transient and network errors.

        Does NOT retry on client errors (4xx) like 404 or 400.
        """
        max_attempts = 3
        backoff_delay = 0.5

        for attempt in range(1, max_attempts + 1):
            try:
                logger.debug(
                    "Executing request (attempt %d/%d) for '%s - %s'. URL: %s",
                    attempt,
                    max_attempts,
                    artist,
                    title,
                    url,
                )
                headers = {"User-Agent": "ymusic/0.1.0 (terminal-music)"}
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response

            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                logger.warning(
                    "HTTP status error %d on attempt %d/%d for '%s - %s': %s",
                    status_code,
                    attempt,
                    max_attempts,
                    artist,
                    title,
                    e.response.reason_phrase,
                )
                # Client errors (400, 404, etc.) are permanent. Do not retry.
                if status_code < 500:
                    raise
                # Only retry server errors (5xx) if we have remaining attempts.
                if attempt == max_attempts:
                    raise

            except httpx.TimeoutException as e:
                logger.warning(
                    "Timeout error on attempt %d/%d for '%s - %s': %s",
                    attempt,
                    max_attempts,
                    artist,
                    title,
                    e,
                )
                if attempt == max_attempts:
                    raise

            except httpx.NetworkError as e:
                logger.warning(
                    "Network error on attempt %d/%d for '%s - %s': %s",
                    attempt,
                    max_attempts,
                    artist,
                    title,
                    e,
                )
                if attempt == max_attempts:
                    raise

            if attempt < max_attempts:
                await asyncio.sleep(backoff_delay)

        raise LyricsNetworkError("Request failed after exhausting all attempts")
