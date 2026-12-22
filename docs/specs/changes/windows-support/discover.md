# Discover: windows-support

> Owner: product — what the business needs and why. No technology here: the
> design says how.

## Context

The skill was developed on macOS. The complete test suite also passes on Linux. On Windows it would fail today: it could not start Playwright, it would misread a path such as `C:\venv\python.exe`, it would stop when the project and the migration are on different drives, and it could stop when it prints some characters.

## Use case

1. A QA engineer on Windows analyses, migrates and validates a project from PowerShell.
2. A colleague on another system continues the same migration from the shared files.

## Acceptance criteria

- AC-1: every command of the skill works on Windows from PowerShell, also with spaces and accents in the paths.
- AC-2: the same project gives the same analysis and the same test ids on every system.
- AC-3: a migration started on one system continues on another without becoming outdated.
- AC-4: the test suite runs on Windows and Linux, and its result is recorded.

## Questions

- Q-1: where to test Windows? Proposed answer: on GitHub's own Windows machines, from the private repository. A Mac cannot run Windows containers.
- Q-2: when to run it? Proposed answer: only when a person starts it, because Windows minutes count double in the free allowance.
