"""Tests for the ymusic terminal user interface skeleton."""

import asyncio

import pytest
from pytest_mock import MockerFixture
from textual.widgets import Input, Label, ListView, Static

from ymusic.lyrics.exceptions import LyricsNetworkError, LyricsNotFoundError
from ymusic.playback.model import PlaybackState
from ymusic.search.model import SearchResult
from ymusic.search.service import SearchService
from ymusic.ui.app import YMusicApp


@pytest.mark.asyncio
async def test_ui_layout_and_placeholders() -> None:
    """Test that all required UI elements exist and contain correct placeholders."""
    app = YMusicApp()
    async with app.run_test() as pilot:
        # Check widgets existence
        assert pilot.app.query_one("#search-input") is not None
        assert pilot.app.query_one("#search-results") is not None
        assert pilot.app.query_one("#queue-list") is not None
        assert pilot.app.query_one("#now-playing-container") is not None
        assert pilot.app.query_one("#lyrics-container") is not None

        # Verify placeholders match docs/ui.md specification
        search_input = pilot.app.query_one("#search-input", Input)
        assert search_input.placeholder == "Search box (placeholder)"

        now_playing = pilot.app.query_one("#now-playing-info", Static)
        assert now_playing.content == "Nothing playing"

        lyrics_info = pilot.app.query_one("#lyrics-info", Static)
        assert lyrics_info.content == "Lyrics unavailable"


@pytest.mark.asyncio
async def test_ui_toggle_lyrics() -> None:
    """Test that toggling lyrics changes panel visibility."""
    app = YMusicApp()
    async with app.run_test() as pilot:
        lyrics_container = pilot.app.query_one("#lyrics-container")

        # Default visible
        assert lyrics_container.display is True

        # Toggle hides
        pilot.app.action_toggle_lyrics()
        assert lyrics_container.display is False

        # Toggle again shows
        pilot.app.action_toggle_lyrics()
        assert lyrics_container.display is True


@pytest.mark.asyncio
async def test_ui_action_placeholders() -> None:
    """Test that action placeholders execute without exceptions."""
    app = YMusicApp()
    async with app.run_test() as pilot:
        # Invoke all actions to verify they are wired up
        pilot.app.action_focus_search()
        pilot.app.action_help()
        await pilot.app.action_pause()
        await pilot.app.action_stop_playback()
        pilot.app.action_next()
        pilot.app.action_previous()
        pilot.app.action_seek_backward()
        pilot.app.action_seek_forward()
        pilot.app.action_volume_up()
        pilot.app.action_volume_down()
        pilot.app.action_add_to_queue()
        pilot.app.action_remove_from_queue()
        pilot.app.action_shuffle()
        pilot.app.action_repeat()


@pytest.mark.asyncio
async def test_ui_search_success(mocker: MockerFixture) -> None:
    """Test that submitting a query displays results successfully."""
    mock_service = mocker.MagicMock(spec=SearchService)
    mock_service.search = mocker.AsyncMock(
        return_value=[
            SearchResult("id1", "My Title", "My Artist", 150, "http://youtube.com/id1")
        ]
    )

    app = YMusicApp(search_service=mock_service)
    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        assert pilot.app.focused == search_input

        search_input.value = "test search"
        await pilot.press("enter")
        await pilot.pause(0.1)

        mock_service.search.assert_called_once_with("test search")

        results_list = pilot.app.query_one("#search-results", ListView)
        assert len(results_list.children) == 1
        item = results_list.children[0]
        assert "My Title - My Artist [2:30]" in str(item.query_one(Label).content)


@pytest.mark.asyncio
async def test_ui_search_empty_query(mocker: MockerFixture) -> None:
    """Test that submitting an empty query resets results to default."""
    mock_service = mocker.MagicMock(spec=SearchService)
    app = YMusicApp(search_service=mock_service)
    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = ""
        await pilot.press("enter")
        await pilot.pause(0.01)

        mock_service.search.assert_not_called()

        results_list = pilot.app.query_one("#search-results", ListView)
        assert len(results_list.children) == 1
        first_child = results_list.children[0]
        assert "No search results" in str(first_child.query_one(Label).content)


