# Discover: keyword-arguments

> Owner: product — what the business needs and why. No technology here: the
> design says how.

## Context

Large Robot projects wrap their actions in retry keywords that receive the name of another keyword, for example `Retry Action Keyword  Verify Webhook Execution  ...`. The skill reports such a name as dynamic and blocks the test, even when every caller writes a fixed name. In Harbor this takes part in 173 of the 177 blocked tests, and leaves no browser suite free to be the pilot.

## Use case

1. A QA engineer analyzes a project that uses these wrappers.
2. The skill follows each fixed name from the caller to the keyword that really runs.
3. Tests with no other blocker can be planned and migrated; the rest show only the causes that need a decision.

## Acceptance criteria

- AC-1: a test is not blocked by a wrapper when its caller gives a fixed keyword name.
- AC-2: a test stays blocked, with the place shown, when the name cannot be known without running the test.
- AC-3: an assertion that runs through a wrapper is required in the migrated test like any other.

## Questions

- Q-1: a wrapper can hide a failure, because it retries and may continue. Proposed answer: treat an assertion inside it like one inside `Run Keyword And Ignore Error` today.
- Q-2: a name can come from a variable with one fixed value in the project. Proposed answer: follow it, because the skill already does so for import paths.
