# Architecture

Version: 1.0.0 Draft

---

# Purpose

This document defines the software architecture for ymusic.

Unlike the Product Requirements Document (PRD), this document focuses on engineering decisions rather than product requirements.

The goal is to provide a maintainable, modular, and extensible architecture that can evolve without requiring large-scale rewrites.

This document should be considered the primary engineering reference for contributors and AI coding agents.

Whenever implementation decisions are required, this document should be consulted after the PRD.

---

# Architectural Goals

The architecture should prioritize:

- Simplicity
- Maintainability
- Extensibility
- Readability
- Testability
- Low resource usage

Performance is important, but maintainability should never be sacrificed solely for premature optimization.

---

# Core Philosophy

ymusic is not a Python project.

ymusic is a music player.

Python is merely the current implementation language.

The architecture should avoid language-specific assumptions whenever practical.

If the project were rewritten in another language in the future, the architectural concepts should remain applicable.

---

# Design Principles

Every engineering decision should follow these principles.

## Single Responsibility

Every module should have one clear responsibility.

A module should have only one reason to change.

---

## Low Coupling

Modules should know as little as possible about other modules.

Communication should occur through clear interfaces.

---

## High Cohesion

Related functionality belongs together.

Unrelated functionality should remain separated.

---

## Explicitness

Avoid hidden behavior.

Data flow should remain easy to follow.

Unexpected side effects should be minimized.

---

## Composition Over Complexity

Favor combining simple components instead of creating large intelligent classes.

Smaller components are easier to understand, test, and replace.

---

## Progressive Enhancement

Optional functionality should never become mandatory.

Examples:

- Lyrics
- Album artwork
- Metadata enrichment

Playback should remain functional without them.

---

# High-Level Architecture

The application is divided into independent layers.

Presentation Layer

Responsible for everything visible to the user.

Examples:

- Terminal interface
- Keyboard input
- Status rendering

The presentation layer must never contain playback logic.

---

Application Layer

Responsible for coordinating user actions.

This layer connects the user interface with business logic.

Examples:

- Search workflow
- Queue operations
- Playback commands

This layer should contain very little business logic.

Its responsibility is orchestration.

---

Domain Layer

Contains business rules.

Examples:

- Queue behavior
- Repeat mode
- Shuffle logic
- Playback state
- Playlist operations

This layer should not depend on UI or external services.

---

Infrastructure Layer

Responsible for communication with external systems.

Examples:

- Playback backend
- Lyrics provider
- Search provider
- Configuration storage
- Cache
- Logging

Infrastructure can change without affecting business rules.

---

# Dependency Rule

Dependencies always point inward.

Presentation

↓

Application

↓

Domain

↓

Infrastructure

Never the opposite.

The domain layer should know nothing about terminal rendering.

The UI should know nothing about playback implementation details.

---

# Project Structure

The repository should remain organized by responsibility rather than technical type.

Example:

src/

    ymusic/

        app/

        ui/

        player/

        search/

        lyrics/

        playlist/

        queue/

        config/

        cache/

        services/

        models/

        infrastructure/

        utils/

Each directory should represent a logical subsystem.

---

# Module Responsibilities

## app

Application startup.

Dependency initialization.

Lifecycle management.

No business logic.

---

## ui

Everything related to terminal rendering.

Handles:

- keyboard
- panels
- layout
- focus
- themes

Must never directly control playback.

---

## player

Responsible for playback.

Owns:

- play
- pause
- stop
- seek
- volume

Does not perform searches.

---

## search

Responsible for discovering music.

Owns:

- search
- metadata parsing
- result normalization

Does not perform playback.

---

## lyrics

Responsible for lyric retrieval.

Owns:

- searching lyrics
- timestamp parsing
- synchronization support

Never controls playback.

---

## queue

Responsible for playback order.

Owns:

- enqueue
- dequeue
- next
- previous
- shuffle
- repeat

Independent from UI.

---

## playlist

Responsible for persistent playlists.

Independent from playback implementation.

---

## config

Responsible for application settings.

Provides a single interface for configuration.

Other modules should never manipulate configuration files directly.

---

## cache

Responsible for temporary storage.

Cache should always be optional.

Deleting the cache should never break the application.

---

## services

Contains integrations.

Services communicate with external systems.

Examples:

Search provider.

Lyrics provider.

Metadata provider.

---

## models

Contains shared domain objects.

Examples:

Song

Playlist

Queue

