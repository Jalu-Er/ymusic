"""Tests for the ymusic playback subsystem."""

import asyncio

import pytest
from pytest_mock import MockerFixture

from ymusic.playback.model import PlaybackState
from ymusic.playback.service import PlaybackService


class MockStream:
    """Mock implementation of asyncio.StreamWriter."""

    def __init__(self) -> None:
        self.written_data = b""

    def write(self, data: bytes) -> None:
        self.written_data += data

    async def drain(self) -> None:
        pass


class MockProcess:
    """Mock implementation of asyncio.subprocess.Process."""

    def __init__(self, returncode: int = 0, startup_crash: bool = False) -> None:
        """Initialize the mock process."""
        self.returncode = returncode
        self.startup_crash = startup_crash
        self._wait_called = False
        self._terminate_called = False
        self._kill_called = False
        self.stdin = MockStream()
        self._wait_event = asyncio.Event()
        if startup_crash:
            self._wait_event.set()

    async def wait(self) -> int:
        """Mock wait to block or return immediate return code."""
        self._wait_called = True
        if not self.startup_crash:
            await self._wait_event.wait()
        return self.returncode

    def terminate(self) -> None:
        """Mock terminate to release wait block."""
        self._terminate_called = True
        self._wait_event.set()

    def kill(self) -> None:
        """Mock kill to release wait block."""
        self._kill_called = True
        self._wait_event.set()


@pytest.mark.asyncio
async def test_play_success(mocker: MockerFixture) -> None:
    """Test successful play flow and state transitions."""
    service = PlaybackService()
    mock_proc = MockProcess(returncode=0, startup_crash=False)
    mock_exec = mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    async def mock_wait_for_startup(fut, timeout=None):
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_startup)

    await service.play("https://example.com/stream.mp3")

    assert service.state == PlaybackState.PLAYING
    assert service.is_playing() is True
    mock_exec.assert_called_once_with(
        "mpv",
        "--no-video",
        "https://example.com/stream.mp3",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )


@pytest.mark.asyncio
async def test_play_startup_crash(mocker: MockerFixture) -> None:
    """Test play failure when mpv exits immediately."""
    service = PlaybackService()
    mock_proc = MockProcess(returncode=1, startup_crash=True)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    # Note: wait_for is not mocked here because the process exits immediately
    # and the wait() call resolves without timeout.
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
async def test_stop(mocker: MockerFixture) -> None:
    """Test stop flow and proper cleanup."""
    service = PlaybackService()
    mock_proc = MockProcess(returncode=0, startup_crash=False)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    async def mock_wait_for_stop(fut, timeout=None):
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_stop)

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    await service.stop()

    assert service.state == PlaybackState.IDLE
    assert mock_proc._terminate_called is True
    assert mock_proc._wait_called is True


@pytest.mark.asyncio
async def test_repeated_stop(mocker: MockerFixture) -> None:
    """Test that repeated stops behave gracefully."""
    service = PlaybackService()

    # Stop when already idle
    await service.stop()
    assert service.state == PlaybackState.IDLE

    # Play and stop twice
    mock_proc = MockProcess(returncode=0, startup_crash=False)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    async def mock_wait_for_stop(fut, timeout=None):
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_stop)

    await service.play("https://example.com/stream.mp3")
    await service.stop()
    await service.stop()
    assert service.state == PlaybackState.IDLE


@pytest.mark.asyncio
async def test_repeated_play(mocker: MockerFixture) -> None:
    """Test that playing again terminates previous process."""
    service = PlaybackService()
    mock_proc1 = MockProcess(returncode=0)
    mock_proc2 = MockProcess(returncode=0)

    mock_exec = mocker.patch(
        "asyncio.create_subprocess_exec", side_effect=[mock_proc1, mock_proc2]
    )

    async def mock_wait_for_play(fut, timeout=None):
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
async def test_stop_timeout_kills(mocker: MockerFixture) -> None:
    """Test that stop falls back to kill if terminate hangs."""
    service = PlaybackService()
    mock_proc = MockProcess(returncode=0)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    async def mock_wait_for_timeout_kills(fut, timeout=None):
        if timeout in (0.5, 2.0):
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
async def test_monitor_task_triggers_idle(mocker: MockerFixture) -> None:
    """Test that the monitor task resets state to IDLE when process exits."""
    service = PlaybackService()
    mock_proc = MockProcess(returncode=0, startup_crash=False)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    async def mock_wait_for_monitor(fut, timeout=None):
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
async def test_pause_resume(mocker: MockerFixture) -> None:
    """Test pause and resume methods in PlaybackService."""
    service = PlaybackService()
    mock_proc = MockProcess(returncode=0, startup_crash=False)
    mocker.patch("asyncio.create_subprocess_exec", return_value=mock_proc)

    async def mock_wait_for_play(fut, timeout=None):
        if timeout == 0.5:
            raise TimeoutError()
        if asyncio.iscoroutine(fut) or hasattr(fut, "__await__"):
            return await fut
        return fut

    mocker.patch("asyncio.wait_for", side_effect=mock_wait_for_play)

    await service.play("https://example.com/stream.mp3")
    assert service.state == PlaybackState.PLAYING

    # Test pause
    await service.pause()
    assert service.state == PlaybackState.PAUSED
    assert mock_proc.stdin.written_data == b"cycle pause\n"

    # Test resume
    await service.resume()
    assert service.state == PlaybackState.PLAYING
    assert mock_proc.stdin.written_data == b"cycle pause\ncycle pause\n"
