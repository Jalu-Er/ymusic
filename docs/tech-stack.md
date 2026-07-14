# Technology Stack

Version: 1.0.0 Draft

---

# Purpose

This document defines the current technology stack for ymusic.

Unlike Architecture Decision Records (ADR), this document summarizes the technologies currently adopted by the project.

It serves as a reference for contributors and AI coding agents when implementing features.

The technologies listed here may evolve as the project grows.

---

# Design Philosophy

Technology choices should prioritize:

- Simplicity
- Maintainability
- Stability
- Community support
- Long-term sustainability

The project should avoid unnecessary dependencies.

Every dependency should provide meaningful value.

---

# Runtime Platform

Target Platform

Linux

Primary Environment

Modern Linux distributions.

Windows and macOS compatibility are desirable but not required for the initial release.

---

# Programming Language

Python 3.13+

Reason

- Excellent ecosystem
- Mature asynchronous programming
- Cross-platform
- Excellent packaging support
- Strong typing support

Alternatives Considered

- Go
- Rust

Decision

Python provides the best balance between development speed and maintainability for the current project goals.

---

# Package Manager

uv

Reason

- Extremely fast
- Modern dependency management
- Lockfile support
- Excellent developer experience

Alternatives

- pip
- Poetry
- PDM

---

# Build Backend

Hatchling

Reason

- Lightweight
- Standards compliant
- Well maintained

---

# Terminal User Interface

Textual

Reason

- Modern reactive architecture
- Rich widget system
- Keyboard-first design
- Excellent maintainability
- Active development

Alternatives

- Rich
- Prompt Toolkit
- Urwid

Decision

Textual provides the most complete foundation for a modern terminal application.

---

# Playback Engine

mpv

Communication

JSON IPC

Reason

- Mature
- Stable
- Excellent streaming support
- Efficient resource usage
- Powerful playback controls

Alternatives

- VLC
- ffplay

Decision

mpv provides the most capable playback backend while keeping ymusic focused on orchestration rather than media decoding.

---

# Search Provider

yt-dlp

Reason

- Mature project
- Frequently updated
- Excellent YouTube compatibility

Alternatives

- Invidious APIs
- Piped APIs

Decision

yt-dlp provides the most reliable search and metadata retrieval.

---

# Lyrics Provider

Primary

LRCLIB

Fallback

Genius (future consideration)

Reason

- Timestamp support
- Open API
- Community maintained

---

# Data Storage

SQLite

Purpose

- History
- Playlists
- Favorites
- Cache metadata (optional)

Reason

- Zero configuration
- Reliable
- Lightweight
- ACID compliant

Alternatives

- JSON
- TinyDB

Decision

SQLite offers better scalability while remaining lightweight.

---

# Configuration

TOML

Reason

- Human readable
- Widely adopted
- Excellent Python support

Alternatives

- JSON
- YAML

Decision

TOML provides a good balance between readability and simplicity.

---

# Logging

Python Standard Library Logging

Reason

- Stable
- No additional dependency
- Flexible configuration

Alternative

- Loguru

Decision

Prefer the standard library unless future requirements justify additional functionality.

---

# Testing

pytest

Reason

- Industry standard
- Rich plugin ecosystem
- Excellent developer experience

---

# Mocking

pytest-mock

Purpose

Unit testing.

---

# Linting

Ruff

Reason

- Extremely fast
- Replaces multiple tools
- Excellent rule coverage

---

# Formatting

Ruff Format

Reason

- Integrated with Ruff
- Fast
- Consistent

Alternative

- Black

---

# Type Checking

BasedPyright

Reason

- Strict type checking
- Better diagnostics
- High performance

Alternative

- MyPy

Decision

Prefer BasedPyright for modern Python development.

---

# Dependency Injection

Constructor Injection

Reason

- Explicit dependencies
- Easier testing
- Better modularity

Avoid

Global service locators.

Singleton-heavy architectures.

---

# Concurrency

asyncio

Reason

- Standard library
- Excellent I/O performance
- Fits asynchronous network operations

Use Cases

- Search
- Lyrics retrieval
- IPC communication

Avoid unnecessary asynchronous complexity.

---

# Communication

JSON

Purpose

Inter-process communication.

Configuration serialization.

Data exchange.

---

# Package Structure

Source Layout

```
src/
    ymusic/
```

Reason

Modern Python packaging best practice.

---

# Version Control

Git

Hosting

GitHub

Branch Strategy

main

Stable development.

feature/<feature-name>

Feature branches.

fix/<issue>

Bug fixes.

release/<version>

Release preparation.

---

# Continuous Integration

GitHub Actions

Responsibilities

- Lint
- Type Check
- Unit Test
- Build Verification

Deployment is outside the scope of the initial project.

---

# Documentation

Markdown

Primary Documents

- PRD.md
- architecture.md
- ui.md
- coding-standards.md
- ai-rules.md
- roadmap.md

Documentation should remain synchronized with implementation.

---

# Dependency Policy

Before introducing any dependency, evaluate:

- Maintenance activity
- Community adoption
- License compatibility
- Security
- Package size
- Existing alternatives

Dependencies should only be added when they provide clear value.

---

# Future Considerations

The following technologies may be evaluated in future versions:

- Plugin architecture
- MPRIS integration
- Desktop notifications
- Additional lyrics providers
- Alternative playback providers

Future adoption should not compromise the simplicity of the current architecture.

---

# End of Document