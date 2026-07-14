"""Textual terminal user interface for ymusic."""

import logging
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Static

logger = logging.getLogger("ymusic")


class YMusicApp(App[None]):
    """The main Textual application for ymusic."""

    TITLE = "ymusic"
    SUB_TITLE = "YouTube Music Player"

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
        Binding("/", "focus_search", "Search", show=True),
        Binding("n", "next", "Next", show=True),
        Binding("p", "previous", "Prev", show=True),
        Binding("l", "toggle_lyrics", "Toggle Lyrics", show=True),
        Binding("question_mark", "help", "Help", show=True),
        Binding("left", "seek_backward", "Seek Back", show=False),
        Binding("right", "seek_forward", "Seek Fwd", show=False),
        Binding("up", "volume_up", "Vol Up", show=False),
        Binding("down", "volume_down", "Vol Down", show=False),
        Binding("a", "add_to_queue", "Add", show=False),
        Binding("delete", "remove_from_queue", "Remove", show=False),
        Binding("s", "shuffle", "Shuffle", show=False),
        Binding("r", "repeat", "Repeat", show=False),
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

    def action_pause(self) -> None:
        """Placeholder action for pausing/resuming playback."""
        self.notify("Playback pause/resume requested.")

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
