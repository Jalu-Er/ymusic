# Project State

Last Updated:
Goal 10 — Lyrics Service

Project Status:
Active Development

Current Milestone:
0.1

Current Stable Release:
v0.1.0-mvp

Repository:
https://github.com/Jalu-Er/ymusic

Default Branch:
main

Current Development Branch:
feature/goal-05-search

---

# Project Summary

ymusic is a lightweight terminal-based YouTube music player designed for Linux.

The project prioritizes:

- simplicity
- low resource usage
- keyboard-first interaction
- maintainable architecture
- clean engineering practices

Current technology choices:

- Python 3.14
- Textual
- yt-dlp
- mpv
- uv
- Ruff
- BasedPyright
- pytest

---

# Completed Goals

## Goal 1

Repository initialization

Completed:

- Git repository
- pyproject.toml
- project structure
- tooling
- testing infrastructure

Status:

Completed

---

## Goal 2

Application Skeleton

Completed:

- Application lifecycle
- CLI entrypoint
- startup
- shutdown
- signal handling

Status:

Completed

---

## Goal 3

Configuration System

Completed:

- TOML configuration
- dataclass configuration models
- validation
- XDG path resolution

Status:

Completed

---

## Goal 4

Terminal UI Skeleton

Completed:

- Textual application
- static layout
- keyboard bindings
- placeholder widgets
- responsive layout

Status:

Completed

---

## Goal 5

Search Domain

Completed:

- SearchResult model
- SearchService
- yt-dlp integration
- async execution
- timeout
- cancellation
- validation
- unit tests

Status:

Completed

---

## Goal 6

UI ↔ Search Integration

Completed:

- Search input widget focus
- Input submission event handling
- Asynchronous search execution via SearchService
- Loading state in search results panel
- Result rendering (SearchResultItem component)
- Empty query handling & empty results state
- Error handling with user notification and UI message
- Search cancellation when a newer search begins
- Comprehensive unit/integration tests for UI search flows

Status:

Completed

---

## Goal 7

Playback Engine

Completed:

- PlaybackState model (idle, starting, playing, stopping, failed)
- PlaybackService implementing mpv backend
- Asynchronous mpv process lifecycle management
- Safe startup timeout and early crash checks
- Graceful shutdown and process termination via SIGTERM, falling back to SIGKILL if timeout is reached (2.0s)
- Comprehensive test coverage for playback service, lifecycle states, missing executable, and cancellation
- PlaybackService integrated into Application lifecycle for cleanup on exit

Status:

Completed

---

## Goal 8

UI ↔ Playback Integration

Completed:

- UI ↔ Playback integration using async callback hooks
- User selection handling (Item click / selection programmatically handles playing)
- Playback replaces previous songs cleanly and prevents orphan mpv processes
- Status polling and updates inside the UI ("Playing", "Starting", "Stopped", "Failed")
- Decoupled event handling and architecture (SearchService and PlaybackService remain independent, coordinated by Application)
- Comprehensive integration tests in test_ui.py checking selection, playback replacement, status updates, and failure handling

Status:

Completed

---

## Goal 9

Playback Controls

Completed:

- Pipe standard input (`stdin=asyncio.subprocess.PIPE`) for `mpv` process in `PlaybackService`.
- Added async `pause()` and `resume()` to `PlaybackService` sending `cycle pause` to the process.
- Implemented spacebar keypress handling in `YMusicApp` to toggle pause/resume.
- Implemented 's' keypress handling to stop playback.
- Implemented 'q' keypress handling to quit application.
- Implemented 'Escape' keypress handling to cancel search tasks and reset the search input.
- Added 'Paused' state to status polling and UI formatting.
- Comprehensive testing in `test_playback.py` and `test_ui.py` covering pause, resume, stop, and key bindings.

Status:

Completed

---

## Goal 10

Lyrics Service

Completed:

- Created `ymusic.lyrics` package comprising:
  - `Lyrics` domain model (artist, title, text).
  - `LyricsService` using `lyrics.ovh` public API.
- Implemented asynchronous, non-blocking HTTP requests using `urllib` inside `asyncio.to_thread`.
- Implemented robust error handling for network errors, HTTP errors (404 and others), timeouts, invalid JSON formatting, and empty inputs.
- Created `tests/test_lyrics.py` unit tests with complete mocks for `urllib.request.urlopen` verifying successful lookup, not found, HTTP error, network failure, timeout, invalid JSON, and input validation.

Status:

Completed

---

## Goal 11

Lyrics UI Integration

Completed:

- Configured `YMusicApp` constructor to accept an injected `lyrics_callback` (decoupled from backend services).
- Implemented `self._lyrics_task` tracking and automated task cancellation for obsolete song lyric requests.
- Integrated lyrics loading states: immediately renders "Loading lyrics..." on selection, and updates to "Lyrics not found." or "Network error." on errors.
- Handled race conditions by validating that the fetched song details match `self._current_song` before updating the static TUI label.
- Configured `#lyrics-container` TUI widget with `overflow-y: auto` for manual vertical scrolling.
- Added comprehensive integration tests in `tests/test_ui.py` covering successful rendering, error scenarios, and task cancellation race mitigation.

Status:

Completed

---

## Goal 11.1

Lyrics Reliability Improvement

Completed:

