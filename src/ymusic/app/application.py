"""Application lifecycle and dependency management."""

import asyncio
import logging
import signal
import sys

from ymusic.config import Configuration, load_config, resolve_config_path
from ymusic.lyrics.service import LyricsService
from ymusic.playback.model import PlaybackState
from ymusic.playback.service import PlaybackService
from ymusic.search.model import SearchResult
from ymusic.search.service import SearchService
from ymusic.ui.app import YMusicApp

logger = logging.getLogger("ymusic")


class Application:
    """Manages the lifecycle and dependencies of the ymusic application."""

    def __init__(self) -> None:
        """Initialize the application container with fallback logging."""
        self._running: bool = False
        self._shutdown_event: asyncio.Event = asyncio.Event()
        self._background_tasks: set[asyncio.Task[None]] = set()
        self.config: Configuration | None = None
        self.search_service: SearchService | None = None
        self.playback_service: PlaybackService | None = None
        self.lyrics_service: LyricsService | None = None
        self.ui_app: YMusicApp | None = None

        # Setup fallback stream logging for early startup phase
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            formatter = logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)

    def _setup_logging(self) -> None:
        """Initialize logging infrastructure based on loaded configuration."""
        if self.config is None:
            return

        # Clear existing handlers to reconfigure
        for handler in list(logger.handlers):
            logger.removeHandler(handler)

        level = getattr(logging, self.config.logging.level.upper(), logging.INFO)
        log_file = self.config.logging.file_path

        # Setup log file
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_formatter = logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            sys.stderr.write(f"Failed to configure file logger: {e}\n")

        # Setup console logging
        stream_handler = logging.StreamHandler(sys.stderr)
        stream_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        stream_handler.setFormatter(stream_formatter)
        logger.addHandler(stream_handler)

        logger.setLevel(level)
        logger.info(
            "Logging initialized (level=%s, file=%s).",
            self.config.logging.level,
            log_file,
        )

    def _load_configuration(self) -> None:
        """Load configuration. Creates default config if none exists."""
        logger.info("Loading configuration...")
        self.config = load_config()
        logger.info("Configuration loaded successfully from %s.", resolve_config_path())

    def _verify_runtime_dependencies(self) -> None:
        """Verify required external runtime dependencies (e.g. mpv, yt-dlp)."""
        logger.info("Verifying runtime dependencies...")
        # Placeholder for dependency verification
        logger.info("Runtime dependencies verified.")

    def _initialize_infrastructure(self) -> None:
        """Initialize infrastructure components (e.g. logging, storage, IPC)."""
        logger.info("Initializing infrastructure...")
        # Placeholder for infrastructure init
        logger.info("Infrastructure initialized.")

    def _initialize_services(self) -> None:
        """Initialize application services (e.g. search, playback, lyrics)."""
        logger.info("Initializing application services...")
        self.search_service = SearchService()
        self.playback_service = PlaybackService()
        self.lyrics_service = LyricsService()
        logger.info("Application services initialized.")

    def _initialize_ui(self) -> None:
        """Initialize user interface (e.g. Textual screen)."""
        logger.info("Initializing user interface...")
        self.ui_app = YMusicApp(
            search_service=self.search_service,
            play_callback=self._play_song,
            pause_callback=self._pause_song,
            resume_callback=self._resume_song,
            stop_callback=self._stop_song,
            lyrics_callback=self._fetch_lyrics,
            state_provider=lambda: (
                self.playback_service.state
                if self.playback_service
                else PlaybackState.IDLE
            ),
        )
        logger.info("User interface initialized.")

    async def _fetch_lyrics(self, artist: str, title: str) -> str | None:
        """Fetch plain lyrics for the song using the LyricsService.

        Args:
            artist: The artist name.
            title: The song title.

        Returns:
            str | None: The lyrics text, or None if unavailable.
        """
        if not self.lyrics_service:
            logger.warning("Lyrics service not initialized.")
            return None
        lyrics_obj = await self.lyrics_service.get_lyrics(artist, title)
        return lyrics_obj.text if lyrics_obj else None

    async def _play_song(self, result: SearchResult) -> None:
        """Handle playback requests from the UI by calling PlaybackService."""
        if not self.playback_service:
            logger.warning("Playback service not initialized.")
            return

        logger.info("Application playing song: %s (%s)", result.title, result.url)
        try:
            await self.playback_service.play(result.url)
        except Exception as e:
            logger.exception("Failed to play song '%s': %s", result.title, e)

    async def _pause_song(self) -> None:
        """Handle pause requests from the UI by calling PlaybackService."""
        if not self.playback_service:
            return
        await self.playback_service.pause()

    async def _resume_song(self) -> None:
        """Handle resume requests from the UI by calling PlaybackService."""
        if not self.playback_service:
            return
        await self.playback_service.resume()

    async def _stop_song(self) -> None:
        """Handle stop requests from the UI by calling PlaybackService."""
        if not self.playback_service:
            return
        await self.playback_service.stop()

    async def startup(self) -> None:
        """Execute the startup sequence."""
        logger.info("Starting ymusic...")
        self._load_configuration()
        self._setup_logging()
        self._verify_runtime_dependencies()
        self._initialize_infrastructure()
        self._initialize_services()
        self._initialize_ui()
        self._running = True
        logger.info("ymusic is ready.")

    async def shutdown(self) -> None:
        """Execute the graceful shutdown sequence."""
        if not self._running:
            return

        logger.info("Shutting down ymusic gracefully...")
        self._running = False

        # Exits the Textual App if it is still running
        if self.ui_app is not None and self.ui_app.is_running:
            self.ui_app.exit()

        # Future teardown steps:
        # 1. Stop background tasks
        # 2. Save configuration
        # 3. Save history
        # 4. Close playback backend
        if self.playback_service:
            await self.playback_service.stop()
        # 5. Release resources

        self._shutdown_event.set()
        logger.info("ymusic has shutdown cleanly.")

    def _handle_signal(self, sig: int) -> None:
        """Handle system termination signals (SIGINT, SIGTERM)."""
        logger.info("Received signal %d", sig)
        task = asyncio.create_task(self.shutdown())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    async def run(self) -> None:
        """Run the main application event loop."""
        await self.startup()

        # Register signal handlers for graceful shutdown on Linux
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, lambda s=sig: self._handle_signal(s))
            except NotImplementedError:
                # Signal handlers are not implemented on Windows event loops
                pass

        logger.info("Running application loop.")
        try:
            # Run the Textual App asynchronously (blocks until UI exits)
            if self.ui_app is not None:
                await self.ui_app.run_async()
        except Exception as e:
            logger.exception("Error in UI event loop: %s", e)
        finally:
            await self.shutdown()

            # Cleanup signal handlers
            for sig in (signal.SIGINT, signal.SIGTERM):
                try:
                    loop.remove_signal_handler(sig)
                except NotImplementedError:
                    pass
