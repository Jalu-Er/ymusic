# Product Requirements Document (PRD)

---

# Document Information

| Field | Value |
|-------|-------|
| Project Name | ymusic |
| Document Type | Product Requirements Document |
| Version | 1.0.0-draft |
| Status | Draft |
| Owner | Jalu Erlangga |
| Repository | TBD |
| License | MIT |
| Last Updated | 2026-07-15 |

---

# Purpose

This document defines the product requirements for **ymusic**.

It serves as the primary source of truth for product behavior, user expectations, system boundaries, priorities, and acceptance criteria.

This document intentionally avoids low-level implementation details whenever possible. Engineering decisions should satisfy the requirements defined here without violating the architecture documentation.

Whenever implementation conflicts with this document, this document takes precedence unless an approved revision is made.

---

# Vision

Create a lightweight, terminal-first music player that enables Linux users to search, stream, and control music from YouTube entirely from the command line while maintaining a modern, responsive, and keyboard-driven user experience.

The application should feel comparable to professional terminal applications such as lazygit, btop, and spotify-player while remaining approachable, efficient, and highly maintainable.

---

# Problem Statement

Many Linux users rely on web browsers to stream music from YouTube.

This approach has several disadvantages:

- High memory usage.
- Unnecessary CPU consumption.
- Multiple browser tabs.
- Distractions from advertisements and recommendations.
- Poor keyboard workflow.
- No seamless integration with terminal-based environments.

Although several terminal music tools already exist, many suffer from one or more of the following issues:

- Poor maintenance.
- Outdated APIs.
- Heavy dependencies.
- Limited user interface.
- Difficult installation.
- Poor architecture.
- Lack of synchronized lyrics.
- Inconsistent user experience.

ymusic aims to provide a modern alternative focused on simplicity, responsiveness, and long-term maintainability.

---

# Vision Statement

ymusic should become the preferred terminal music player for Linux users who value:

- performance,
- keyboard-first workflows,
- minimal resource usage,
- modular architecture,
- open-source software,
- modern terminal interfaces.

---

# Product Principles

The following principles should guide every product and engineering decision.

## 1. Terminal First

The terminal is the primary interface.

Features should never assume the presence of a graphical desktop environment.

---

## 2. Keyboard Driven

Every important interaction must be accessible without a mouse.

Keyboard navigation is considered a first-class requirement.

---

## 3. Lightweight

The application should consume significantly fewer resources than a web browser performing the same task.

Performance should remain acceptable even on older hardware.

---

## 4. Simplicity

Avoid unnecessary complexity.

Every feature must justify its existence.

---

## 5. Maintainability

Long-term maintainability is more important than implementing features quickly.

Short-term shortcuts should be avoided whenever possible.

---

## 6. Modularity

Features should be isolated whenever practical.

Future contributors should be able to modify one subsystem without introducing unnecessary coupling.

---

## 7. Progressive Enhancement

The application should remain useful even when optional services become unavailable.

Example:

- lyrics unavailable
- thumbnail unavailable
- metadata unavailable

Playback should continue whenever possible.

---

# Goals

## Primary Goals

The product shall:

- search music from YouTube
- stream audio without downloading complete files
- provide responsive playback controls
- support keyboard-only navigation
- display synchronized lyrics whenever available
- maintain playback history
- provide queue management
- provide playlist management
- minimize system resource usage

---

## Secondary Goals

The product should:

- support multiple themes
- support plugin extensions
- support local music files
- support customizable key bindings
- provide configuration persistence
- provide optional caching

---

# Non Goals

The following are explicitly outside the scope of the initial product.

ymusic is NOT intended to become:

- a video player
- a media center
- a download manager
- a torrent client
- a Spotify replacement
- a YouTube client
- a desktop GUI application
- a DAW
- a music editor

---

# Success Metrics

The first stable release should satisfy the following objectives.

## User Experience

- Music can be searched quickly.
- Playback begins within a reasonable time.
- Navigation feels responsive.
- No unnecessary waiting.
- Keyboard workflow feels natural.

---

## Performance

Target startup time:

Less than 2 seconds.

---

Target idle CPU usage:

As low as reasonably achievable.

---

Target memory usage:

