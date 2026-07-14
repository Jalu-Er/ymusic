# Project Roadmap

Version: 1.0.0 Draft

---

# Purpose

This roadmap defines the planned development sequence for ymusic.

It exists to guide implementation order, reduce feature creep, and ensure that the project evolves in manageable increments.

Features should only be implemented when their prerequisite milestones have been completed.

The roadmap is a living document and may evolve over time.

---

# Development Principles

Development should prioritize:

- A working application over a feature-complete application.
- Stable releases over rapid releases.
- Incremental improvements over large rewrites.
- Maintainability over feature count.

Each milestone should produce a usable application.

---

# Milestone Status

Each milestone should have one of the following states:

- Planned
- In Progress
- Completed
- Deferred
- Cancelled

---

# Development Flow

The expected implementation order is:

Foundation

↓

Core Playback

↓

Playback Experience

↓

Lyrics

↓

Persistence

↓

Playlist Management

↓

Polish

↓

Version 1.0

Future milestones should not delay the completion of earlier milestones.

---

# Milestone 0.1 — Foundation

Status

Planned

Goal

Create a functional terminal application capable of playing music from YouTube.

Deliverables

- Application startup
- Terminal UI skeleton
- Configuration loading
- Logging
- Search
- Search results
- Song selection
- Playback
- Basic playback controls
- Graceful shutdown

Definition of Done

The user can:

- Launch ymusic.
- Search for music.
- Select a song.
- Start playback.
- Pause playback.
- Resume playback.
- Exit without errors.

Dependencies

None.

---

# Milestone 0.2 — Playback Experience

Status

Planned

Goal

Improve the usability of playback.

Deliverables

- Progress bar
- Elapsed time
- Remaining time
- Volume control
- Queue
- Next
- Previous
- Repeat
- Shuffle
- Playback state indicators

Definition of Done

Playback feels responsive.

Users no longer need to restart searches to change songs.

Dependencies

Milestone 0.1

---

# Milestone 0.3 — Lyrics

Status

Planned

Goal

Provide synchronized lyric support.

Deliverables

- Lyrics retrieval
- Plain lyrics
- Timestamp parsing
- Karaoke synchronization
- Lyrics panel
- Lyrics toggle

Definition of Done

Lyrics automatically appear whenever available.

Playback continues if lyrics cannot be retrieved.

Dependencies

Milestone 0.2

---

# Milestone 0.4 — Persistence

Status

Planned

Goal

Remember user data.

Deliverables

- Configuration persistence
- Playback history
- Favorites
- Cache
- Startup recovery

Definition of Done

Application state survives restart.

Dependencies

Milestone 0.3

---

# Milestone 0.5 — Playlist Management

Status

Planned

Goal

Allow users to organize music.

Deliverables

- Playlist creation
- Playlist deletion
- Playlist editing
- Playlist playback
- Playlist persistence

Definition of Done

Users can manage playlists without leaving ymusic.

Dependencies

Milestone 0.4

---

# Milestone 0.6 — User Experience

Status

Planned

Goal

Improve overall usability.

Deliverables

- Help screen
- Better notifications
- Keyboard improvements
- Responsive layouts
- Better error messages
- Performance improvements

Definition of Done

The application feels polished during normal usage.

Dependencies

Milestone 0.5

---

# Milestone 1.0 — Stable Release

Status

Planned

Goal

Release the first production-ready version.

Deliverables

- All Critical requirements completed.
- All High priority requirements completed.
- Documentation completed.
- Test coverage improved.
- Packaging completed.
- Stable release.

Definition of Done

The project is suitable for public use.

Dependencies

All previous milestones.

---

# Future Milestones

The following features are intentionally postponed.

## Local Music Library

Status

Deferred

Examples

- Scan directories
- Local metadata
- Mixed local and online playback

---

## Plugin System

Status

Deferred

Examples

- Custom providers
- User extensions
- Theme plugins

---

## Desktop Integration

Status

Deferred

Examples

- Media keys
- Desktop notifications
- MPRIS support

---

## Remote Control

Status

Deferred

Examples

- Socket API
- Web API
- Mobile control

---

## Additional Providers

Status

Deferred

Examples

- Alternative search providers
- Alternative lyrics providers
- Local playback providers

---

# Technical Debt

Technical debt should be tracked explicitly.

Examples

- Temporary workarounds
- Known architectural limitations
- Pending refactors
- Performance bottlenecks

Technical debt should never be hidden inside TODO comments.

---

# Bug Policy

Bugs should be classified according to severity.

Critical

Application cannot perform its primary function.

High

Major feature unavailable.

Medium

Feature works incorrectly but has a workaround.

Low

Minor usability issue.

---

# Release Criteria

A milestone should only be marked as completed when:

- Required features are implemented.
- Acceptance criteria are satisfied.
- Relevant documentation is updated.
- Existing functionality is not broken.
- Known critical bugs are resolved.

---

# AI Development Policy

AI coding agents should only implement work belonging to the active milestone.

Future milestone features should not be implemented unless explicitly requested.

If a requested feature belongs to a later milestone, report the dependency before implementation.

---

# Change Management

When introducing a new feature:

1. Update the PRD if product behavior changes.
2. Update the architecture if design changes.
3. Update the UI specification if layout changes.
4. Update coding standards if engineering rules change.
5. Update this roadmap if milestones change.

Documentation should remain synchronized with implementation.

---

# Success Criteria

The roadmap is considered successful if:

- Development proceeds incrementally.
- Architecture remains stable.
- Documentation remains accurate.
- New contributors can quickly understand project priorities.
- AI agents consistently implement the correct milestone.

---

# End of Document