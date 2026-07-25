"""Tests for the ymusic playback subsystem utilizing IPC."""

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
    """Mock implementation of asyncio.StreamReader for IPC."""

    def __init__(self, responses: list[bytes] | None = None) -> None:
        self.responses = responses or []
        self.read_index = 0
        self._readline_event = asyncio.Event()

    async def readline(self) -> bytes:
        if self.read_index < len(self.responses):
            res = self.responses[self.read_index]
            self.read_index += 1
            return res
        # Block indefinitely until task is cancelled
        await self._readline_event.wait()
        return b""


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
    """Test successful play flow and state transitions."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mock_exec = mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    async def mock_wait_for_startup(fut: Any, timeout: float | None = None) -> Any:
        if timeout == 0.5:
            # Process doesn't exit, raises TimeoutError (success path)
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_startup)

    await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.PLAYING
    assert service.is_playing() is True
    mock_exec.assert_called_once()
    assert ".sock" in mock_exec.call_args[0][2]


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

    async def mock_wait_for_startup(fut: Any, timeout: float | None = None) -> Any:
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_startup)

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

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    async def mock_wait_for_play(fut: Any, timeout: float | None = None) -> Any:
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_play)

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

    async def mock_wait_for_timeout_kills(
        fut: Any, timeout: float | None = None
    ) -> Any:
        if timeout in (0.5, 2.0):
            # 0.5s play check, 2.0s terminate check both time out
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_timeout_kills)

    await service.play("https://example.com/stream.mp3")
    await service.stop()

    assert mock_proc._terminate_called is True
    assert mock_proc._kill_called is True
    assert service.state == PlaybackState.IDLE


@pytest.mark.asyncio
async def test_monitor_task_triggers_idle(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test that the monitor task resets state to IDLE when process exits."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    async def mock_wait_for_monitor(fut: Any, timeout: float | None = None) -> Any:
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_monitor)

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Simulate process terminating on its own
    mock_proc._wait_event.set()
    await asyncio.sleep(0.05)  # Let monitor task run

    assert service.state == PlaybackState.IDLE


@pytest.mark.asyncio
async def test_pause_resume(
    mocker: MockerFixture, mock_socket_and_unlink: dict[str, bool]
) -> None:
    """Test pause and resume commands over IPC."""
    service = PlaybackService()
    mock_proc = MockProcess()
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    reader = MockStreamReader()
    writer = MockStreamWriter()
    mocker.patch("asyncio.open_unix_connection", return_value=(reader, writer))

    async def mock_wait_for_play(fut: Any, timeout: float | None = None) -> Any:
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_play)

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Pause
    await service.pause()
    assert service.state == PlaybackState.PAUSED
    assert len(writer.written_data) == 1
    pause_payload = json.loads(writer.written_data[0].decode("utf-8").strip())
    assert pause_payload == {"command": ["set_property", "pause", True]}

    # Resume
    await service.resume()
    assert service.state == PlaybackState.PLAYING
    assert len(writer.written_data) == 2
    resume_payload = json.loads(writer.written_data[1].decode("utf-8").strip())
    assert resume_payload == {"command": ["set_property", "pause", False]}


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

    # os.path.exists always returns False to simulate socket not created
    mocker.patch("os.path.exists", return_value=False)

    with pytest.raises(RuntimeError, match="mpv IPC socket was not created in time"):
        await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.FAILED
    assert mock_proc._terminate_called is True
