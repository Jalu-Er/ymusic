"""Playback service utilizing mpv JSON IPC events for state synchronization."""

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
_IPC_STARTUP_TIMEOUT: Final[float] = 5.0


class PlaybackService:
    """Manages the mpv playback process lifecycle.

    Synchronizes state via IPC events.
    """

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
        self._play_start_event: asyncio.Event | None = None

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

    def _change_state(self, new_state: PlaybackState) -> None:
        """Helper to transition states cleanly, log it, and wake up waiters."""
        old_state = self._state
        if old_state != new_state:
            self._state = new_state
            logger.info("State transition: %s -> %s", old_state, new_state)

            # Wake up play() waiter if state transitions to a final startup state
            if self._play_start_event:
                if new_state in (
                    PlaybackState.PLAYING,
                    PlaybackState.FAILED,
                    PlaybackState.IDLE,
                ):
                    self._play_start_event.set()

    async def play(self, stream_url: str) -> None:
        """Start playing a stream URL using mpv.

        If already playing or starting, stops current playback first.
        Waits until mpv actually starts rendering audio (PLAYING state) via IPC events.

        Args:
            stream_url: Direct URL of the playable audio stream.

        Raises:
            ValueError: If stream_url is empty.
            RuntimeError: If mpv fails to launch or exits immediately.
        """
        if not stream_url.strip():
            self._change_state(PlaybackState.FAILED)
            raise ValueError("Stream URL cannot be empty or whitespace-only.")

        # Stop existing playback if active
        if self._state in (
            PlaybackState.PLAYING,
            PlaybackState.STARTING,
            PlaybackState.PAUSED,
        ):
            logger.info("Active playback detected. Stopping before playing new stream.")
            await self.stop()

        self._change_state(PlaybackState.STARTING)
        self._play_start_event = asyncio.Event()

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
            self._change_state(PlaybackState.FAILED)
            logger.error("mpv executable not found. Make sure mpv is installed.")
            raise RuntimeError("mpv executable not found on the system.") from e
        except Exception as e:
            self._change_state(PlaybackState.FAILED)
            logger.exception("Failed to spawn mpv process.")
            raise RuntimeError(f"Failed to spawn mpv process: {e}") from e

        # Wait for the IPC socket file to be created by the spawned mpv process
        start_time = asyncio.get_event_loop().time()
        while not os.path.exists(self._socket_path):
            # Check if subprocess exited prematurely
            if self._process.returncode is not None:
                self._change_state(PlaybackState.FAILED)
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
                self._change_state(PlaybackState.FAILED)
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
            self._change_state(PlaybackState.FAILED)
            logger.exception("Failed to connect to mpv IPC socket.")
            # Cleanup process
            self._process.terminate()
            await self._process.wait()
            self._process = None
            raise RuntimeError(f"Failed to connect to mpv IPC socket: {e}") from e

        # Spawn asynchronous tasks to monitor process exit and consume IPC input
        self._monitor_task = asyncio.create_task(self._monitor_process(self._process))
        self._ipc_reader_task = asyncio.create_task(self._read_ipc())

        # Observe the pause property to receive unprompted pause/unpause
        # event notifications
        try:
            await self._send_command(["observe_property", 1, "pause"])
            logger.info("Registered pause property observation via IPC.")
        except Exception as e:
            logger.exception("Failed to send observe_property pause command: %s", e)
            await self.stop()
            self._change_state(PlaybackState.FAILED)
            raise RuntimeError(f"Failed to initialize IPC observation: {e}") from e

        # Wait for the reactive playback-restart IPC event to transition
        # state to PLAYING
        try:
            logger.info("Awaiting playback-restart IPC event...")
            await asyncio.wait_for(
                self._play_start_event.wait(), timeout=_IPC_STARTUP_TIMEOUT
            )

            if self._state == PlaybackState.FAILED:
                raise RuntimeError("mpv process exited or failed to start playback.")
            logger.info("Playback confirmed successfully via IPC.")
        except TimeoutError as e:
            logger.error("Timeout waiting for playback-restart event via IPC.")
            await self.stop()
            self._change_state(PlaybackState.FAILED)
            raise RuntimeError("mpv failed to start playing in time.") from e
        except asyncio.CancelledError:
            logger.info("Playback startup cancelled.")
            await self.stop()
            self._change_state(PlaybackState.FAILED)
            raise
        except Exception as e:
            logger.exception("Unexpected error during playback startup: %s", e)
            await self.stop()
            self._change_state(PlaybackState.FAILED)
            raise
        finally:
            self._play_start_event = None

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
            logger.info("Sending pause command to mpv.")
            try:
                await self._send_command(["set_property", "pause", True])
            except Exception as e:
                logger.exception("Failed to pause playback: %s", e)
                raise

    async def resume(self) -> None:
        """Resume playback if paused."""
        if self._state == PlaybackState.PAUSED:
            logger.info("Sending resume command to mpv.")
            try:
                await self._send_command(["set_property", "pause", False])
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
                    if self._state not in (
                        PlaybackState.STOPPING,
                        PlaybackState.IDLE,
                        PlaybackState.FAILED,
                    ):
                        logger.warning(
                            "IPC socket closed unexpectedly during active playback."
                        )
                        self._change_state(PlaybackState.FAILED)
                    break

                line_str = line.strip().decode("utf-8", errors="ignore")
                logger.debug("Received mpv IPC event: %s", line_str)

                try:
                    event_data = json.loads(line_str)
                except json.JSONDecodeError:
                    logger.warning("Malformed JSON received from IPC: %s", line_str)
                    continue

                event_name = event_data.get("event")
                if event_name == "playback-restart":
                    # Confirm that playback is successfully active
                    if self._state == PlaybackState.STARTING:
                        self._change_state(PlaybackState.PLAYING)
                elif event_name == "property-change":
                    prop_name = event_data.get("name")
                    prop_data = event_data.get("data")
                    if prop_name == "pause":
                        if prop_data is True:
                            self._change_state(PlaybackState.PAUSED)
                        elif prop_data is False:
                            if self._state == PlaybackState.PAUSED:
                                self._change_state(PlaybackState.PLAYING)
                elif event_name == "end-file":
                    reason = event_data.get("reason")
                    logger.info("mpv end-file event received. Reason: %s", reason)
                    if reason == "error":
                        self._change_state(PlaybackState.FAILED)
                    elif reason == "eof":
                        self._change_state(PlaybackState.IDLE)
                    elif reason == "stop":
                        if self._state not in (
                            PlaybackState.STOPPING,
                            PlaybackState.IDLE,
                        ):
                            self._change_state(PlaybackState.IDLE)

        except asyncio.CancelledError:
            logger.debug("Subprocess IPC reader task cancelled.")
            raise
        except Exception as e:
            logger.exception("Error in mpv IPC reader task: %s", e)
            if self._state not in (
                PlaybackState.STOPPING,
                PlaybackState.IDLE,
                PlaybackState.FAILED,
            ):
                self._change_state(PlaybackState.FAILED)

    async def _monitor_process(self, process: asyncio.subprocess.Process) -> None:
        """Monitor the subprocess and transition state when it exits."""
        return_code = None
        try:
            return_code = await process.wait()
            logger.info("mpv process exited with code %s", return_code)
        except asyncio.CancelledError:
            logger.debug("Subprocess monitoring task cancelled.")
            raise
        except Exception as e:
            logger.exception("Error while monitoring mpv process: %s", e)
        finally:
            # Transition state to IDLE/FAILED if we didn't initiate the
            # stop/failed state
            if self._state not in (PlaybackState.STOPPING, PlaybackState.FAILED):
                if return_code is not None and return_code != 0:
                    logger.warning(
                        "mpv process exited unexpectedly with code %s.", return_code
                    )
                    self._change_state(PlaybackState.FAILED)
                else:
                    logger.info("mpv process exited normally.")
                    self._change_state(PlaybackState.IDLE)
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
