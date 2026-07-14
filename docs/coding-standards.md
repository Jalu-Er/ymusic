# Coding Standards

Version: 1.0.0 Draft

---

# Purpose

This document defines the coding standards for ymusic.

These standards exist to improve readability, maintainability, consistency, and long-term sustainability.

Every contributor, including AI coding agents, should follow these rules.

When multiple implementation choices exist, prefer the one that better satisfies this document.

---

# Core Principles

Code should be:

- Readable
- Predictable
- Modular
- Testable
- Explicit
- Maintainable

Avoid clever code.

Prefer simple code that future contributors can understand.

---

# General Rules

Correctness comes before optimization.

Readability comes before brevity.

Maintainability comes before convenience.

Performance improvements should be based on measurement rather than assumptions.

---

# Project Organization

Organize code by responsibility.

Do not organize code by file type.

Good

```
player/
search/
lyrics/
queue/
playlist/
```

Avoid

```
models/
views/
controllers/
helpers/
misc/
```

unless those directories represent clear architectural boundaries.

---

# File Size

Files should remain reasonably small.

Recommended guideline:

- Target: under 300 lines
- Review after 500 lines
- Split before 800 lines unless strongly justified

Large files usually indicate multiple responsibilities.

---

# Function Size

Functions should perform one task.

Recommended guideline:

- Most functions under 40 lines
- Review functions exceeding 80 lines
- Split functions exceeding 120 lines

Prefer descriptive helper functions instead of deep nesting.

---

# Class Size

Classes should model one concept.

Avoid "manager", "processor", or "controller" classes that accumulate unrelated responsibilities.

Large classes should be reviewed for decomposition.

---

# Naming

Names should communicate intent.

Good

```
PlaybackState
SearchQuery
LyricsProvider
QueueManager
```

Avoid

```
Data
Item
Object
Temp
Manager2
Util
```

Abbreviations should be avoided unless universally understood.

---

# Variables

Variable names should explain meaning.

Avoid single-letter variables except:

- i
- j
- x
- y

inside short loops or mathematical expressions.

---

# Constants

Avoid magic numbers.

Use named constants.

Good

```
DEFAULT_VOLUME

SEARCH_TIMEOUT

MAX_HISTORY_SIZE
```

---

# Comments

Code should explain HOW.

Comments should explain WHY.

Avoid comments that merely repeat the code.

Bad

```python
# Increment i
i += 1
```

Good

```python
# Prevent repeated synchronization requests.
```

---

# Docstrings

Public modules should include concise documentation.

Public classes should describe their responsibility.

Public functions should document:

- purpose
- parameters
- return values
- exceptions (if applicable)

Avoid documenting obvious behavior.

---

# Logging

Log meaningful events.

Examples

Playback started.

Search completed.

Lyrics synchronized.

Configuration saved.

Avoid logging every minor operation.

Debug logging should remain optional.

---

# Error Messages

User-facing errors should:

- be concise
- explain the problem
- suggest recovery when possible

Avoid exposing internal implementation details.

---

# Exceptions

Exceptions should communicate intent.

Avoid raising generic exceptions when a more specific type is appropriate.

Exceptions should be translated into meaningful domain errors before reaching the UI.

---

# Configuration Access

Configuration should only be accessed through the configuration subsystem.

No module should read configuration files directly.

---

# Dependency Injection

Prefer dependency injection over hidden global dependencies.

Dependencies should be explicit.

Avoid singleton patterns unless there is a compelling architectural reason.

---

# Shared State

Avoid mutable global state.

Prefer passing dependencies explicitly.

Shared state should have a single owner.

---

# Asynchronous Code

Use asynchronous execution only where it improves responsiveness.

Avoid asynchronous implementations that unnecessarily complicate the codebase.

Blocking operations should not freeze the user interface.

---

# Business Logic

Business rules belong in the domain layer.

Business logic should never appear inside:

- UI rendering
- configuration handling
- logging
- utility modules

---

# UI Code

UI should only:

- render
- receive user input
- dispatch actions

UI should not make business decisions.

---

# Utility Modules

Utilities should remain generic.

Examples

String helpers.

Time formatting.

Path utilities.

Avoid placing business logic inside utility modules.

---

# Providers

External services should always be isolated behind provider interfaces.

Never expose provider-specific objects outside the provider.

Convert external data into domain models immediately.

---

# Domain Models

Domain models should:

- remain lightweight
- represent business concepts
- avoid infrastructure dependencies

Domain models should not perform networking.

---

# Testing

Business logic should be independently testable.

Prefer testing behavior rather than implementation details.

Critical functionality should always include automated tests.

---

# Performance

Optimize only after identifying measurable bottlenecks.

Avoid premature optimization.

Prefer algorithmic improvements over micro-optimizations.

---

# Memory Usage

Avoid unnecessary object duplication.

Release resources promptly.

Cache only when it provides measurable value.

---

# Code Duplication

Avoid copy-and-paste implementations.

If logic is duplicated more than twice, consider extracting a shared abstraction.

Avoid creating abstractions prematurely.

---

# APIs

Public APIs should remain stable.

Breaking changes should be minimized.

Avoid exposing internal implementation details.

---

# Dependencies

Every new dependency should justify its existence.

Before adding a dependency, consider:

- maintenance
- security
- licensing
- size
- portability

Prefer existing project capabilities over introducing new libraries.

---

# Code Review Checklist

Before considering work complete, verify:

- Does the implementation satisfy the PRD?
- Does it respect the architecture?
- Does it increase coupling?
- Can it be simplified?
- Is the naming clear?
- Are responsibilities separated?
- Are edge cases handled?
- Is documentation updated?
- Are tests included where appropriate?

---

# AI Coding Guidelines

AI-generated code should never be accepted solely because it compiles.

Review every generated change for:

- architectural consistency
- readability
- maintainability
- unnecessary complexity
- hidden side effects

AI should prioritize correctness over speed of implementation.

---

# Engineering Philosophy

A good implementation is not the shortest.

A good implementation is not the most clever.

A good implementation is the one that future contributors can understand, modify, test, and extend with confidence.

---

# End of Document