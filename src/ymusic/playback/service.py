"""Playback service utilizing mpv JSON IPC."""

import asyncio
import json
import logging
import os
import tempfile
import uuid
from typing import Any, Final

from ymusic.playback.model import PlaybackState

logger = logging.getLogger("ymusic.playback")

# IPC startup timeout in seconds
_IPC_STARTUP_TIMEOUT: Final[float] = 2.0


class PlaybackService:
    """Manages the mpv playback process lifecycle via JSON IPC."""

    def __init__(self) -> None:
        """Initialize the playback service."""
        self._state: PlaybackState = PlaybackState.IDLE
        self._process: asyncio.subprocess.Process | None = None
        self._monitor_task: asyncio.Task[None] | None = None
        self._ipc_reader_task: asyncio.Task[None] | None = None
        self._ipc_reader: asyncio.StreamReader | None = None
        self._ipc_writer: asyncio.StreamWriter | None = None
        self._socket_path: str | None = None
        self._background_tasks: set[asyncio.Task[Any]] = set()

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
        if self._state in (
            PlaybackState.PLAYING,
            PlaybackState.STARTING,
            PlaybackState.PAUSED,
        ):
            logger.info("Active playback detected. Stopping before playing new stream.")
            await self.stop()

        self._state = PlaybackState.STARTING
        logger.info("Transitioned state to %s", self._state)

        # Generate a unique Unix domain socket path for this playback session
        socket_id = uuid.uuid4().hex
        self._socket_path = os.path.join(
            tempfile.gettempdir(), f"ymusic_mpv_{socket_id}.sock"
        )

        cmd = [
            "mpv",
            "--no-video",
            f"--input-ipc-server={self._socket_path}",
            stream_url,
        ]
        logger.info("Starting mpv process with command: %s", cmd)

        try:
            self._process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            logger.info("Spawned mpv subprocess with PID %d", self._process.pid)
        except FileNotFoundError as e:
            self._state = PlaybackState.FAILED
            logger.error("mpv executable not found. Make sure mpv is installed.")
            raise RuntimeError("mpv executable not found on the system.") from e
        except Exception as e:
            self._state = PlaybackState.FAILED
            logger.exception("Failed to spawn mpv process.")
            raise RuntimeError(f"Failed to spawn mpv process: {e}") from e

        # Wait for the IPC socket file to be created by the spawned mpv process
        start_time = asyncio.get_event_loop().time()
        while not os.path.exists(self._socket_path):
            # Check if subprocess exited prematurely
            if self._process.returncode is not None:
                self._state = PlaybackState.FAILED
                logger.error(
                    "mpv process exited immediately with code %s during startup.",
                    self._process.returncode,
                )
                raise RuntimeError("mpv process exited immediately during startup.")

            if asyncio.get_event_loop().time() - start_time > _IPC_STARTUP_TIMEOUT:
                logger.error(
                    "Timeout waiting for IPC socket creation at %s", self._socket_path
                )
                # Cleanup the timed out process
                self._process.terminate()
                await self._process.wait()
                self._process = None
                self._state = PlaybackState.FAILED
                raise RuntimeError("mpv IPC socket was not created in time.")

            await asyncio.sleep(0.05)

        # Establish the IPC socket connection
        try:
            logger.info("Connecting to mpv IPC socket: %s", self._socket_path)
            reader, writer = await asyncio.open_unix_connection(self._socket_path)
            self._ipc_reader = reader
            self._ipc_writer = writer
            logger.info("Successfully connected to mpv IPC server.")
        except Exception as e:
            self._state = PlaybackState.FAILED
            logger.exception("Failed to connect to mpv IPC socket.")
            # Cleanup process
            self._process.terminate()
            await self._process.wait()
            self._process = None
            raise RuntimeError(f"Failed to connect to mpv IPC socket: {e}") from e

        # Spawn asynchronous tasks to monitor process exit and consume IPC input
        self._monitor_task = asyncio.create_task(self._monitor_process(self._process))
        self._ipc_reader_task = asyncio.create_task(self._read_ipc())

        # Perform startup check: ensure process doesn't die immediately after connecting
        try:
            await asyncio.wait_for(self._process.wait(), timeout=0.5)
            # Process terminated early
            self._state = PlaybackState.FAILED
            logger.error("mpv process exited immediately after IPC connection.")
            raise RuntimeError("mpv process exited immediately during startup.")
        except TimeoutError:
            # Process is still running successfully
            self._state = PlaybackState.PLAYING
            logger.info("Transitioned state to %s", self._state)
            logger.info("Playback started successfully for stream: %s", stream_url)
        except asyncio.CancelledError:
            logger.info("Playback startup cancelled.")
            await self.stop()
            self._state = PlaybackState.FAILED
            raise
        except Exception as e:
            logger.exception("Unexpected error during playback startup check: %s", e)
            await self.stop()
            self._state = PlaybackState.FAILED
            raise

    async def stop(self) -> None:
        """Stop the currently playing stream and clean up all resources."""
        if self._state == PlaybackState.STOPPING:
            logger.debug("Stop operation already in progress.")
            return

        old_state = self._state
        self._state = PlaybackState.STOPPING
        logger.info("Transitioned state to %s (previous: %s)", self._state, old_state)

        # 1. Cancel background monitoring tasks
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None

        if self._ipc_reader_task and not self._ipc_reader_task.done():
            self._ipc_reader_task.cancel()
            try:
                await self._ipc_reader_task
            except asyncio.CancelledError:
                pass
            self._ipc_reader_task = None

        # 2. Close IPC connection
        if self._ipc_writer:
            try:
                # Send graceful quit command before killing the process
                payload = {"command": ["quit"]}
                message = json.dumps(payload) + "\n"
                self._ipc_writer.write(message.encode("utf-8"))
                await self._ipc_writer.drain()
            except Exception as e:
                logger.debug("Failed to send graceful IPC quit command: %s", e)

            try:
                self._ipc_writer.close()
                await self._ipc_writer.wait_closed()
            except Exception as e:
                logger.debug("Error while closing IPC writer: %s", e)
            finally:
                self._ipc_writer = None
                self._ipc_reader = None

        # 3. Clean up the mpv process
        if self._process:
            try:
                self._process.terminate()
                try:
                    await asyncio.wait_for(self._process.wait(), timeout=2.0)
                    logger.info("mpv process terminated gracefully.")
                except TimeoutError:
                    logger.warning("mpv process did not terminate. Killing process.")
                    self._process.kill()
                    await self._process.wait()
                    logger.info("mpv process killed successfully.")
            except ProcessLookupError:
                # Process already dead
                pass
            except Exception as e:
                logger.exception("Error occurred during mpv process cleanup: %s", e)
            finally:
                self._process = None

        # 4. Remove socket file from filesystem
        if self._socket_path:
            try:
                if os.path.exists(self._socket_path):
                    os.unlink(self._socket_path)
                    logger.info("Removed IPC socket file: %s", self._socket_path)
            except Exception as e:
                logger.warning("Failed to remove socket file: %s", e)
            finally:
                self._socket_path = None

        self._state = PlaybackState.IDLE
        logger.info("Transitioned state to %s", self._state)
        logger.info("Playback stopped and service is idle.")

    async def pause(self) -> None:
        """Pause playback if playing."""
        if self._state == PlaybackState.PLAYING:
            logger.info("Pausing playback.")
            try:
                await self._send_command(["set_property", "pause", True])
                self._state = PlaybackState.PAUSED
                logger.info("Transitioned state to %s", self._state)
            except Exception as e:
                logger.exception("Failed to pause playback: %s", e)
                raise

    async def resume(self) -> None:
        """Resume playback if paused."""
        if self._state == PlaybackState.PAUSED:
            logger.info("Resuming playback.")
            try:
                await self._send_command(["set_property", "pause", False])
                self._state = PlaybackState.PLAYING
                logger.info("Transitioned state to %s", self._state)
            except Exception as e:
                logger.exception("Failed to resume playback: %s", e)
                raise

    async def _send_command(self, command: list[Any]) -> None:
        """Send a JSON IPC command to the mpv process.

        Args:
            command: The command and its arguments.
        """
        if not self._ipc_writer:
            raise RuntimeError("No active IPC connection writer to mpv.")

        payload = {"command": command}
        message = json.dumps(payload) + "\n"
        logger.debug("Sending IPC command: %s", payload)

        self._ipc_writer.write(message.encode("utf-8"))
        await self._ipc_writer.drain()

    async def _read_ipc(self) -> None:
        """Continuously read lines from the IPC socket connection."""
        try:
            while self._ipc_reader:
                line = await self._ipc_reader.readline()
                if not line:
                    logger.info("mpv IPC connection reached EOF.")
                    break
                logger.debug(
                    "Received mpv IPC event: %s",
                    line.strip().decode("utf-8", errors="ignore"),
                )
        except asyncio.CancelledError:
            logger.debug("Subprocess IPC reader task cancelled.")
            raise
        except Exception as e:
            logger.exception("Error in mpv IPC reader task: %s", e)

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
            # Transition state to IDLE if we didn't initiate the stop/failed state
            if self._state not in (PlaybackState.STOPPING, PlaybackState.FAILED):
                self._state = PlaybackState.IDLE
                logger.info(
                    "Unexpected process exit. Transitioned state to %s", self._state
                )
                # Clean up resources in background
                task = asyncio.create_task(self._cleanup_resources_on_exit())
                self._background_tasks.add(task)
                task.add_done_callback(self._background_tasks.discard)

    async def _cleanup_resources_on_exit(self) -> None:
        """Clean up IPC socket and writers when process exits unexpectedly."""
        logger.info("Cleaning up remaining resources after process exit.")

        if self._ipc_reader_task and not self._ipc_reader_task.done():
            self._ipc_reader_task.cancel()

        if self._ipc_writer:
            try:
                self._ipc_writer.close()
            except Exception:
                pass
            self._ipc_writer = None
            self._ipc_reader = None

        if self._socket_path:
            try:
                if os.path.exists(self._socket_path):
                    os.unlink(self._socket_path)
                    logger.info(
                        "Removed socket file on unexpected exit: %s", self._socket_path
                    )
            except Exception as e:
                logger.warning("Failed to remove socket file on exit: %s", e)
            finally:
                self._socket_path = None

        self._process = None
