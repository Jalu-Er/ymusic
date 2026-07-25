"""Tests for the ymusic playback subsystem utilizing IPC events."""

import asyncio
import json
import os
from typing import Any

import pytest
from pytest_mock import MockerFixture

from ymusic.playback.model import PlaybackState
from ymusic.playback.service import PlaybackService


class MockStreamWriter:
    """Mock implementation of asyncio.StreamWriter for IPC."""

    def __init__(self) -> None:
        self.written_data: list[bytes] = []
        self._is_closed = False

    def write(self, data: bytes) -> None:
        self.written_data.append(data)

    async def drain(self) -> None:
        pass

    def close(self) -> None:
        self._is_closed = True

    async def wait_closed(self) -> None:
        pass


class MockStreamReader:
    """Mock implementation of asyncio.StreamReader using a queue for IPC events."""

    def __init__(self) -> None:
        self.queue: asyncio.Queue[bytes] = asyncio.Queue()

    def feed_data(self, data: bytes) -> None:
        """Feed a line of JSON event into the reader queue."""
        self.queue.put_nowait(data)

    async def readline(self) -> bytes:
        try:
            return await self.queue.get()
        except asyncio.CancelledError:
            raise


class MockProcess:
    """Mock implementation of asyncio.subprocess.Process."""

    def __init__(
        self, returncode: int | None = None, startup_crash: bool = False
    ) -> None:
        self.returncode = returncode
        self.pid = 1234
        self.startup_crash = startup_crash
        self._terminate_called = False
        self._kill_called = False
        self._wait_event = asyncio.Event()
        if startup_crash:
            self.returncode = 1
            self._wait_event.set()

    async def wait(self) -> int:
        if self.startup_crash:
            return 1
        if self.returncode is not None:
            return self.returncode
        await self._wait_event.wait()
        return self.returncode if self.returncode is not None else 0

    def terminate(self) -> None:
        self._terminate_called = True
        self.returncode = 0
        self._wait_event.set()

    def kill(self) -> None:
        self._kill_called = True
        self.returncode = 0
        self._wait_event.set()


@pytest.fixture
def mock_socket_and_unlink(mocker: MockerFixture) -> dict[str, bool]:
    """Mock socket path checks and cleanup."""
    state = {"exists": True}
    original_exists = os.path.exists
    mocker.patch(
        "os.path.exists",
        side_effect=lambda path: (
            state["exists"] if ".sock" in str(path) else original_exists(path)
        ),
    )
    mocker.patch("os.unlink", return_value=None)
    return state


