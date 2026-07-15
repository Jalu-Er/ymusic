# Changelog

All notable changes to this project will be documented in this file.

## [Goal 7] — 2026-07-15

### Added
- Created `ymusic.playback` package comprising:
  - `PlaybackState` strongly typed enum (idle, starting, playing, stopping, failed).
  - `PlaybackService` to manage the lifecycle of an asynchronous `mpv` process using `asyncio.create_subprocess_exec`.
- Added support for launching `mpv` safely without using `shell=True` and passing stream URLs.
- Implemented robust error handling for missing `mpv` executable, startup crash detection, timeouts, and task cancellations.
- Implemented process cleanup fallback to SIGKILL if termination hangs (timeout of 2.0s).
- Wired `PlaybackService` into `Application` lifecycle for clean startup and shutdown.
- Created `tests/test_playback.py` providing unit tests with mocked subprocess creation verifying successful start, startup crash, missing executable, cleanup, and state transitions.
