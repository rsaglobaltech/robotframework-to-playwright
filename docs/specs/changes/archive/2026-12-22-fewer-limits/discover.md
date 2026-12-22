# Discover: fewer-limits

> Owner: product — what the business needs and why. No technology here: the
> design says how.

## Context

The README lists the known limits of the skill. Four of them can be removed. They matter because they either let a difference go unseen or stop work that could continue.

## Use case

1. A QA engineer validates a migrated test.
2. The skill also reports a list option, a key, a file or a request body that the original used and the migrated test did not.
3. Tests that use the project's own Python keywords can continue once a person says where the replacement is.

## Acceptance criteria

- AC-1: a different list option, key, file or request body is an error, even when every assertion passes.
- AC-2: fewer clicks than in the original is a warning, because one action can replace several.
- AC-3: a project's Python keyword is released by a declaration, like a server keyword.
- AC-4: a slow original that needed several attempts is not reported as a lost check.
- AC-5: the work that a suite does at its end is compared, or reported as missing.

## Questions

- Q-1: must clicks match one by one? Proposed answer: no. Locators may change in a migration, so only their number is compared, as a warning.
- Q-2: can validated tests become invalid with the new comparison? Proposed answer: yes, when they are validated again. That is the purpose.

## Limits that stay

- An assertion that is always true needs a person to read it.
- Requests made by pages or by Python code are outside the host check.
- Names computed while a test runs, and keywords of other library versions, still need a decision.