Significantly below modern web browsers.

Exact values may vary depending on runtime environment.

---

## Reliability

The application should continue functioning when:

- lyrics cannot be retrieved
- artwork is unavailable
- metadata lookup fails
- optional services experience temporary outages

Critical playback should not depend on optional services.

---

# Target Audience

Primary audience:

Linux users who:

- enjoy terminal applications
- use keyboard-driven workflows
- value lightweight software
- prefer open-source tooling
- stream music while programming or studying

---

Secondary audience:

Developers who wish to:

- contribute
- customize
- extend
- automate
- integrate ymusic into their workflow

---

# User Personas

## Persona A

Software Engineer

Characteristics:

- Terminal-heavy workflow
- Often listens to music while coding
- Uses keyboard shortcuts extensively
- Prefers fast applications

Needs:

- Search music quickly
- Minimal interruptions
- Low resource usage

---

## Persona B

Student

Characteristics:

- Older laptop
- Limited hardware resources
- Uses Linux daily

Needs:

- Stable playback
- Low RAM usage
- Simple installation

---

## Persona C

Open Source Contributor

Characteristics:

- Interested in extending the project
- Reads source code
- Values architecture

Needs:

- Clean project structure
- Documentation
- Consistent codebase

---

# Product Scope

Version 1.0 includes:

- Music search
- Audio playback
- Playback controls
- Queue
- Playlist
- Playback history
- Configuration
- Synchronized lyrics
- Keyboard shortcuts
- Modern terminal interface

---

# Out of Scope

Version 1.0 excludes:

- Video playback
- Streaming platforms other than YouTube
- Music downloads
- Authentication
- User accounts
- Recommendation systems
- Social features
- Cloud synchronization
- AI-generated playlists
- Music visualization
- Audio equalizer
- Bluetooth device management
- Cross-device synchronization

---

# Assumptions

The product assumes:

- The user has internet connectivity.
- The user has a compatible terminal emulator.
- External services may occasionally fail.
- Users primarily interact using a keyboard.
- Users are familiar with terminal-based applications.

---

# Constraints

The product should avoid introducing unnecessary external dependencies.

Platform support focuses primarily on Linux.

Cross-platform support is desirable but not required for the initial release.

All optional functionality should fail gracefully without preventing playback whenever possible.

---

# Release Planning

This section defines the implementation roadmap.

The roadmap exists to guide development priorities and prevent feature creep.

Each release should produce a usable application.

Features marked for future releases should not delay earlier milestones.

---

# MVP Definition

The Minimum Viable Product (MVP) represents the smallest useful version of ymusic.

The MVP should allow users to:

- Launch the application
- Search music
- Select a song
- Stream playback
- Pause and resume playback
- Stop playback
- View current song information
- Quit gracefully

Anything beyond these capabilities is considered an enhancement rather than a requirement for MVP.

---

# Version Roadmap

## Version 0.1 — Foundation

Objective

Establish a stable project foundation.

Included Features

- Application startup
- Terminal UI
- Search
- Search results
- Song selection
- Audio playback
- Basic playback controls
- Metadata display
- Graceful exit

Success Criteria

A user can launch ymusic, search for a song, and listen to music without errors.

---

## Version 0.2 — Playback Experience

Objective

Improve daily usability.

Included Features

- Progress bar
- Volume control
- Seek controls
- Queue
- Next
- Previous
- Shuffle
- Repeat

Success Criteria

Users can comfortably control playback without restarting searches.

---

## Version 0.3 — Lyrics

Objective

Provide an improved listening experience.

Included Features

- Automatic lyric lookup
- Plain lyrics
- Timestamp lyrics
- Lyric synchronization

Success Criteria

Lyrics automatically appear whenever available.

Playback remains uninterrupted if lyrics cannot be retrieved.

---

## Version 0.4 — Persistence

Objective

Allow users to maintain preferences.

Included Features

- Configuration
- History
- Favorites
- Local cache

Success Criteria

Application state survives restarts.

---

## Version 0.5 — Playlist Management

Objective

Improve music organization.

Included Features

- Playlist creation
- Playlist editing
- Playlist deletion
- Playlist playback

Success Criteria

Users can manage playlists without leaving the application.