@pytest.mark.asyncio
async def test_ui_search_no_results(mocker: MockerFixture) -> None:
    """Test that empty search results list displays 'No search results found.'."""
    mock_service = mocker.MagicMock(spec=SearchService)
    mock_service.search = mocker.AsyncMock(return_value=[])

    app = YMusicApp(search_service=mock_service)
    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "empty search"
        await pilot.press("enter")
        await pilot.pause(0.05)

        results_list = pilot.app.query_one("#search-results", ListView)
        assert len(results_list.children) == 1
        first_child = results_list.children[0]
        assert "No search results found." in str(first_child.query_one(Label).content)


@pytest.mark.asyncio
async def test_ui_search_error(mocker: MockerFixture) -> None:
    """Test that search failure displays user-friendly error message."""
    mock_service = mocker.MagicMock(spec=SearchService)
    mock_service.search = mocker.AsyncMock(side_effect=RuntimeError("Connection lost"))

    app = YMusicApp(search_service=mock_service)
    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "fail search"
        await pilot.press("enter")
        await pilot.pause(0.05)

        results_list = pilot.app.query_one("#search-results", ListView)
        assert len(results_list.children) == 1
        first_child = results_list.children[0]
        assert "Error: Failed to retrieve search results." in str(
            first_child.query_one(Label).content
        )


@pytest.mark.asyncio
async def test_ui_search_cancellation(mocker: MockerFixture) -> None:
    """Test that initiating a new search cancels the previous one."""
    mock_service = mocker.MagicMock(spec=SearchService)

    async def slow_search(query: str) -> list[SearchResult]:
        await asyncio.sleep(2)
        return [SearchResult("id1", "Slow", "Slow Artist", 100, "url1")]

    async def fast_search(query: str) -> list[SearchResult]:
        return [SearchResult("id2", "Fast", "Fast Artist", 200, "url2")]

    async def mock_search_impl(query: str) -> list[SearchResult]:
        if query == "slow":
            return await slow_search(query)
        else:
            return await fast_search(query)

    mock_service.search = mocker.AsyncMock(side_effect=mock_search_impl)

    app = YMusicApp(search_service=mock_service)
    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)

        search_input.value = "slow"
        await pilot.press("enter")
        await pilot.pause(0.02)

        results_list = pilot.app.query_one("#search-results", ListView)
        first_child = results_list.children[0]
        assert "Searching..." in str(first_child.query_one(Label).content)

        search_input.value = "fast"
        await pilot.press("enter")
        await pilot.pause(0.05)

        assert len(results_list.children) == 1
        second_child = results_list.children[0]
        assert "Fast - Fast Artist [3:20]" in str(second_child.query_one(Label).content)


@pytest.mark.asyncio
async def test_ui_select_and_play_success(mocker: MockerFixture) -> None:
    """Test that selecting a search result and pressing Enter starts playback."""
    mock_search = mocker.MagicMock(spec=SearchService)
    mock_search.search = mocker.AsyncMock(
        return_value=[
            SearchResult("id1", "My Title", "My Artist", 150, "http://youtube.com/id1")
        ]
    )

    mock_play_callback = mocker.AsyncMock()
    playback_state = PlaybackState.STARTING

    def get_state() -> PlaybackState:
        return playback_state

    app = YMusicApp(
        search_service=mock_search,
        play_callback=mock_play_callback,
        state_provider=get_state,
    )

    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "test query"
        await pilot.press("enter")
        await pilot.pause(0.1)

        results_list = pilot.app.query_one("#search-results", ListView)
        assert len(results_list.children) == 1

        results_list.index = 0
        results_list.action_select_cursor()
        await pilot.pause(0.05)

        mock_play_callback.assert_called_once()
        called_result = mock_play_callback.call_args[0][0]
        assert called_result.id == "id1"
        assert called_result.title == "My Title"

        pilot.app._update_status()
        now_playing = pilot.app.query_one("#now-playing-info", Static)
        assert "Starting: My Title - My Artist" in now_playing.content

        # Change state to PLAYING and check update
        playback_state = PlaybackState.PLAYING
        pilot.app._update_status()
        assert "Playing: My Title - My Artist" in now_playing.content


