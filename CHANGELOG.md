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

## [Goal 8] — 2026-07-15

### Added
- Integrated `YMusicApp` UI with `PlaybackService` using asynchronous callback hooks.
- Implemented user selection handling in the search results `ListView`. Selecting an item and pressing Enter/clicking triggers playback.
- Added status polling and rendering in the now-playing UI panel. It displays states: "Playing", "Starting", "Stopped", "Failed" along with song title/artist.
- Implemented graceful previous playback replacement that safely terminates old instances to prevent resource/zombie process leaks.
- Added full integration tests in `tests/test_ui.py` validating play callbacks, starting/playing states, and error resilience.

## [Goal 9] — 2026-07-15

### Added
- Configured the asynchronous `mpv` process to pipe stdin (`stdin=asyncio.subprocess.PIPE`) for terminal command execution.
- Added `pause` and `resume` methods in `PlaybackService` that control `mpv` via stdin `cycle pause` commands.
- Implemented spacebar keypress bindings mapping to `action_pause` to pause/resume playback.
- Implemented `s` keypress binding mapping to `action_stop_playback` to stop playback.
- Implemented `escape` keypress binding mapping to `action_cancel_search` to cancel running searches and clear/reset search inputs.
- Extended the now-playing UI status check to support and render the `Paused` state.
- Added test coverage in `test_playback.py` and `test_ui.py` verifying keyboard shortcut mapping, pause/resume execution, and search cancellation.

## [Goal 10] — 2026-07-15

### Added
- Created new `ymusic.lyrics` package.
- Implemented `Lyrics` domain model to represent plain song lyrics.
- Created `LyricsService` using `lyrics.ovh` public API.
- Leveraged `asyncio.to_thread` with built-in `urllib` to execute non-blocking, asynchronous HTTP lookups.
- Implemented error handling for network connection, timeouts, unavailable lyrics, invalid JSON, and invalid inputs.
- Created `tests/test_lyrics.py` verifying mock request operations (success, not found, internal HTTP error, network connection error, timeout, and malformed JSON).