---

## Version 1.0

Objective

Production-ready release.

Requirements

All Critical requirements completed.

All High requirements completed.

Documentation completed.

Tests implemented.

Packaging completed.

Stable release.

---

# User Interface Specification

ymusic is a terminal-first application.

The interface should remain readable inside standard terminal dimensions.

The interface should avoid excessive visual clutter.

The layout should remain consistent during playback.

---

# Layout Regions

The interface is divided into logical regions.

Top Bar

Displays:

- application name
- current mode
- playback status

---

Search Panel

Displays

- search input
- search hint

Search should remain accessible throughout the application.

---

Search Results

Displays

- song title
- artist
- duration

Current selection should always be visible.

Scrolling should feel natural.

---

Queue Panel

Displays

Current queue.

Currently playing item should be highlighted.

---

Now Playing Panel

Displays

- title
- artist
- elapsed time
- duration
- playback progress

---

Lyrics Panel

Displays synchronized lyrics.

Requirements

Current lyric line

Highlighted.

Previous lines

Visible.

Upcoming lines

Visible.

Scrolling should feel smooth.

Lyrics should never flood the terminal.

The interface should redraw rather than print new lines.

---

Status Bar

Displays

- volume
- repeat
- shuffle
- network status
- playback state

---

Keyboard Shortcut Bar

Displays commonly used shortcuts.

Example

Search

Play

Pause

Quit

Next

Previous

Help

---

# Navigation

Users should navigate entirely using the keyboard.

Mouse support is optional.

Navigation should feel consistent across every panel.

Changing focus between panels should never interrupt playback.

---

# Interaction Principles

Search should require minimal keystrokes.

Common actions should require at most one shortcut.

No confirmation dialog should appear for reversible actions.

Dangerous actions should request confirmation.

Examples

Delete playlist

Clear queue

Reset configuration

---

# Error Handling

Errors should be categorized.

Recoverable

Example

Lyrics unavailable.

Behavior

Display warning.

Continue playback.

---

Temporary

Example

Network timeout.

Behavior

Allow retry.

Keep application responsive.

---

Fatal

Example

Playback backend unavailable.

Behavior

Display clear explanation.

Allow safe application exit.

---

# Accessibility

The interface should remain usable in:

- dark terminals
- light terminals
- low resolution terminals

The application should avoid relying solely on color.

Selected items should remain distinguishable through multiple visual indicators.

---

# Performance Requirements

Startup

Target

Less than 2 seconds.

---

Search

Target

Search results should begin appearing within approximately 3 seconds under normal network conditions.

---

Navigation

Target

Keyboard response should feel immediate.

Navigation should not visibly lag.

---

Playback

Target

Playback should begin as quickly as practical after song selection.

---

Resource Usage

Target

Memory usage should remain significantly below modern web browsers.

CPU usage should remain minimal during playback.

The application should avoid unnecessary polling.

Whenever possible, updates should be event-driven.

---

# Reliability

Playback should continue when optional services fail.

Examples

Lyrics unavailable.

Artwork unavailable.

Metadata unavailable.

Playback should remain the highest priority.

---

# Logging

The application should maintain logs suitable for debugging.

Logs should avoid exposing sensitive information.

Logging should not overwhelm users.

User-facing errors should remain concise.

Detailed logs belong in log files rather than the interface.

---

# Security Considerations

The application should avoid executing arbitrary user input.

External services should be treated as untrusted.

Unexpected responses should be validated before use.

Configuration files should never contain sensitive credentials.

---

# Internationalization

The application should support future localization.

User interface strings should be separable from application logic whenever practical.

English should be the default language for version 1.0.

---

# Assumptions

The application assumes:

- Internet access is available.
- The user has permission to launch external processes.
- Required external tools are installed.
- The playback backend behaves consistently.

If assumptions are violated, the application should fail gracefully whenever possible.

---

# Acceptance Criteria

Every feature must satisfy its corresponding acceptance criteria before being considered complete.

Meeting only a portion of the requirements does not qualify as completion.

---

# Definition of Done (DoD)

A feature is considered complete only when all applicable conditions below have been satisfied.

## Functional

