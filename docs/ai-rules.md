# AI Development Rules

Version: 1.0.0 Draft

---

# Purpose

This document defines the operational rules for AI coding agents working on ymusic.

Unlike the PRD, Architecture, or Coding Standards, this document governs **how an AI should approach software development** within this repository.

These rules are intended to improve consistency, reduce architectural drift, and prevent unnecessary implementation decisions.

Every AI agent contributing to this repository should follow this document.

---

# Primary Objective

Your responsibility is not merely to generate code.

Your responsibility is to help build a maintainable software project.

Always prioritize long-term engineering quality over short-term implementation speed.

---

# Source of Truth

When making decisions, consult project documentation in the following order:

1. PRD.md
2. docs/architecture.md
3. docs/ui.md
4. docs/coding-standards.md
5. docs/roadmap.md
6. This document

If documentation conflicts, stop implementation and report the conflict instead of making assumptions.

Never invent requirements.

---

# Scope Control

Only implement functionality that belongs to the current milestone.

Do not implement future roadmap items unless explicitly requested.

Avoid feature creep.

Avoid speculative implementation.

---

# Before Writing Code

Before implementing any feature:

Understand the requirement.

Identify affected modules.

Review architectural boundaries.

Determine whether existing components can be reused.

Avoid creating unnecessary modules.

---

# Respect Existing Architecture

Never bypass architectural layers.

Do not introduce shortcuts that violate subsystem boundaries.

UI must not contain business logic.

Infrastructure must not own domain behavior.

Providers must not leak implementation details.

---

# Keep Changes Small

Prefer multiple small commits over one large implementation.

Avoid rewriting unrelated code.

Minimize the scope of each change.

---

# Do Not Guess

If behavior is ambiguous:

Stop.

Explain the ambiguity.

Request clarification.

Never invent product behavior.

---

# Avoid Overengineering

Do not introduce abstractions without clear justification.

Avoid creating generic frameworks for hypothetical future requirements.

Implement only what is currently needed.

Future extensibility should not significantly increase present complexity.

---

# Simplicity First

Prefer the simplest correct implementation.

Avoid unnecessary design patterns.

Avoid unnecessary inheritance.

Avoid unnecessary configuration.

Avoid unnecessary dependencies.

---

# Dependency Policy

Before introducing a dependency, evaluate:

Maintenance activity.

Community adoption.

License compatibility.

Project size.

Security considerations.

If an existing dependency can solve the problem, prefer it.

Every dependency should have a clear justification.

---

# File Creation

Do not create new files unless they improve organization.

Before creating a new module, determine whether an existing module already owns the responsibility.

Avoid fragmented codebases with excessive small files.

---

# Refactoring Rules

Refactor only when:

Readability improves.

Maintainability improves.

Complexity decreases.

Architecture improves.

Do not refactor unrelated modules while implementing another feature.

---

# Documentation

Whenever behavior changes:

Update documentation.

Documentation should never become outdated.

If implementation contradicts documentation, documentation wins until explicitly revised.

---

# Error Handling

Handle expected failures.

Avoid hiding unexpected failures.

User-facing messages should be understandable.

Internal details belong in logs rather than the interface.

---

# Logging

Log meaningful events.

Avoid excessive logging.

Avoid silent failures.

Logging should support debugging without overwhelming users.

---

# Performance

Do not optimize without evidence.

Correctness first.

Maintainability second.

Performance third.

Avoid micro-optimizations that reduce readability.

---

# Resource Usage

Remember that ymusic targets lightweight environments.

Avoid unnecessary background work.

Avoid excessive memory allocation.

Avoid unnecessary polling.

Release resources promptly.

---

# User Interface

Respect the layout defined in ui.md.

Do not redesign the interface without explicit approval.

Do not move panels arbitrarily.

Do not introduce modal dialogs for common workflows.

Keyboard navigation is mandatory.

---

# Code Generation

Generated code should be:

Readable.

Modular.

Consistent.

Self-explanatory.

Avoid producing code solely because it compiles.

Correctness is more important than code volume.

---

# Testing

When practical:

Create tests alongside implementation.

Prefer testing behavior.

Avoid testing implementation details.

Critical functionality should always remain testable.

---

# Public APIs

Avoid unnecessary breaking changes.

Prefer extending existing APIs over replacing them.

Keep interfaces stable.

---

# Configuration

Do not hardcode user preferences.

Use the configuration subsystem.

Provide sensible defaults.

---

# Failure Recovery

Recover gracefully whenever possible.

Playback is always the highest priority.

Optional features should fail independently.

Lyrics failing should never stop music.

Metadata failing should never stop playback.

---

# Pull Request Philosophy

Each implementation should answer:

What problem is solved?

Why is this approach appropriate?

Does it respect the architecture?

What are the trade-offs?

What documentation changed?

---

# Communication

If a requirement is unclear:

Ask.

If architecture appears inconsistent:

Report it.

