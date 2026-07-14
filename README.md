# ymusic

A lightweight terminal-based YouTube music player focused on speed, keyboard-first navigation, synchronized lyrics, and low resource usage.

> ⚠️ Project Status: Early Development (Milestone 0.1)

---

## Overview

ymusic is a modern terminal music player designed for users who prefer working entirely from the command line.

Instead of opening a browser or desktop music application, ymusic provides a fast and distraction-free interface for searching, playing, and managing music directly from the terminal.

The project emphasizes:

- Lightweight resource usage
- Keyboard-first workflow
- Clean terminal interface
- Modular architecture
- Long-term maintainability
- Documentation-first development

---

## Goals

The primary goals of ymusic are:

- Play music directly from YouTube
- Provide a responsive terminal UI
- Display synchronized karaoke-style lyrics
- Support playlists and playback queue
- Minimize CPU and memory usage
- Remain easy to extend and maintain

---

## Planned Features

### Core

- YouTube search
- Audio playback
- Queue management
- Progress bar
- Volume control
- Repeat and shuffle

### Lyrics

- Automatic lyric lookup
- Timestamp synchronization
- Karaoke-style highlighting
- Manual lyric refresh

### Library

- Favorites
- Playback history
- Playlist management

### User Experience

- Keyboard-first navigation
- Responsive terminal layout
- Theme support
- Help screen
- Notifications

---

## Technology Stack

| Category | Technology |
|----------|------------|
| Language | Python 3.13+ |
| UI | Textual |
| Playback | mpv |
| Search | yt-dlp |
| Lyrics | LRCLIB |
| Database | SQLite |
| Configuration | TOML |
| Testing | pytest |
| Linting | Ruff |
| Type Checking | BasedPyright |

More details are available in:

```
docs/tech-stack.md
```

---

## Project Structure

```
ymusic/

├── PRD.md
├── README.md
├── LICENSE

├── docs/
│   ├── architecture.md
│   ├── ui.md
│   ├── roadmap.md
│   ├── coding-standards.md
│   ├── ai-rules.md
│   ├── tech-stack.md
│   └── adr/

├── src/
│   └── ymusic/

├── tests/

└── scripts/
```

---

## Documentation

Project documentation is intentionally separated into multiple documents.

| Document | Purpose |
|-----------|----------|
| PRD.md | Product requirements |
| architecture.md | Software architecture |
| ui.md | Terminal interface specification |
| coding-standards.md | Engineering rules |
| ai-rules.md | Rules for AI coding agents |
| roadmap.md | Development milestones |
| tech-stack.md | Technology choices |

---

## Installation

> Not available yet.

Installation instructions will be added after the first public release.

---

## Quick Start

Coming soon.

The expected workflow will look similar to:

```bash
ymusic
```

Search:

```
lofi hip hop
```

Select a song.

Press Enter.

Enjoy.

---

## Keyboard Shortcuts

| Key | Action |
|------|---------|
| / | Search |
| Enter | Play selected song |
| Space | Pause / Resume |
| Tab | Switch panel |
| ↑ ↓ | Navigate |
| ← → | Seek |
| N | Next |
| P | Previous |
| L | Toggle lyrics |
| ? | Help |
| Q | Quit |

---

## Roadmap

Current milestone:

```
Milestone 0.1 — Foundation
```

Current objectives:

- Terminal UI
- Search
- Playback
- Basic controls

Future milestones include:

- Queue
- Lyrics
- Playlist management
- Favorites
- History
- Plugin system

See:

```
docs/roadmap.md
```

---

## Development Philosophy

ymusic follows a documentation-first development workflow.

Major implementation work begins only after product requirements, architecture, user interface specifications, coding standards, and development roadmaps have been documented.

This approach helps maintain architectural consistency and enables both human contributors and AI coding agents to collaborate effectively.

---

## Contributing

Contributions are welcome.

Before contributing, please read:

- PRD.md
- docs/architecture.md
- docs/coding-standards.md
- docs/ai-rules.md

All contributions should follow the documented architecture and engineering standards.

---

## License

This project is licensed under the MIT License.

See:

```
LICENSE
```

---

## Project Status

Current Version

```
0.1.0-dev
```

Development Status

```
🟡 Active Development
```

Stability

```
⚠️ Not yet suitable for production use.
```

---

## Vision

The long-term vision of ymusic is to become a fast, reliable, keyboard-first music player that feels as natural to terminal users as modern graphical music players feel to desktop users.

The project prioritizes simplicity, maintainability, and user experience over feature count, aiming to provide a focused and enjoyable listening experience without unnecessary complexity.