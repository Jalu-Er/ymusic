"""Textual terminal user interface for ymusic."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any, ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Static

from ymusic.lyrics.exceptions import (
    LyricsNetworkError,
    LyricsNotFoundError,
)
from ymusic.playback.model import PlaybackState
from ymusic.search.model import SearchResult
from ymusic.search.service import SearchService

logger = logging.getLogger("ymusic")


class SearchResultItem(ListItem):
    """A ListItem representing a single search result."""

    def __init__(self, result: SearchResult) -> None:
        """Initialize the item with the SearchResult."""
        super().__init__()
        self.result = result

    def compose(self) -> ComposeResult:
        """Compose the layout of the item."""
        mins, secs = divmod(self.result.duration, 60)
        dur_str = f"{mins}:{secs:02d}"
        text = f"{self.result.title} - {self.result.artist} [{dur_str}]"
        yield Label(text)


class YMusicApp(App[None]):
    """The main Textual application for ymusic."""

    TITLE = "ymusic"
    SUB_TITLE = "YouTube Music Player"

    def __init__(
        self,
        search_service: SearchService | None = None,
        play_callback: Callable[[SearchResult], Awaitable[None]] | None = None,
        pause_callback: Callable[[], Awaitable[None]] | None = None,
        resume_callback: Callable[[], Awaitable[None]] | None = None,
        stop_callback: Callable[[], Awaitable[None]] | None = None,
        lyrics_callback: Callable[[str, str], Awaitable[str | None]] | None = None,
        state_provider: Callable[[], PlaybackState] | None = None,
        *args: Any,  # noqa: ANN401
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Initialize YMusicApp with a search service."""
        super().__init__(*args, **kwargs)
        self.search_service = search_service
        self.play_callback = play_callback
        self.pause_callback = pause_callback
        self.resume_callback = resume_callback
        self.stop_callback = stop_callback
        self.lyrics_callback = lyrics_callback
        self.state_provider = state_provider
        self._current_search_task: asyncio.Task[None] | None = None
        self._current_song: SearchResult | None = None
        self._lyrics_task: asyncio.Task[None] | None = None

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.query_one("#search-input").focus()
        self.set_interval(0.2, self._update_status)

    # CSS styling for the widgets and layout grid
    CSS: ClassVar[str] = """
    #workspace {
        height: 1fr;
    }

    #left-column {
        width: 1fr;
        border: tall $primary;
        padding: 1;
        margin-right: 1;
    }

    #right-column {
        width: 1fr;
        border: tall $primary;
        padding: 1;
    }

    #now-playing-container {
        height: 4;
        border: tall $primary;
        padding-left: 1;
        padding-right: 1;
        margin-top: 1;
    }

    #lyrics-container {
        height: 6;
        border: tall $primary;
        padding-left: 1;
        padding-right: 1;
        margin-top: 1;
        overflow-y: auto;
    }

    .section-title {
        text-style: bold;
        color: $accent;
    }

    #search-input:focus {
        border: double $accent;
    }

    ListView:focus {
        border: double $accent;
    }
    """

    # Keyboard shortcut bindings mapped to action methods
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "quit", "Quit", show=True),
        Binding("space", "pause", "Pause/Resume", show=True),
        Binding("s", "stop_playback", "Stop", show=True),
        Binding("/", "focus_search", "Search", show=False),
        Binding("escape", "cancel_search", "Cancel Search", show=False),
    ]

    def compose(self) -> ComposeResult:
        """Compose the widget hierarchy for the application layout."""
        yield Header(show_clock=True)
        yield Container(
            Horizontal(
                Vertical(
                    Label("Search (Type & press Enter):", classes="section-title"),
                    Input(placeholder="Search box (placeholder)", id="search-input"),
                    Label("Search Results:", classes="section-title"),
                    ListView(
                        ListItem(Label("No search results")),
                        id="search-results",
                    ),
                    id="left-column",
                ),
                Vertical(
                    Label("Playback Queue:", classes="section-title"),
                    ListView(
                        ListItem(Label("Queue is empty")),
                        id="queue-list",
                    ),
                    id="right-column",
                ),
                id="workspace",
            ),
            Vertical(
                Label("Now Playing:", classes="section-title"),
                Static("Nothing playing", id="now-playing-info"),
                id="now-playing-container",
            ),
            Vertical(
                Label("Lyrics:", classes="section-title"),
                Static("Lyrics unavailable", id="lyrics-info"),
                id="lyrics-container",
            ),
            id="main-area",
        )
        yield Footer()

    def action_focus_search(self) -> None:
        """Focus the search input field."""
        self.query_one("#search-input").focus()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle search input submission."""
        if event.input.id == "search-input":
            query = event.value.strip()
            self.perform_search(query)

    def perform_search(self, query: str) -> None:
        """Trigger an asynchronous search, cancelling any active search first."""
        if self._current_search_task and not self._current_search_task.done():
            self._current_search_task.cancel()
            logger.info("Cancelled previous search task.")

        self._current_search_task = asyncio.create_task(self._search_flow(query))

    async def _search_flow(self, query: str) -> None:
        """Execute the search and update the UI accordingly."""
        results_list = self.query_one("#search-results", ListView)

        if not query:
            results_list.clear()
            results_list.append(ListItem(Label("No search results")))
            return

        # 1. Show loading state
        results_list.clear()
        results_list.append(ListItem(Label("Searching...")))

        if not self.search_service:
            logger.warning("Search service not initialized.")
            results_list.clear()
            results_list.append(
                ListItem(Label("Error: Search service not initialized."))
            )
            return

        try:
            # 2. Run the search
            results = await self.search_service.search(query)

            # 3. Render results or empty state
            results_list.clear()
            if not results:
                results_list.append(ListItem(Label("No search results found.")))
            else:
                for result in results:
                    results_list.append(SearchResultItem(result))

        except asyncio.CancelledError:
            logger.info("Search flow for '%s' was cancelled.", query)
            raise
        except Exception as e:
            logger.exception("Search failed for '%s': %s", query, e)
            results_list.clear()
            results_list.append(
                ListItem(Label("Error: Failed to retrieve search results."))
            )
            self.notify("Search failed. Please try again.", severity="error")

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle selection of a search result."""
        if event.list_view.id == "search-results":
            item = event.item
            if isinstance(item, SearchResultItem):
                self._current_song = item.result
                self._load_lyrics(item.result.artist, item.result.title)
                if self.play_callback:
                    try:
                        await self.play_callback(item.result)
                    except Exception as e:
                        logger.error("Error executing playback callback: %s", e)

    def _load_lyrics(self, artist: str, title: str) -> None:
        """Asynchronously load lyrics for the song, cancelling any pending request."""
        if self._lyrics_task and not self._lyrics_task.done():
            self._lyrics_task.cancel()
            logger.info("Cancelled pending lyrics task.")

        try:
            self.query_one("#lyrics-info", Static).update("Loading lyrics...")
        except Exception:
            logger.warning("Could not update #lyrics-info status to loading.")

        self._lyrics_task = asyncio.create_task(self._fetch_lyrics_async(artist, title))

    async def _fetch_lyrics_async(self, artist: str, title: str) -> None:
        """Fetch lyrics and update the UI panel, handling errors gracefully."""
        if not self.lyrics_callback:
            try:
                self.query_one("#lyrics-info", Static).update("Lyrics unavailable")
            except Exception:
                pass
            return

        try:
            result = await self.lyrics_callback(artist, title)
            if (
                self._current_song
                and self._current_song.artist == artist
                and self._current_song.title == title
            ):
                if result:
                    self.query_one("#lyrics-info", Static).update(result)
                else:
                    self.query_one("#lyrics-info", Static).update("Lyrics not found.")
        except asyncio.CancelledError:
            logger.info("Lyrics fetch for %s - %s was cancelled.", artist, title)
            raise
        except LyricsNotFoundError:
            if (
                self._current_song
                and self._current_song.artist == artist
                and self._current_song.title == title
            ):
                try:
                    self.query_one("#lyrics-info", Static).update("Lyrics not found.")
                except Exception:
                    pass
        except LyricsNetworkError:
            if (
                self._current_song
                and self._current_song.artist == artist
                and self._current_song.title == title
            ):
                try:
                    self.query_one("#lyrics-info", Static).update("Network error.")
                except Exception:
                    pass
        except Exception as e:
            logger.error("Unexpected error fetching lyrics: %s", e)
            if (
                self._current_song
                and self._current_song.artist == artist
                and self._current_song.title == title
            ):
                try:
                    self.query_one("#lyrics-info", Static).update("Lyrics not found.")
                except Exception:
                    pass

    def _update_status(self) -> None:
        """Update the now-playing status text based on playback state."""
        state = self.state_provider() if self.state_provider else PlaybackState.IDLE
        try:
            status_widget = self.query_one("#now-playing-info", Static)
        except Exception:
            return

        if state == PlaybackState.PLAYING and self._current_song:
            status_widget.update(
                f"Playing: {self._current_song.title} - {self._current_song.artist}"
            )
        elif state == PlaybackState.STARTING and self._current_song:
            status_widget.update(
                f"Starting: {self._current_song.title} - {self._current_song.artist}"
            )
        elif state == PlaybackState.PAUSED and self._current_song:
            status_widget.update(
                f"Paused: {self._current_song.title} - {self._current_song.artist}"
            )
        elif state == PlaybackState.FAILED:
            status_widget.update("Failed")
        elif state == PlaybackState.STOPPING:
            status_widget.update("Stopped")
        elif state == PlaybackState.IDLE:
            status_widget.update("Nothing playing")
        else:
            status_widget.update("Stopped")

    def action_toggle_lyrics(self) -> None:
        """Toggle the visibility of the lyrics panel."""
        lyrics_container = self.query_one("#lyrics-container")
        lyrics_container.display = not lyrics_container.display
        logger.info("Toggled lyrics panel visibility.")

    def action_help(self) -> None:
        """Display help notifications."""
        self.notify(
            "Help: Press 'q' to quit, '/' to search, 'l' to toggle lyrics.",
            title="Keyboard Shortcuts",
        )

    async def action_pause(self) -> None:
        """Pause or resume playback."""
        state = self.state_provider() if self.state_provider else PlaybackState.IDLE
        if state == PlaybackState.PLAYING:
            if self.pause_callback:
                await self.pause_callback()
        elif state == PlaybackState.PAUSED:
            if self.resume_callback:
                await self.resume_callback()

    async def action_stop_playback(self) -> None:
        """Stop playback."""
        if self._lyrics_task and not self._lyrics_task.done():
            self._lyrics_task.cancel()
        try:
            self.query_one("#lyrics-info", Static).update("Lyrics unavailable")
        except Exception:
            pass
        if self.stop_callback:
            await self.stop_callback()

    def action_cancel_search(self) -> None:
        """Cancel the current search task and reset the search input."""
        if self._current_search_task and not self._current_search_task.done():
            self._current_search_task.cancel()
            logger.info("Search task cancelled via Escape key.")
            self.notify("Search cancelled.", severity="information")

        search_input = self.query_one("#search-input", Input)
        if search_input.has_focus:
            search_input.value = ""
            search_input.screen.focus_next()

    def action_next(self) -> None:
        """Placeholder action for playing the next song."""
        self.notify("Next track requested.")

    def action_previous(self) -> None:
        """Placeholder action for playing the previous song."""
        self.notify("Previous track requested.")

    def action_seek_backward(self) -> None:
        """Placeholder action for seeking backward."""
        self.notify("Seek backward requested.")

    def action_seek_forward(self) -> None:
        """Placeholder action for seeking forward."""
        self.notify("Seek forward requested.")

    def action_volume_up(self) -> None:
        """Placeholder action for raising volume."""
        self.notify("Volume up requested.")

    def action_volume_down(self) -> None:
        """Placeholder action for lowering volume."""
        self.notify("Volume down requested.")

    def action_add_to_queue(self) -> None:
        """Placeholder action for adding a song to the queue."""
        self.notify("Add to queue requested.")

    def action_remove_from_queue(self) -> None:
        """Placeholder action for removing a song from the queue."""
        self.notify("Remove from queue requested.")

    def action_shuffle(self) -> None:
        """Placeholder action for shuffling the queue."""
        self.notify("Shuffle requested.")

    def action_repeat(self) -> None:
        """Placeholder action for toggling repeat mode."""
        self.notify("Repeat requested.")