@pytest.mark.asyncio
async def test_play_success(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test successful play flow waiting for playback-restart event."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mock_exec = mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    # Feed the event needed to confirm startup success
    reader.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.PLAYING
    assert service.is_playing() is True
    mock_exec.assert_called_once()
    assert ".sock" in mock_exec.call_args[0][2]

    # Verify observe_property and command payloads
    assert len(writer.written_data) == 1
    observe_payload = json.loads(writer.written_data[0].decode("utf-8").strip())
    assert observe_payload == {"command": ["observe_property", 1, "pause"]}


@pytest.mark.asyncio
async def test_play_startup_crash(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test play failure when mpv exits immediately."""
    service = PlaybackService()
    mock_proc = MockProcess(startup_crash=True)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    # Set mock socket file to not exist so it loops and checks return code
    mock_socket_and_unlink["exists"] = False

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    with pytest.raises(
        RuntimeError, match="mpv process exited immediately during startup"
    ):
        await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.FAILED
    assert service.is_playing() is False


@pytest.mark.asyncio
async def test_play_mpv_not_installed(mocker: MockerFixture) -> None:
    """Test play failure when mpv is not installed."""
    service = PlaybackService()
    mocker.patch(
        "asyncio.create_subprocess_exec",
        side_effect=FileNotFoundError("No such file or directory"),
    )

    with pytest.raises(RuntimeError, match="mpv executable not found on the system"):
        await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.FAILED
    assert service.is_playing() is False


@pytest.mark.asyncio
async def test_play_empty_url() -> None:
    """Test validation of stream URL."""
    service = PlaybackService()
    with pytest.raises(ValueError, match="Stream URL cannot be empty"):
        await service.play("   ")
    assert service.state == PlaybackState.FAILED


@pytest.mark.asyncio
async def test_stop(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test stop flow and proper cleanup."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    reader.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    await service.stop()

    assert service.state == PlaybackState.IDLE
    assert mock_proc._terminate_called is True
    assert writer._is_closed is True
    assert service._socket_path is None


@pytest.mark.asyncio
async def test_repeated_stop() -> None:
    """Test that repeated stops behave gracefully."""
    service = PlaybackService()

    # Stop when already idle
    await service.stop()
    assert service.state == PlaybackState.IDLE


@pytest.mark.asyncio
async def test_repeated_play(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test that playing again terminates previous process."""
    service = PlaybackService()
    mock_proc1 = MockProcess()
    mock_proc2 = MockProcess()

    mock_exec = mocker.patch(
        "asyncio.create_subprocess_exec", side_effect=[mock_proc1, mock_proc2]
    )

    reader1 = MockStreamReader()
    writer1 = MockStreamWriter()
    reader2 = MockStreamReader()
    writer2 = MockStreamWriter()
    mocker.patch(
        "asyncio.open_unix_connection",
        side_effect=[(reader1, writer1), (reader2, writer2)],
    )

    # Feed events
    reader1.feed_data(b'{"event": "playback-restart"}\n')
    reader2.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream1.mp3")
    assert service.state == PlaybackState.PLAYING

    await service.play("https://example.com/stream2.mp3")
    assert service.state == PlaybackState.PLAYING

    assert mock_proc1._terminate_called is True
    assert mock_exec.call_count == 2


@pytest.mark.asyncio
async def test_stop_timeout_kills(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test that stop falls back to kill if terminate hangs."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    reader.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream.mp3")

    async def mock_wait_for_timeout_kills(
        fut: Any, timeout: float | None = None
    ) -> Any:
        if timeout == 2.0:
            # Simulate terminate check timeout
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_timeout_kills)

    await service.stop()

    assert mock_proc._terminate_called is True
    assert mock_proc._kill_called is True
    assert service.state == PlaybackState.IDLE


@pytest.mark.asyncio
async def test_monitor_task_triggers_idle(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test that the monitor task resets state to IDLE when process exits normally."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    reader.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Simulate process terminating normally on its own
    mock_proc.returncode = 0
    mock_proc._wait_event.set()
    await asyncio.sleep(0.05)  # Let monitor task run

    assert service.state == PlaybackState.IDLE


@pytest.mark.asyncio
async def test_pause_resume_events(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test state changes mapped to IPC property-change pause events."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    reader.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Pause command does not change state directly; instead the IPC reader does
    await service.pause()
    assert service.state == PlaybackState.PLAYING  # still playing until event processed

    reader.feed_data(
        b'{"event": "property-change", "id": 1, "name": "pause", "data": true}\n'
    )
    await asyncio.sleep(0.05)  # Let event process
    assert service.state == PlaybackState.PAUSED

    # Resume command does not change state directly
    await service.resume()
    assert service.state == PlaybackState.PAUSED

    reader.feed_data(
        b'{"event": "property-change", "id": 1, "name": "pause", "data": false}\n'
    )
    await asyncio.sleep(0.05)
    assert service.state == PlaybackState.PLAYING


@pytest.mark.asyncio
async def test_end_file_events(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test state updates based on end-file events (eof and error)."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    # Test EOF
    reader.feed_data(b'{"event": "playback-restart"}\n')
    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    reader.feed_data(b'{"event": "end-file", "reason": "eof"}\n')
    await asyncio.sleep(0.05)
    assert service.state == PlaybackState.IDLE

    # Test Error
    reader.feed_data(b'{"event": "playback-restart"}\n')
    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    reader.feed_data(b'{"event": "end-file", "reason": "error"}\n')
    await asyncio.sleep(0.05)
    assert service.state == PlaybackState.FAILED


@pytest.mark.asyncio
async def test_unexpected_socket_close(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test state changes to FAILED when the IPC socket closes unexpectedly."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    reader.feed_data(b'{"event": "playback-restart"}\n')
    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Feeding EOF (None or empty bytes) on readline
    reader.feed_data(b"")
    await asyncio.sleep(0.05)

    assert service.state == PlaybackState.FAILED


@pytest.mark.asyncio
async def test_duplicate_event_handling(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test that multiple identical events do not cause duplicate state transitions."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    # Feed two playback-restart events
    reader.feed_data(b'{"event": "playback-restart"}\n')
    reader.feed_data(b'{"event": "playback-restart"}\n')

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Modify state transition logger verification
    spy = mocker.spy(service, "_change_state")
    await asyncio.sleep(0.05)

    # _change_state should not be called again since we were already in PLAYING state
    spy.assert_not_called()


@pytest.mark.asyncio
async def test_ipc_connection_refused(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test play failure when IPC connection is refused."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    mocker.patch(
        "asyncio.open_unix_connection",
        side_effect=ConnectionRefusedError("Connection refused"),
    )

    with pytest.raises(RuntimeError, match="Failed to connect to mpv IPC socket"):
        await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.FAILED


@pytest.mark.asyncio
async def test_ipc_socket_creation_timeout(mocker: MockerFixture) -> None:
    """Test play failure when socket file is never created."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    mocker.patch("os.path.exists", return_value=False)

    with pytest.raises(RuntimeError, match="mpv IPC socket was not created in time"):
        await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.FAILED
    assert mock_proc._terminate_called is True