- Replaced lyrics.ovh provider with LRCLIB (lrclib.net) for significantly better coverage and reliability.
- Created metadata normalizer module (`normalizer.py`) to clean YouTube-style titles and artist names.
- Implemented progressive retry strategy with deduplication: raw metadata first, then normalized title, then normalized artist + title, then separator-extracted variants.
- Network errors stop retries immediately (connectivity issue, not metadata issue).
- Added 40+ new test cases covering normalization, retry behavior, provider fallback, and real-world regression cases (Hindia, BMTH).
- Provider implementation remains encapsulated inside `LyricsService` — Application and UI unchanged.

Status:

Completed

---

## Goal 11.2

Lyrics Reliability Improvement (Stabilization v2)

Completed:

- Replaced blocking `urllib` implementation with `httpx.AsyncClient` for native asynchronous HTTP requests, connection pooling, and proper keep-alive connection reuse.
- Mitigated IPv6 connection hangs by forcing IPv4 socket routing via binding transport to `local_address="0.0.0.0"`.
- Enhanced error handling to precisely distinguish ConnectTimeout, ReadTimeout, DNS failure (socket.gaierror), Connection Refused, Client errors (HTTP 400, 404), Transient Server Errors (HTTP 5xx), and JSON formatting failures.
- Implemented a connection-level retry strategy with a maximum of 3 attempts and exponential backoff for transient errors only (timeout, DNS, connection failures, HTTP 5xx). Client errors (400, 404) fail immediately.
- Improved logging to clearly display original query, attempt variants, retry counts, HTTP status response headers, and reasons for failure.
- Rewrote unit and integration tests in `tests/test_lyrics.py` to mock `httpx.AsyncClient` and verify DNS failure, connection timeouts, refused connections, 404 immediate fail, and retry boundaries.

Status:

Completed

---

## Goal 11.3

Playback Backend Stabilization & MPV IPC Migration

Completed:

- Migrated the `PlaybackService` backend from stdin command writing to Unix domain socket IPC.
- Launched `mpv` with `--input-ipc-server` flag and managed socket creation checks dynamically.
- Implemented asynchronus connection handling via `asyncio.open_unix_connection` inside `PlaybackService`.
- Created an internal `_send_command` helper supporting pause, resume, stop, and clean extensibility.
- Added comprehensive lifecycle cleanup in `stop()` that cancels monitor and reader tasks, unlinks socket files, closes writer sockets, and terminates/kills the `mpv` subprocess cleanly.
- Resolved race conditions between monitor tasks, stop commands, and repeated plays by tracking stopping/failed states and using background task sets.
- Rewrote unit and integration tests in `tests/test_playback.py` mocking Unix socket connections, processes, unlinks, and startup crash/timeout behaviors.

Status:

Completed

---

## Goal 11.4

Playback State Synchronization

Completed:

- Migrated state updates from speculative local assumptions to reactive MPV event notifications.
- Registered pause property observation with `mpv` (`observe_property` pause) during startup connection phase.
- Modified the IPC socket reader (`_read_ipc`) to parse event notifications like `playback-restart`, `property-change` for pause, and `end-file` with reasons (eof, error, stop).
- Implemented state transition callbacks and centralized state changes in `_change_state()` for clean, unified state updates.
- Added `self._play_start_event` (`asyncio.Event`) inside `play()` to cleanly await confirmed rendering state (`PLAYING`) instead of using hardcoded sleeps or active polling.
- Handled unexpected socket closure and mpv connection EOFs by mapping them to `PlaybackState.FAILED`.
- Rewrote the unit and integration tests in `tests/test_playback.py` to use a queue-based `MockStreamReader`, testing pause/resume/end-file/error event handling, duplicate event deduplication, and socket termination cleanly.
- Updated UI code in `src/ymusic/ui/app.py` to map `PlaybackState.IDLE` back to the `"Nothing playing"` status description to match elements compose.

Status:

Completed

---

# Current Architecture

Application

↓

Configuration

↓

UI

↓

Search Service  &  Playback Service (coordinated by Application)

Playback is connected to the UI.

UI is connected to Search.

---

# Existing Packages

src/ymusic/

- app/
- config/
- search/
- playback/
- lyrics/
- ui/

No additional packages should be introduced unless required by a milestone.

---

# Implemented Features

Application lifecycle

Configuration loading

Textual UI skeleton

YouTube search

Typed SearchResult model

Async search execution

Validation

Testing infrastructure

---

# Not Implemented Yet

Playback

mpv integration

Queue

Playlist

Lyrics

Synchronized lyrics

History

Favorites

Cache

Persistence

Downloads

Theme customization

Configuration editor

Plugin system

Streaming controls

Volume control

Progress updates

Background tasks

---

# Architectural Principles

Always follow:

- YAGNI
- Scope Discipline
- UI Separation
- No Placeholder Code

Avoid speculative architecture.

Do not implement future milestones early.

Keep packages cohesive.

Keep dependencies minimal.

---

# Current Entry Point

CLI:

ymusic

Python:

ymusic.app.main

---

# Quality Gates

Every goal must pass:

- uv sync
- ruff check
- ruff format --check
- basedpyright
- pytest

No goal is considered complete until all quality gates pass.

---

# Git Workflow

Use feature branches.

Use Conventional Commits.

Push after every completed goal.

Do not develop directly on main.

---

# Current Focus

Next Goal:

Goal 12

Playback Experience (Milestone 0.2 remaining: Progress bar, Volume, Queue)

Only implement what is required by Goal 12.

Nothing beyond that.