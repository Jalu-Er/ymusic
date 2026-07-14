# User Interface Specification

Version: 1.0.0 Draft

---

# Purpose

This document defines the visual behavior of ymusic.

The layout described here should remain stable throughout the lifetime of the project.

Features may evolve.

The overall user experience should remain familiar.

The interface should prioritize readability, keyboard navigation, and low visual clutter.

---

# Design Philosophy

The interface should feel inspired by modern terminal applications.

Examples include:

- lazygit
- btop
- spotify-player

The goal is not to imitate them exactly.

Instead, ymusic should provide the same feeling of responsiveness, consistency, and clarity.

---

# Design Principles

The interface should be:

- keyboard-first
- minimal
- information dense
- readable
- predictable
- responsive

Avoid unnecessary decorations.

Avoid excessive borders.

Avoid visual noise.

---

# Layout Overview

The application consists of six primary regions.

+--------------------------------------------------------------+
| Header                                                       |
+---------------------------+----------------------------------+
| Search                    | Queue                            |
|                           |                                  |
| Results                   |                                  |
|                           |                                  |
|                           |                                  |
+---------------------------+----------------------------------+
| Now Playing                                              ▲   |
| Progress Bar                                             │   |
+----------------------------------------------------------│---+
| Lyrics                                                   │   |
|                                                          ▼   |
|                                                          ▲   |
|                                                          │   |
|                                                          ▼   |
+--------------------------------------------------------------+
| Status Bar                                                  |
+--------------------------------------------------------------+

---

# Layout Stability

This layout should remain the default layout.

Future features should integrate into existing regions whenever possible.

Avoid creating popup windows for common actions.

Avoid rearranging major panels.

---

# Header

Purpose

Global application information.

Contents

Application name

Playback status

Connection status

Current mode

Optional indicators

Repeat

Shuffle

Volume

The header should remain compact.

---

# Search Panel

Purpose

Accept search input.

Behavior

Typing immediately edits the search field.

Submitting performs a search.

The search field should remain available without opening another screen.

---

# Search Results

Purpose

Display search results.

Displayed Information

Song title

Artist

Duration

Optional

Album

Search provider

Selection

Only one item may be selected.

The selected item should remain visible.

Scrolling should be smooth.

---

# Queue Panel

Purpose

Display upcoming playback.

Behavior

Current song should remain highlighted.

Users should easily understand playback order.

Queue operations should not interrupt playback.

---

# Now Playing

Purpose

Display current playback information.

Displayed Information

Title

Artist

Playback state

Elapsed time

Remaining time

Duration

Progress bar

Optional

Album

Bitrate

Playback backend

---

# Progress Bar

Requirements

Smooth movement.

Readable.

Remain visible during playback.

Should not flicker excessively.

---

# Lyrics Panel

Purpose

Display synchronized lyrics.

Default View

Previous line

Current line

Next lines

Example

        Hello from the other side

▶       I must have called a thousand times

        To tell you I'm sorry

        For everything that I've done

Behavior

The active line should move.

The terminal should redraw.

The application should never continuously print new lines.

---

# Empty Lyrics

If lyrics are unavailable

Display

No lyrics available.

Do not leave an empty panel without explanation.

---

# Status Bar

Purpose

Display contextual information.

Suggested Contents

Keyboard shortcuts

Volume

Shuffle

Repeat

Current backend

Errors

Temporary notifications

---

# Notifications

Notifications should be brief.

Examples

Lyrics loaded.

Search complete.

Added to queue.

Configuration saved.

Notifications should disappear automatically.

Avoid modal dialogs.

---

# Keyboard Navigation

The application should be completely usable without a mouse.

Tab

Move focus forward.

Shift+Tab

Move focus backward.

Arrow Keys

Navigate within current panel.

Enter

Primary action.

Escape

Cancel current action.

Space

Pause or Resume.

---

# Search Mode

When the search field is focused

Typing edits the query.

Enter performs search.

Escape clears focus.

Navigation shortcuts should remain intuitive.

---

# Playback Shortcuts

Space

Pause

N

Next

P

Previous

Left

Seek backward

Right

Seek forward

Up

Volume up

Down

Volume down

---

# Queue Shortcuts

A

Add selected song.

Delete

Remove selected song.

S

Shuffle.

R

Repeat mode.

---

# Lyrics Shortcuts

L

Toggle lyrics.

Page Up

Scroll lyrics.

Page Down

Scroll lyrics.

Home

Jump to current lyric.

---

# Help Screen

Pressing ?

Should open a help screen.

The help screen should contain:

Keyboard shortcuts

Application version

Useful commands

The help screen should never pause playback.

---

# Responsive Layout

The interface should adapt to different terminal sizes.

Large Terminal

Display all panels.

Medium Terminal

Reduce panel widths.

Small Terminal

Collapse less important panels.

Critical playback information must always remain visible.

---

# Focus Indicators

Users should always know which panel has focus.

Focus should be indicated by:

Selection

Highlight

Border changes

Cursor placement

Avoid relying solely on color.

---

# Color Usage

Color should improve readability.

Color should never become the only communication mechanism.

The interface should remain usable inside monochrome terminals.

---

# Themes

Future versions may introduce themes.

Theme support should not require rewriting layouts.

Spacing and proportions should remain identical.

Only visual styling should change.

---

# Window Resizing

When terminal size changes

The interface should adapt gracefully.

Avoid breaking layouts.

Avoid overlapping components.

---

# Error Display

Recoverable errors

Appear in status bar.

Temporary warnings

Appear as notifications.

Fatal errors

Use dedicated error screens.

Avoid exposing implementation details.

---

# Loading States

Operations requiring noticeable time should provide feedback.

Examples

Searching...

Loading lyrics...

Connecting...

Loading playlists...

The interface should remain interactive whenever practical.

---

# Accessibility

Large fonts should remain supported.

Unicode should enhance the interface but should not become mandatory.

ASCII fallbacks should remain possible where practical.

---

# Visual Consistency

Padding

Spacing

Borders

Alignment

Typography

Should remain consistent across every screen.

The interface should never appear to "jump" during normal operation.

---

# Future Panels

Future additions should integrate naturally.

Examples

Favorites

History

Playlists

Settings

Plugins

Avoid redesigning the entire interface when introducing new features.

---

# User Experience Goal

The interface should feel calm.

Users should immediately understand:

Where they are.

What is playing.

What is selected.

What action will occur next.

The interface should minimize cognitive load while maximizing information density.

---

# End of Document