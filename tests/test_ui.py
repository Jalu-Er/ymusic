"""Tests for the ymusic terminal user interface skeleton."""

import pytest
from textual.widgets import Input, Static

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
        pilot.app.action_pause()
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