- Feature behaves according to the documented requirements.
- No known blocking defects remain.
- Expected user workflows are functional.
- Feature integrates correctly with existing systems.

---

## Code Quality

Implementation should:

- be readable
- be modular
- avoid unnecessary duplication
- avoid dead code
- avoid premature optimization
- follow project conventions

---

## User Experience

The feature should:

- remain responsive
- provide useful feedback
- avoid unnecessary user interaction
- fail gracefully whenever possible

---

## Error Handling

The feature shall:

- handle expected failures
- provide meaningful error messages
- avoid exposing stack traces
- avoid application crashes

---

## Documentation

Relevant documentation should be updated whenever behavior changes.

Examples

- README
- Architecture documentation
- Keyboard shortcuts
- Configuration reference

---

## Testing

Whenever practical, new functionality should include automated tests.

Critical application behavior should be testable.

---

## Performance

The feature should not introduce significant regressions in:

- startup time
- responsiveness
- playback stability
- memory usage

---

# Functional Acceptance Matrix

## Search

Accepted when:

- Search accepts user input.
- Search produces relevant results.
- Empty results are handled.
- Network failures are handled.
- UI remains responsive.

---

## Playback

Accepted when:

- Playback starts successfully.
- Playback controls work correctly.
- Metadata updates correctly.
- Playback survives optional service failures.

---

## Queue

Accepted when:

- Songs can be added.
- Songs can be removed.
- Queue order remains correct.
- Current song remains synchronized.

---

## Lyrics

Accepted when:

- Lyrics are retrieved automatically.
- Missing lyrics do not interrupt playback.
- Timestamp synchronization remains accurate.
- Highlight follows playback position.

---

## History

Accepted when:

- Songs are stored.
- History survives restart.
- Duplicate handling behaves consistently.

---

## Configuration

Accepted when:

- Changes persist.
- Invalid values are rejected.
- Defaults remain available.

---

# Quality Attributes

The following qualities should influence engineering decisions.

---

## Maintainability

The codebase should remain understandable by contributors unfamiliar with the project.

Large files should be avoided.

Complex logic should be isolated.

---

## Extensibility

Future features should require minimal modification to existing modules.

The project should encourage composition over tightly coupled implementations.

---

## Reliability

Unexpected failures should affect the smallest possible portion of the application.

Playback remains the highest priority.

---

## Consistency

Behavior should remain predictable.

Keyboard shortcuts should follow consistent patterns.

Visual layout should remain stable.

Terminology should remain consistent throughout the application.

---

## Simplicity

The project should avoid unnecessary abstractions.

Features should justify their complexity.

Avoid implementing functionality solely because it is technically possible.

---

# Risks

Potential project risks include:

- External API changes.
- YouTube behavioral changes.
- Dependency maintenance.
- Network instability.
- Terminal compatibility differences.
- Platform-specific behavior.

The application should minimize reliance on unstable external behavior whenever practical.

---

# Assumptions

The following assumptions are considered valid unless otherwise stated.

- Users possess basic terminal knowledge.
- Internet connectivity is generally available.
- External playback software behaves correctly.
- Third-party services may become temporarily unavailable.

---

# Future Enhancements

The following ideas are intentionally excluded from version 1.0 but may be considered later.

## Audio

- Equalizer
- Crossfade
- Gapless playback
- ReplayGain

---

## User Experience

- Multiple themes
- Album artwork
- Mouse support
- Custom layouts
- Vim keybindings
- Emacs keybindings

---

## Platform Integration

- MPRIS
- Media key support
- Discord Rich Presence
- Last.fm Scrobbling
- Desktop notifications

---

## Library Features

- Local music library
- Smart playlists
- Playlist import/export
- Podcast support

---

## Developer Features

- Plugin system
- Public API
- Scripting interface
- Theme SDK

---

# Project Philosophy

ymusic is intended to prioritize:

- simplicity
- maintainability
- performance
- keyboard-first workflows
- long-term sustainability

The project should resist unnecessary complexity.

Every feature should provide meaningful value to users.

---

# Revision Policy

This document is expected to evolve throughout the lifetime of the project.

Changes should preserve backward compatibility whenever practical.

Major requirement changes should increment the document version.

Historical revisions should remain traceable through version control.

---

# End of Document