Lyrics

PlaybackState

Configuration

These objects should remain lightweight.

---

## utils

Contains generic utilities.

Avoid placing business logic here.

Utilities should remain reusable.

---

# Engineering Rules

No module should exceed its responsibility.

If a module grows too large, split it.

Large files should be treated as a design smell.

Avoid circular dependencies.

Avoid global mutable state.

Avoid singleton abuse.

Favor dependency injection when practical.

Keep APIs explicit.

Prefer immutable data whenever practical.

---

# Runtime Architecture

This section describes how ymusic behaves while running.

The application should remain event-driven whenever possible.

Components communicate through well-defined interfaces rather than directly manipulating each other's state.

No component should assume implementation details of another component.

---

# Application Lifecycle

The application follows the lifecycle below.

Application Start

↓

Load Configuration

↓

Initialize Infrastructure

↓

Initialize Services

↓

Initialize Application State

↓

Initialize User Interface

↓

Ready

↓

User Interaction

↓

Shutdown

---

## Startup Sequence

Application startup should occur in a predictable order.

Step 1

Load configuration.

If configuration does not exist, create default configuration.

---

Step 2

Verify required runtime dependencies.

Examples

- playback backend
- search backend

Optional services should not prevent startup.

---

Step 3

Initialize infrastructure.

Examples

- logging
- cache
- storage
- IPC connections

---

Step 4

Initialize application services.

Examples

- search
- playback
- lyrics
- playlists

---

Step 5

Initialize user interface.

No user interaction should occur before this step completes.

---

Step 6

Enter application event loop.

The application now waits for user interaction.

---

# Shutdown Sequence

Shutdown should occur gracefully.

Preferred order

Stop background tasks.

↓

Save configuration.

↓

Save history.

↓

Close playback backend.

↓

Release resources.

↓

Exit.

Unexpected termination should leave configuration readable whenever possible.

---

# Event-Driven Architecture

The application should avoid unnecessary polling.

Instead, components should react to events.

Examples

User presses Space

↓

PauseRequested

↓

Player pauses playback

↓

PlaybackStateChanged

↓

UI updates

No module should repeatedly check state when it can instead subscribe to state changes.

---

# Event Flow

Typical playback flow.

User

↓

Search Request

↓

Search Service

↓

Search Results

↓

UI

↓

Song Selected

↓

Playback Service

↓

Playback Started

↓

Playback State Updated

↓

UI Refresh

---

Lyrics follow a similar flow.

Song Started

↓

Lyrics Service

↓

Lyrics Retrieved

↓

Lyrics Parsed

↓

Lyrics Ready

↓

UI Refresh

---

# Communication Rules

Modules communicate through public interfaces.

Avoid directly modifying another module's internal state.

Preferred

UI

↓

Application

↓

Player

Avoid

UI

↓

Internal Player Objects

Direct access increases coupling.

---

# State Management

Application state should remain centralized.

Examples

Current Song

Playback State

Queue

Configuration

Current Lyrics

Current Search Results

Every subsystem should read from shared state rather than maintaining duplicate copies.

---

# Playback Architecture

Playback is delegated to an external backend.

The backend is responsible for:

- decoding
- buffering
- audio output

ymusic remains responsible for:

- playback control
- synchronization
- state management
- metadata
- queue

This separation reduces complexity.

---

# Playback Backend

Playback communication should occur through a stable control interface.

The application should avoid depending on terminal output generated by the backend.

Structured communication is preferred.

Examples include structured messaging protocols rather than parsing human-readable console output.

---

# Search Pipeline

Searching follows the pipeline below.

User Input

↓

Normalize Query

↓

Search Provider

↓

Raw Results

↓

Normalize Metadata

↓

Domain Song Objects

↓

User Interface

The UI should never consume provider-specific data directly.

---

# Lyrics Pipeline

Lyrics retrieval is independent from playback.

Pipeline

Current Song

↓

Lyrics Provider

↓

Raw Lyrics

↓

Parser

↓

Lyrics Model

↓

Synchronization

↓

User Interface

Failures should never interrupt playback.

---

# Queue Lifecycle

Songs enter the queue through:

- search
- playlists
- history
- favorites

The queue becomes the single source of playback order.

Playback should never bypass the queue.

---

# Playlist Lifecycle

Playlists are persistent.

Loading playlists should not automatically begin playback.

Editing playlists should never interrupt the currently playing song.

---

# Background Tasks

