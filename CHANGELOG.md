# Changelog

All notable changes to this project will be documented in this file.

## v0.1.0-mvp — 2026-07-15

This stable MVP release encapsulates the completed capabilities from Goals 1 through 10, bringing the initial YouTube terminal music player to a fully functional state.

### User-Visible Features
- **YouTube Search**: Search for songs on YouTube directly from the terminal input box and view formatted query results.
- **Background Audio Playback**: Instantly play any selected song from the results list in the background using the robust `mpv` engine.
- **Keyboard-First Controls**:
  - `Space` to toggle pausing and resuming of active audio.
  - `s` to stop playback entirely.
  - `q` to quit the application gracefully.
  - `Esc` to cancel active search queries and clear the input field.
  - `Enter` to submit search inputs or play a highlighted search result.
- **Interactive Terminal UI**: Fully responsive TUI skeleton with layout panels (Header, Search input, Search results list, Now Playing status, and Footer helper).
- **Plain Text Lyrics Lookup**: Retrieve plain text lyrics for any song (by artist and title) via a lightweight, public, and stable API.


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

## [Goal 11] — 2026-07-15

### Added
- Injected `lyrics_callback` to `YMusicApp` constructor for presentation layer decoupling.
- Implemented `self._lyrics_task` tracking to support auto-cancellation of obsolete requests.
- Integrated lyrics loading, success, not found (LyricsNotFoundError), and network error (LyricsNetworkError) visual states in the TUI panel.
- Added race condition prevention checking if current song matches before updating lyrics.
- Configured manual vertical scrolling using `overflow-y: auto` in the CSS layout.
- Added robust integration tests in `test_ui.py` covering successful lyrics load, failure state reporting, and task cancellation race mitigation.

## [Goal 11.1] — 2026-07-15

### Added
- Replaced the lyrics provider with LRCLIB (`lrclib.net`) to significantly increase song and artist coverage.
- Created `ymusic.lyrics.normalizer` for processing and cleaning YouTube-specific metadata noise (brackets, keywords like "Official Music Video", "audio", "remastered", and "featuring").
- Implemented a progressive retry fallback search strategy to attempt searches with original metadata, normalized title, normalized artist + title, and split title fields.
- Implemented strict error boundaries separating network failures from missing lyrics to abort retries early during network outages.
- Expanded test coverage in `tests/test_lyrics.py` to include real-world regression cases (such as Hindia and Bring Me The Horizon).

## [Goal 11.2] — 2026-07-15

### Added
- Replaced blocking `urllib` calls inside `asyncio.to_thread` with native `httpx.AsyncClient` HTTP library.
- Mitigated IPv6 connection hangs (Happy Eyeballs / DNS resolution failures) by binding transport to `local_address="0.0.0.0"` to force IPv4 socket connections.
- Implemented structured connection-level retries (up to 3 attempts with 0.5s delay) for transient errors (ConnectTimeout, ReadTimeout, ConnectionRefusedError, 5xx server errors).
- Prohibited connection-level retries on client errors (400, 404), raising immediate failures.
- Expanded exceptions handling to correctly map ConnectTimeout, DNS resolution error (socket.gaierror), Connection Refused, and HTTP status codes to clean domain exceptions (`LyricsNetworkError`, `LyricsNotFoundError`, `LyricsError`).
- Added robust mock tests in `tests/test_lyrics.py` covering gaierror, ConnectionRefusedError, TimeoutException, JSON decode errors, and retry-halting behavior.

## [Goal 11.3] — 2026-07-26

### Added
- Migrated the playback backend interface from standard input (`stdin`) pipe commands to the officially supported Unix domain socket JSON IPC interface.
- Programmed automatic socket path generation under `/tmp` with automated file exists polling during mpv startup.
- Designed an internal `_send_command` JSON payload helper inside `PlaybackService` supporting Pause, Resume, and Stop commands.
- Implemented robust subprocess lifecycle management and Unix domain connection closing inside `stop()`, including unlinking socket files and killing processes that hang during exit.
- Improved asynchronous task management (background task tracking) to eliminate memory leaks and race conditions between monitor tasks and UI playback operations.
- Rewrote the unit and integration test suite in `tests/test_playback.py` mocking Unix stream readers, writers, and subprocess wait functions, achieving 100% unit test success.

## [Goal 11.4] — 2026-07-26

### Added
- Replaced speculative local state management in `PlaybackService` with reactive state synchronization powered by real-time `mpv` JSON IPC events.
- Registered observation of the `pause` property via `observe_property` on startup to receive unsolicited player status updates.
- Refactored `play()` to cleanly block and await a confirmed `playback-restart` IPC event via `asyncio.Event`, avoiding generic sleep-based checks or active polling.
- Implemented handler logic inside `_read_ipc` to translate `playback-restart`, `property-change` for pause, and `end-file` (eof, error, stop) events into clean `PlaybackState` transitions.
- Covered unexpected socket closures and process EOFs by transitioning the state to `PlaybackState.FAILED` automatically.
- Integrated a queue-based `MockStreamReader` in tests to asynchronously simulate stream events, expanding unit test scenarios to cover duplicate events, EOF socket errors, pause/resume, and crash transitions.
- Adjusted status text mapping in UI to map `PlaybackState.IDLE` back to `"Nothing playing"`.





