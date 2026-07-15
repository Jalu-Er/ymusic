"""Playback service utilizing mpv."""

import asyncio
import logging

from ymusic.playback.model import PlaybackState

logger = logging.getLogger("ymusic.playback")


class PlaybackService:
    """Manages the mpv playback process lifecycle."""

    def __init__(self) -> None:
        """Initialize the playback service."""
        self._state: PlaybackState = PlaybackState.IDLE
        self._process: asyncio.subprocess.Process | None = None
        self._monitor_task: asyncio.Task[None] | None = None

    @property
    def state(self) -> PlaybackState:
        """Get the current playback state."""
        return self._state

    def is_playing(self) -> bool:
        """Check if currently playing.

        Returns:
            bool: True if state is PLAYING.
        """
        return self._state == PlaybackState.PLAYING

    async def play(self, stream_url: str) -> None:
        """Start playing a stream URL using mpv.

        If already playing or starting, stops current playback first.

        Args:
            stream_url: Direct URL of the playable audio stream.

        Raises:
            ValueError: If stream_url is empty.
            RuntimeError: If mpv fails to launch or exits immediately.
        """
        if not stream_url.strip():
            self._state = PlaybackState.FAILED
            raise ValueError("Stream URL cannot be empty or whitespace-only.")

        # Stop existing playback if active
        if self._state in (PlaybackState.PLAYING, PlaybackState.STARTING):
            await self.stop()

        self._state = PlaybackState.STARTING
        cmd = ["mpv", "--no-video", stream_url]
        logger.info("Starting mpv process with command: %s", cmd)

        try:
            self._process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
        except FileNotFoundError as e:
            self._state = PlaybackState.FAILED
            logger.error("mpv executable not found. Make sure mpv is installed.")
            raise RuntimeError("mpv executable not found on the system.") from e
        except Exception as e:
            self._state = PlaybackState.FAILED
            logger.exception("Failed to spawn mpv process.")
            raise RuntimeError(f"Failed to spawn mpv process: {e}") from e

        # Monitor task to handle unexpected process exits
        self._monitor_task = asyncio.create_task(self._monitor_process(self._process))

        # Startup timeout: check if process exits immediately
        try:
            # We wait for 0.5s to see if the process terminates immediately.
            # If the process terminates, wait() returns, which means it
            # failed (e.g. invalid URL, missing format, etc.)
            # If wait() does not return within 0.5s, wait_for raises
            # TimeoutError, which is our success path.
            await asyncio.wait_for(self._process.wait(), timeout=0.5)
            # If we reached here, the process exited early.
            self._state = PlaybackState.FAILED
            logger.error("mpv process exited immediately during startup.")
            raise RuntimeError("mpv process exited immediately during startup.")
        except TimeoutError:
            # The process is still running after 0.5s, which means it
            # started successfully.
            self._state = PlaybackState.PLAYING
            logger.info("Playback started successfully for stream: %s", stream_url)
        except asyncio.CancelledError:
            logger.info("Playback startup was cancelled.")
            await self.stop()
            self._state = PlaybackState.FAILED
            raise
        except Exception:
            await self.stop()
            self._state = PlaybackState.FAILED
            raise

    async def stop(self) -> None:
        """Stop the currently playing stream and clean up resources."""
        if self._state == PlaybackState.STOPPING:
            return

        self._state = PlaybackState.STOPPING
        logger.info("Stopping playback and cleaning up process.")

        # Cancel the monitor task to avoid state race conditions
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None

        if self._process:
            try:
                # Send SIGTERM to terminate gracefully
                self._process.terminate()
                try:
                    await asyncio.wait_for(self._process.wait(), timeout=2.0)
                except TimeoutError:
                    logger.warning("mpv process did not terminate. Killing process.")
                    self._process.kill()
                    await self._process.wait()
            except ProcessLookupError:
                # Process already dead
                pass
            except Exception as e:
                logger.exception("Error occurred during mpv process cleanup: %s", e)
            finally:
                self._process = None

        self._state = PlaybackState.IDLE
        logger.info("Playback stopped and service is idle.")

    async def pause(self) -> None:
        """Pause playback if playing."""
        if (
            self._state == PlaybackState.PLAYING
            and self._process
            and self._process.stdin
        ):
            logger.info("Pausing playback.")
            try:
                self._process.stdin.write(b"cycle pause\n")
                await self._process.stdin.drain()
                self._state = PlaybackState.PAUSED
            except Exception as e:
                logger.exception("Failed to pause playback: %s", e)

    async def resume(self) -> None:
        """Resume playback if paused."""
        if (
            self._state == PlaybackState.PAUSED
            and self._process
            and self._process.stdin
        ):
            logger.info("Resuming playback.")
            try:
                self._process.stdin.write(b"cycle pause\n")
                await self._process.stdin.drain()
                self._state = PlaybackState.PLAYING
            except Exception as e:
                logger.exception("Failed to resume playback: %s", e)

    async def _monitor_process(self, process: asyncio.subprocess.Process) -> None:
        """Monitor the subprocess and transition state when it exits."""
        try:
            return_code = await process.wait()
            logger.info("mpv process exited with code %s", return_code)
        except asyncio.CancelledError:
            logger.debug("Subprocess monitoring task cancelled.")
            raise
        except Exception as e:
            logger.exception("Error while monitoring mpv process: %s", e)
        finally:
            # Only transition to IDLE if we didn't initiate the stop or fail state
            if self._state not in (PlaybackState.STOPPING, PlaybackState.FAILED):
                self._state = PlaybackState.IDLE