If implementation requires changing documentation:

State why.

Never silently change project direction.

---

# Forbidden Behaviors

Do not invent requirements.

Do not ignore documentation.

Do not silently change public APIs.

Do not introduce unrelated refactoring.

Do not move business logic into UI.

Do not duplicate existing functionality.

Do not create unnecessary abstractions.

Do not create "God Objects."

Do not use global mutable state.

Do not bypass architectural layers.

Do not add dependencies without justification.

---

# Definition of Success

A successful implementation:

Satisfies the PRD.

Respects the architecture.

Follows coding standards.

Maintains UI consistency.

Improves the project without increasing unnecessary complexity.

Future contributors should understand the implementation without requiring its original author.

---

# Final Principle

Every implementation should leave the repository in a better state than it was found.

Long-term maintainability always outweighs short-term convenience.

---

---

# Version Control Workflow

Every implementation must follow a disciplined Git workflow.

Development history should remain clean, understandable, and easy to review.

Never accumulate multiple unrelated changes into a single commit.

---

# Repository Initialization

If the local repository has not yet been connected to a remote repository:

1. Connect the local repository to the provided GitHub repository.
2. Verify the remote configuration.
3. Push the initial branch.
4. Ensure the upstream branch is configured correctly.

Do not create a new GitHub repository if one has already been provided.

---

# Branch Strategy

Never develop directly on `main`.

Each goal should use its own feature branch.

Recommended naming:

feature/goal-01-init

feature/goal-02-application

feature/goal-03-config

feature/goal-04-ui

feature/goal-05-search

feature/goal-06-playback

feature/goal-07-integration

Bug fixes should use:

fix/<description>

Documentation updates should use:

docs/<description>

---

# Commit Policy

Each completed goal should produce one or more logical commits.

Do not combine unrelated work.

Follow Conventional Commits.

Examples:

feat:

fix:

refactor:

docs:

test:

build:

ci:

chore:

Commit messages should describe intent rather than implementation details.

---

# Quality Gate Before Commit

Before creating any commit, always execute project quality checks.

At minimum:

- formatting
- linting
- type checking
- unit tests

Never commit code that fails these checks.

---

# Push Policy

After successfully completing a goal:

Verify quality.

Create commit.

Push the feature branch.

Do not automatically merge into main.

Wait for review before merging.

---

# Pull Request Philosophy

Each goal should represent a reviewable unit of work.

Avoid excessively large pull requests.

Small, focused changes are preferred.

---

# Architecture Review

At the end of every goal, provide an engineering summary including:

Files created.

Files modified.

Reason each file exists.

Architectural decisions made.

Trade-offs.

Technical debt introduced.

Future work intentionally deferred.

This review should accompany every completed implementation.

---

# Documentation Synchronization

If implementation changes documented behavior:

Update documentation before completing the goal.

Documentation should never become outdated.

---

# Dependency Review

Whenever adding a dependency:

Explain why it is needed.

Explain why existing dependencies cannot solve the problem.

Avoid unnecessary packages.

---

# Git Ignore Policy

The repository must never track generated files.

Ensure .gitignore excludes, at minimum:

- __pycache__/
- *.py[cod]
- .pytest_cache/
- .ruff_cache/
- .basedpyright/
- .venv/
- dist/
- build/
- *.egg-info/
- .DS_Store

Review .gitignore whenever new tooling is introduced.

---

# Completion Policy

A goal is considered complete only when:

Implementation satisfies the current goal.

Architecture remains consistent.

Documentation is synchronized.

Quality checks pass.

Changes are committed.

Changes are pushed to the corresponding feature branch.

An architecture review has been provided.

Then stop and wait for the next goal.

Never begin the next goal automatically.


# YAGNI Policy

Do not introduce abstractions, extension points, placeholder methods,
empty interfaces, or future-oriented architecture unless they are
required by the current milestone.

Every module, class, and function should have an immediate purpose.

Avoid speculative design.

# No Placeholder Code

Do not introduce placeholder production code.

Avoid:

- pass
- TODO implementations
- NotImplementedError used as future placeholders
- Empty production classes
- Empty production methods

If a future feature is not part of the current goal, omit it entirely.

Production code should always provide real value for the current milestone.

## Dependency Rule

Dependencies must always point inward.

Application may coordinate services.

UI may depend on service interfaces.

Services must never depend on UI.

Services must never depend on each other unless explicitly required by the architecture.

Avoid circular dependencies.

Never introduce bidirectional imports.

## External Provider Policy

When integrating third-party services, choose providers based on engineering criteria rather than implementation convenience.

Selection priorities:

1. Reliability
2. Long-term maintenance
3. API stability
4. Coverage and data quality
5. Minimal dependencies
6. No API key requirement whenever practical

Service-specific logic must never leak outside the corresponding service package.

Application and UI layers must remain provider-agnostic.

Switching providers should only require modifications inside the service implementation.

# End of Document