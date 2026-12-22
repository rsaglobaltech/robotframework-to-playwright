# Discover: rf-migration-skill

## Context

Teams with large Robot Framework UI suites want Playwright Test, but hand migration loses assertions, cleanup and shared-state assumptions without anyone noticing.

## Use case

A QA engineer analyzes the project, approves a plan, migrates one test or suite at a time, and sees evidence for each test before trusting it.

## Acceptance criteria

- AC-1: Analysis is complete, read-only and honest about what it could not resolve.
- AC-2: Nothing is migrated before the plan is approved.
- AC-3: A test is validated only with evidence of equivalent, effective assertions.
- AC-4: Interrupted work resumes without repeating validated work.
- AC-5: No remote host is contacted and no secret is written without approval.
