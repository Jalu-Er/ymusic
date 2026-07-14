"""Tests for the ymusic search subsystem."""

import asyncio
from typing import Any
from unittest.mock import MagicMock

import pytest
from pytest_mock import MockerFixture

from ymusic.search.model import SearchResult
from ymusic.search.service import SearchService


def test_search_result_validation() -> None:
    """Test validation constraints on SearchResult dataclass."""
    # Valid
    res = SearchResult("123", "Title", "Artist", 120, "https://url.com")
    assert res.id == "123"

    # Invalid ID
    with pytest.raises(ValueError, match="SearchResult id cannot be empty"):
        SearchResult("", "Title", "Artist", 120, "https://url.com")

    # Invalid Title
    with pytest.raises(ValueError, match="SearchResult title cannot be empty"):
        SearchResult("123", "", "Artist", 120, "https://url.com")

    # Invalid Duration
    with pytest.raises(ValueError, match="SearchResult duration cannot be negative"):
        SearchResult("123", "Title", "Artist", -10, "https://url.com")

    # Invalid URL
    with pytest.raises(ValueError, match="SearchResult url cannot be empty"):
        SearchResult("123", "Title", "Artist", 120, "")


@pytest.mark.asyncio
async def test_search_service_success(mocker: MockerFixture) -> None:
    """Test successful search execution and metadata normalization."""
    service = SearchService(default_max_results=5)

    mock_entries = [
        {
            "id": "vid1",
            "title": "Song One",
            "uploader": "Artist One",
            "duration": 180,
            "url": "https://custom.com/vid1",
        },
        {
            "id": "vid2",
            "title": "Song Two",
            # missing uploader and duration
            "duration": None,
        },
        {
            "id": "vid3",
            "title": "Song Three",
            "uploader": "Artist Three",
            "duration": -5,  # negative duration
        },
        None,  # None entry
        {"title": "No ID"},  # missing ID
        {"id": "No Title"},  # missing Title
    ]

    mock_raw_result = {"entries": mock_entries}
    mocker.patch.object(service, "_execute_ytdlp_search", return_value=mock_raw_result)

    results = await service.search("lofi hip hop")

    assert len(results) == 3

    # Result 1: Full fields
    assert results[0].id == "vid1"
    assert results[0].title == "Song One"
    assert results[0].artist == "Artist One"
    assert results[0].duration == 180
    assert results[0].url == "https://custom.com/vid1"

    # Result 2: Missing uploader & duration
    assert results[1].id == "vid2"
    assert results[1].title == "Song Two"
    assert results[1].artist == "Unknown Artist"
    assert results[1].duration == 0
    assert results[1].url == "https://www.youtube.com/watch?v=vid2"

    # Result 3: Negative duration
    assert results[2].id == "vid3"
    assert results[2].artist == "Artist Three"
    assert results[2].duration == 0


@pytest.mark.asyncio
async def test_search_service_empty_query() -> None:
    """Test that search raises ValueError on empty/whitespace query."""
    service = SearchService()
    with pytest.raises(ValueError, match="Search query cannot be empty"):
        await service.search("   ")


@pytest.mark.asyncio
async def test_search_service_timeout(mocker: MockerFixture) -> None:
    """Test that search raises TimeoutError on execution timeout."""
    service = SearchService()

    async def mock_run_in_executor(
        executor: Any, func: Any, *args: Any
    ) -> dict[str, Any]:
        await asyncio.sleep(2)
        return {"entries": []}

    mock_loop = MagicMock()
    mock_loop.run_in_executor = mock_run_in_executor
    mocker.patch("asyncio.get_running_loop", return_value=mock_loop)

    with pytest.raises(TimeoutError, match=r"timed out after 0\.1 seconds"):
        await service.search("test query", timeout=0.1)


@pytest.mark.asyncio
async def test_search_service_ytdlp_failure(mocker: MockerFixture) -> None:
    """Test that search propagates error on yt-dlp failures."""
    service = SearchService()
    mocker.patch.object(
        service,
        "_execute_ytdlp_search",
        side_effect=Exception("Connection refused"),
    )

    with pytest.raises(
        RuntimeError, match="Search execution failed: Connection refused"
    ):
        await service.search("test query")


@pytest.mark.asyncio
async def test_search_service_cancellation(mocker: MockerFixture) -> None:
    """Test that search task cancellation propagates CancelledError."""
    service = SearchService()

    async def mock_run_in_executor(
        executor: Any, func: Any, *args: Any
    ) -> dict[str, Any]:
        await asyncio.sleep(5)
        return {"entries": []}

    mock_loop = MagicMock()
    mock_loop.run_in_executor = mock_run_in_executor
    mocker.patch("asyncio.get_running_loop", return_value=mock_loop)

    task = asyncio.create_task(service.search("test query"))

    # Let the loop start the task
    await asyncio.sleep(0.01)
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task