Certain operations may execute asynchronously.

Examples

Lyrics retrieval

Metadata enrichment

Artwork lookup

Cache cleanup

These operations should never block the interface.

---

# User Interface Refresh

The interface should redraw only when necessary.

Typical refresh triggers

Playback state changed

↓

Progress updated

↓

Selection changed

↓

Lyrics advanced

↓

Window resized

Avoid continuously redrawing the entire interface without reason.

---

# Progress Updates

Playback progress should remain smooth.

Updates should balance responsiveness and resource usage.

Extremely high refresh frequencies should be avoided.

The user should perceive continuous playback without excessive CPU usage.

---

# Lyrics Synchronization

Timestamped lyrics should synchronize with playback position.

The application should determine the active lyric line based on current playback time.

Only the displayed lyric state should change.

The terminal should redraw rather than printing additional lines.

This prevents terminal flooding.

---

# Error Propagation

Recoverable errors should remain local.

Example

Lyrics unavailable

↓

Lyrics module reports failure

↓

UI displays message

↓

Playback continues

A failure in one subsystem should not cascade into unrelated components.

---

# Configuration Flow

Configuration should be loaded once during startup.

Modules request configuration values through a configuration interface.

Modules should never read configuration files directly.

Configuration updates should propagate through controlled APIs.

---

# Cache Strategy

Cache should remain transparent.

If cache exists

↓

Use cache

Else

↓

Fetch fresh data

↓

Store cache

↓

Continue

Deleting cache should never affect functionality.

---

# Logging Strategy

Logging should occur at subsystem boundaries.

Examples

Search started.

Playback started.

Lyrics loaded.

Configuration saved.

Unexpected exceptions.

Logs should aid debugging without overwhelming normal users.

---

# Resource Ownership

Every resource should have a clear owner.

Examples

Playback backend

Owned by Player subsystem.

Configuration

Owned by Config subsystem.

Lyrics

Owned by Lyrics subsystem.

Queue

Owned by Queue subsystem.

Ownership should never be ambiguous.

---

# Failure Recovery

Whenever practical, failures should degrade functionality rather than terminate the application.

Priority order

Playback

↓

Queue

↓

Metadata

↓

Lyrics

↓

Artwork

Playback remains the highest priority.

The application should continue providing music whenever possible.

---

# Architectural Constraints

The runtime architecture should remain compatible with future enhancements.

Potential future additions include

- plugins
- multiple playback providers
- multiple lyrics providers
- local music libraries
- remote control interfaces

Current implementation decisions should not unnecessarily prevent these future capabilities.

---

# Software Design Guidelines

This section defines engineering rules intended to keep the codebase maintainable as the project grows.

These rules apply to all contributors, including AI coding agents.

When implementation choices are possible, prefer the option that better satisfies these guidelines.

---

# Separation of Concerns

Every subsystem should own exactly one area of responsibility.

Business logic should never leak into unrelated modules.

Examples

Search logic belongs in the Search subsystem.

Playback logic belongs in the Player subsystem.

Rendering belongs in the UI subsystem.

Configuration belongs in the Config subsystem.

No subsystem should become responsible for multiple unrelated concerns.

---

# Dependency Direction

Dependencies always point toward the core domain.

Presentation

↓

Application

↓

Domain

↓

Infrastructure

The reverse direction is prohibited.

Infrastructure must never become a dependency of the domain.

---

# Domain Models

Domain models represent business concepts.

Examples include

Song

Playlist

Queue

Lyrics

PlaybackState

Configuration

SearchResult

HistoryEntry

Domain models should remain independent from UI and infrastructure.

Domain models should avoid containing networking or rendering logic.

---

# Services

Services perform actions.

Examples

SearchService

PlayerService

LyricsService

PlaylistService

HistoryService

ConfigurationService

Services coordinate behavior.

Services should avoid directly rendering UI.

Services should avoid reading terminal input.

---

# Repositories

Persistent data should be accessed through repositories.

Examples

PlaylistRepository

HistoryRepository

ConfigurationRepository

CacheRepository

Repositories abstract storage.

Higher layers should not depend on storage implementation details.

---

# Providers

External integrations should be represented as providers.

Examples

SearchProvider

LyricsProvider

PlaybackProvider

MetadataProvider

Providers isolate third-party dependencies.

Replacing a provider should require minimal changes outside the provider implementation.

---

# Interfaces

Public interfaces should remain stable.

Implementation details should remain private.

