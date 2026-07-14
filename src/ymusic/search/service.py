"""Search service implementing yt-dlp integration."""

import asyncio
import logging
from typing import Any, cast

import yt_dlp

from ymusic.search.model import SearchResult

logger = logging.getLogger("ymusic.search")


class SearchService:
    """Service to execute searches against YouTube using yt-dlp."""

    def __init__(self, default_max_results: int = 20) -> None:
        """Initialize the search service.

        Args:
            default_max_results: Default maximum number of results to retrieve.
        """
        self._default_max_results = default_max_results

    def _execute_ytdlp_search(self, query: str, max_results: int) -> dict[str, Any]:
        """Synchronous search call to yt-dlp.

        Runs inside an executor thread.

        Args:
            query: The search term.
            max_results: Limit of results to pull.

        Returns:
            dict[str, Any]: Raw extraction results from yt-dlp.

        Raises:
            ValueError: If the query is empty.
            RuntimeError: If yt-dlp extraction returns no results.
        """
        clean_query = query.strip()
        if not clean_query:
            raise ValueError("Search query cannot be empty or whitespace-only.")

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "skip_download": True,
            "check_formats": False,
        }

        search_spec = f"ytsearch{max_results}:{clean_query}"
        logger.info("Executing yt-dlp extraction: %s", search_spec)
        with yt_dlp.YoutubeDL(cast(Any, ydl_opts)) as ydl:
            result = cast(Any, ydl.extract_info(search_spec, download=False))
            if result is None:
                raise RuntimeError("yt-dlp returned no result.")
            return result

    async def search(
        self, query: str, max_results: int | None = None, timeout: float = 10.0
    ) -> list[SearchResult]:
        """Perform an asynchronous search on YouTube.

        Args:
            query: The search term.
            max_results: Optional override for max results.
            timeout: Maximum allowed execution time in seconds.

        Returns:
            list[SearchResult]: List of normalized SearchResult objects.

        Raises:
            ValueError: If the query is empty or invalid.
            TimeoutError: If the search query times out.
            RuntimeError: If yt-dlp execution fails.
        """
        limit = max_results if max_results is not None else self._default_max_results

        try:
            loop = asyncio.get_running_loop()
            raw_result = await asyncio.wait_for(
                loop.run_in_executor(None, self._execute_ytdlp_search, query, limit),
                timeout=timeout,
            )
        except TimeoutError as e:
            logger.error("Search query timed out: '%s'", query)
            raise TimeoutError(
                f"Search query '{query}' timed out after {timeout} seconds."
            ) from e
        except ValueError:
            raise
        except Exception as e:
            logger.exception("Search execution failed: '%s'", query)
            raise RuntimeError(f"Search execution failed: {e}") from e

        entries = raw_result.get("entries", [])
        if not entries:
            return []

        search_results: list[SearchResult] = []
        for entry in entries:
            if not entry:
                continue
            try:
                video_id = entry.get("id")
                title = entry.get("title")
                uploader = (
                    entry.get("uploader") or entry.get("channel") or "Unknown Artist"
                )
                duration = entry.get("duration")

                if not video_id:
                    logger.warning("Skipping entry missing 'id': %s", entry)
                    continue
                if not title:
                    logger.warning("Skipping entry missing 'title': %s", entry)
                    continue

                norm_duration = int(duration) if duration is not None else 0
                if norm_duration < 0:
                    norm_duration = 0

                url = entry.get("url") or f"https://www.youtube.com/watch?v={video_id}"

                result = SearchResult(
                    id=video_id,
                    title=title,
                    artist=uploader,
                    duration=norm_duration,
                    url=url,
                )
                search_results.append(result)
            except Exception as e:
                logger.warning("Failed to parse search result entry %s: %s", entry, e)

        return search_results