@pytest.mark.asyncio
async def test_ui_play_failure(mocker: MockerFixture) -> None:
    """Test that playback failure updates status to Failed."""
    mock_search = mocker.MagicMock(spec=SearchService)
    mock_search.search = mocker.AsyncMock(
        return_value=[
            SearchResult("id1", "My Title", "My Artist", 150, "http://youtube.com/id1")
        ]
    )

    playback_state = PlaybackState.STARTING
    mock_play_callback = mocker.AsyncMock(side_effect=RuntimeError("mpv error"))

    app = YMusicApp(
        search_service=mock_search,
        play_callback=mock_play_callback,
        state_provider=lambda: playback_state,
    )

    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "test"
        await pilot.press("enter")
        await pilot.pause(0.1)

        results_list = pilot.app.query_one("#search-results", ListView)
        results_list.index = 0
        results_list.action_select_cursor()
        await pilot.pause(0.05)

        mock_play_callback.assert_called_once()

        # Simulate state transition to FAILED due to callback error
        playback_state = PlaybackState.FAILED
        pilot.app._update_status()

        now_playing = pilot.app.query_one("#now-playing-info", Static)
        assert now_playing.content == "Failed"


@pytest.mark.asyncio
async def test_ui_keyboard_controls(mocker: MockerFixture) -> None:
    """Test space, s, and escape key bindings trigger correct callbacks."""
    mock_search = mocker.MagicMock(spec=SearchService)

    mock_play_callback = mocker.AsyncMock()
    mock_pause_callback = mocker.AsyncMock()
    mock_resume_callback = mocker.AsyncMock()
    mock_stop_callback = mocker.AsyncMock()

    playback_state = PlaybackState.PLAYING

    app = YMusicApp(
        search_service=mock_search,
        play_callback=mock_play_callback,
        pause_callback=mock_pause_callback,
        resume_callback=mock_resume_callback,
        stop_callback=mock_stop_callback,
        state_provider=lambda: playback_state,
    )

    async with app.run_test() as pilot:
        # Focus a widget that does not consume typing characters to test global bindings
        pilot.app.query_one("#search-results").focus()

        # Press Space while state is PLAYING -> should trigger pause_callback
        await pilot.press("space")
        await pilot.pause(0.01)
        mock_pause_callback.assert_called_once()

        # Change state to PAUSED
        playback_state = PlaybackState.PAUSED

        # Press Space while state is PAUSED -> should trigger resume_callback
        await pilot.press("space")
        await pilot.pause(0.01)
        mock_resume_callback.assert_called_once()

        # Press s -> should trigger stop_callback
        await pilot.press("s")
        await pilot.pause(0.01)
        mock_stop_callback.assert_called_once()

        # Press escape to cancel search
        # Mock a running task
        search_task = mocker.Mock(spec=asyncio.Task)
        search_task.done = mocker.Mock(return_value=False)
        pilot.app._current_search_task = search_task

        search_input = pilot.app.query_one("#search-input", Input)
        search_input.focus()
        search_input.value = "some search text"

        await pilot.press("escape")
        await pilot.pause(0.01)

        # Should cancel task and clear input
        search_task.cancel.assert_called_once()
        assert search_input.value == ""


@pytest.mark.asyncio
async def test_ui_lyrics_flow_success(mocker: MockerFixture) -> None:
    """Test successful lyrics flow and rendering."""
    mock_search = mocker.MagicMock(spec=SearchService)
    mock_search.search = mocker.AsyncMock(
        return_value=[
            SearchResult("id1", "My Title", "My Artist", 150, "http://youtube.com/id1")
        ]
    )

    mock_lyrics_callback = mocker.AsyncMock(return_value="Line 1\nLine 2")

    app = YMusicApp(
        search_service=mock_search,
        lyrics_callback=mock_lyrics_callback,
    )

    async with app.run_test() as pilot:
        # Search and trigger play
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "test"
        await pilot.press("enter")
        await pilot.pause(0.1)

        results_list = pilot.app.query_one("#search-results", ListView)
        results_list.index = 0

        # When select starts, immediately update to "Loading lyrics..."
        # and trigger fetch
        future: asyncio.Future[str | None] = asyncio.Future()

        async def mock_cb(artist: str, title: str) -> str | None:
            return await future

        mock_lyrics_callback.side_effect = mock_cb

        results_list.action_select_cursor()
        await pilot.pause(0.01)

        # Check that panel immediately displays Loading lyrics...
        lyrics_info = pilot.app.query_one("#lyrics-info", Static)
        assert lyrics_info.content == "Loading lyrics..."

        # Resolve the lyrics promise
        future.set_result("Line 1\nLine 2")
        await pilot.pause(0.01)

        # Check that lyrics render fully
        assert lyrics_info.content == "Line 1\nLine 2"


