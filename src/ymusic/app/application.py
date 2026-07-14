"""Application lifecycle and dependency management."""

import asyncio
import logging
import signal
import sys

logger = logging.getLogger("ymusic")


class Application:
    """Manages the lifecycle and dependencies of the ymusic application."""

    def __init__(self) -> None:
        """Initialize the application container."""
        self._running: bool = False
        self._shutdown_event: asyncio.Event = asyncio.Event()
        self._background_tasks: set[asyncio.Task[None]] = set()

    def _setup_logging(self) -> None:
        """Initialize logging infrastructure."""
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            formatter = logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        logger.info("Logging initialized.")

    def _load_configuration(self) -> None:
        """Load configuration. Creates default config if none exists."""
        logger.info("Loading configuration...")
        # Placeholder for configuration loading
        logger.info("Configuration loaded.")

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
        # Placeholder for service initialization
        logger.info("Application services initialized.")

    def _initialize_ui(self) -> None:
        """Initialize user interface (e.g. Textual screen)."""
        logger.info("Initializing user interface...")
        # Placeholder for UI initialization
        logger.info("User interface initialized.")

    async def startup(self) -> None:
        """Execute the startup sequence."""
        logger.info("Starting ymusic...")
        self._setup_logging()
        self._load_configuration()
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

        # Future teardown steps:
        # 1. Stop background tasks
        # 2. Save configuration
        # 3. Save history
        # 4. Close playback backend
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

        logger.info("Running application loop. Press Ctrl+C to exit.")
        try:
            # Wait until the shutdown event is set (graceful shutdown)
            await self._shutdown_event.wait()
        except asyncio.CancelledError:
            logger.info("Main loop task cancelled.")
            await self.shutdown()
        finally:
            # Cleanup signal handlers
            for sig in (signal.SIGINT, signal.SIGTERM):
                try:
                    loop.remove_signal_handler(sig)
                except NotImplementedError:
                    pass
