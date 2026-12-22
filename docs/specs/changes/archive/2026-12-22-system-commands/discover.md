# Discover: system-commands

> Owner: product — what the business needs and why. No technology here: the
> design says how.

## Context

A baseline runs the original tests, and these can run commands of the operating system. In Harbor, the setup of the browser tests runs `pkill chrome`, which on the user's machine can end their own browser. The skill said nothing: it was found by reading the source. Some projects also install packages when their Python code is imported.

## Use case

1. A QA engineer asks for a baseline of some tests.
2. Before anything runs, the skill lists the commands those tests can run, with file and line.
3. The engineer approves them, or runs the original in an isolated environment.

## Acceptance criteria

- AC-1: no baseline starts while its tests can run a command that nobody approved.
- AC-2: the list names each command, its file and its line.
- AC-3: tests that run no command need no new approval.

## Questions

- Q-1: commands inside the project's Python code cannot be listed with certainty. Proposed answer: report the Python files that start processes or install packages, as a warning that does not stop the run.
- Q-2: approve each command or all commands of a suite? Proposed answer: all commands of the chosen tests at once, and ask again when the list changes.