Modules should expose only the behavior required by other modules.

Avoid exposing mutable internal state.

---

# Data Flow

Data should move in one direction.

External Source

↓

Provider

↓

Service

↓

Domain Model

↓

Application

↓

UI

Avoid skipping layers.

Avoid directly exposing provider responses to the UI.

---

# State Ownership

Every piece of state must have exactly one owner.

Examples

Queue

Owned by Queue subsystem.

Playback State

Owned by Player subsystem.

Current Lyrics

Owned by Lyrics subsystem.

Configuration

Owned by Config subsystem.

Duplicate ownership should be avoided.

---

# Shared State

Shared state should remain minimal.

Whenever possible, modules should communicate using events instead of shared mutable objects.

If shared state exists, ownership must remain explicit.

---

# Error Handling Strategy

Errors should be classified.

Recoverable

Operation can continue.

Retryable

Operation may succeed later.

Fatal

Application cannot continue safely.

Error types should communicate intent rather than implementation details.

---

# Exception Boundaries

Exceptions should be handled near subsystem boundaries.

Low-level exceptions should be translated into meaningful domain errors.

The UI should never display raw implementation exceptions.

---

# Configuration Management

Configuration should have a single entry point.

Modules request configuration values from the configuration subsystem.

Modules should never parse configuration files directly.

Default values should always exist.

---

# File Organization

Large files reduce maintainability.

Recommended guideline

Files should remain reasonably small.

If a file begins handling multiple responsibilities, split it into separate modules.

Folder organization should prioritize responsibility rather than file type.

---

# Naming

Names should communicate intent.

Prefer

PlaybackState

Instead of

State

Prefer

SearchResults

Instead of

Data

Avoid abbreviations unless universally understood.

---

# Functions

Functions should perform one task.

Functions should remain readable without excessive comments.

Avoid deeply nested logic.

Prefer early returns over excessive indentation.

---

# Classes

Classes should model meaningful concepts.

Avoid classes that merely group unrelated utility functions.

Large classes should be considered a design warning.

---

# Utilities

Utility modules should remain generic.

Business logic should never migrate into utility files.

Utility modules should not become dumping grounds.

---

# Constants

Magic numbers should be avoided.

Shared constants should have descriptive names.

Configuration values should not be duplicated.

---

# Logging

Logging should describe meaningful events.

Good examples

Playback started.

Lyrics synchronized.

Configuration saved.

Avoid excessive debug output during normal execution.

---

# Testing Strategy

Business logic should remain independently testable.

Tests should prioritize

- queue behavior
- playback state
- repeat logic
- shuffle logic
- lyric synchronization
- configuration
- parsing

UI rendering should remain loosely coupled from business logic to simplify testing.

---

# Extensibility

The architecture should encourage future expansion.

New playback providers should not require modifying unrelated modules.

New lyrics providers should integrate through provider interfaces.

Future plugin support should remain feasible without major architectural changes.

---

# Maintainability

Maintainability is considered more valuable than minimizing file count.

Readable code is preferred over clever code.

Explicit code is preferred over implicit behavior.

Consistency is preferred over personal preference.

---

# Performance Philosophy

Optimize only where measurement demonstrates a meaningful benefit.

Avoid premature optimization.

Prioritize correctness first.

Then readability.

Then maintainability.

Finally performance tuning.

---

# Documentation

Public modules should include concise documentation explaining their purpose.

Complex behavior should be documented with rationale rather than implementation description.

Documentation should explain why a decision exists.

Code already explains how.

---

# Code Review Principles

Every contribution should answer the following questions.

Does it satisfy the PRD?

Does it preserve architecture?

Does it increase coupling?

Can it be simplified?

Can another subsystem own this responsibility?

Does it introduce unnecessary complexity?

If the answer raises concern, reconsider the implementation before merging.

---

# Future Evolution

The architecture should support future evolution without requiring complete rewrites.

Examples include

Additional playback providers

Additional lyrics providers

Plugin systems

Remote control interfaces

Desktop integration

Local music libraries

The architecture should remain adaptable while preserving simplicity.

---

# Architectural Decision Policy

Whenever multiple valid implementation choices exist, prefer the solution that:

- reduces coupling
- improves readability
- improves testability
- minimizes hidden behavior
- preserves subsystem boundaries
- remains understandable to future contributors

No implementation decision should compromise the long-term maintainability of the project solely for short-term convenience.

---

# End of Architecture Guidelines