@pytest.mark.asyncio
async def test_ui_lyrics_flow_failures(mocker: MockerFixture) -> None:
    """Test lyrics errors display correct error messages in the UI."""
    mock_search = mocker.MagicMock(spec=SearchService)
    mock_search.search = mocker.AsyncMock(
        return_value=[
            SearchResult("id1", "My Title", "My Artist", 150, "http://youtube.com/id1")
        ]
    )

    mock_lyrics_callback = mocker.AsyncMock()
    app = YMusicApp(
        search_service=mock_search,
        lyrics_callback=mock_lyrics_callback,
    )

    async with app.run_test() as pilot:
        # Search to populate list
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "test"
        await pilot.press("enter")
        await pilot.pause(0.1)

        results_list = pilot.app.query_one("#search-results", ListView)

        # Test case 1: Not Found
        mock_lyrics_callback.side_effect = LyricsNotFoundError("Not found")
        results_list.index = 0
        results_list.action_select_cursor()
        await pilot.pause(0.01)
        lyrics_info = pilot.app.query_one("#lyrics-info", Static)
        assert lyrics_info.content == "Lyrics not found."

        # Test case 2: Network Error
        mock_lyrics_callback.side_effect = LyricsNetworkError("Connection refused")
        results_list.action_select_cursor()
        await pilot.pause(0.01)
        assert lyrics_info.content == "Network error."

        # Test case 3: Other unexpected errors
        mock_lyrics_callback.side_effect = RuntimeError("Crash")
        results_list.action_select_cursor()
        await pilot.pause(0.01)
        assert lyrics_info.content == "Lyrics not found."


@pytest.mark.asyncio
async def test_ui_lyrics_cancellation_and_race_condition(mocker: MockerFixture) -> None:
    """Test that playing a new song cancels pending lyrics and prevents race conditions.

    Verifies task cancellation and race condition mitigation.
    """
    mock_search = mocker.MagicMock(spec=SearchService)
    mock_search.search = mocker.AsyncMock(
        return_value=[
            SearchResult("id1", "Title A", "Artist A", 100, "http://y.c/a"),
            SearchResult("id2", "Title B", "Artist B", 100, "http://y.c/b"),
        ]
    )

    mock_lyrics_callback = mocker.AsyncMock()
    app = YMusicApp(
        search_service=mock_search,
        lyrics_callback=mock_lyrics_callback,
    )

    async with app.run_test() as pilot:
        search_input = pilot.app.query_one("#search-input", Input)
        search_input.value = "test"
        await pilot.press("enter")
        await pilot.pause(0.1)

        # Track callbacks
        future_a: asyncio.Future[str | None] = asyncio.Future()
        future_b: asyncio.Future[str | None] = asyncio.Future()

        async def mock_callback(artist: str, title: str) -> str | None:
            if artist == "Artist A":
                return await future_a
            return await future_b

        mock_lyrics_callback.side_effect = mock_callback

        results_list = pilot.app.query_one("#search-results", ListView)

        # Select first song A
        results_list.index = 0
        results_list.action_select_cursor()
        await pilot.pause(0.01)

        lyrics_info = pilot.app.query_one("#lyrics-info", Static)
        assert lyrics_info.content == "Loading lyrics..."
        assert pilot.app._lyrics_task is not None
        old_task = pilot.app._lyrics_task

        # Select second song B
        results_list.index = 1
        results_list.action_select_cursor()
        # Wait for the old task to finish (it will raise CancelledError)
        try:
            await old_task
        except asyncio.CancelledError:
            pass
        assert old_task.cancelled() is True

        # Set old task's future result if not cancelled (should be cancelled
        # by task cancellation)
        if not future_a.cancelled():
            future_a.set_result("Lyrics for A")
        # Resolve new task's future B
        if not future_b.cancelled():
            future_b.set_result("Lyrics for B")
        await pilot.pause(0.01)

        assert lyrics_info.content == "Lyrics for B"
