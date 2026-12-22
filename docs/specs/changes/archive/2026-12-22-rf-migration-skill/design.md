# Design: rf-migration-skill

## Modules

- `scripts/`: deterministic facts, state, gates and reports. Python standard library plus `robotframework`.
- `SKILL.md` and `references/`: workflow and translation knowledge for the agent.
- `assets/playwright-template/`: configuration and the evidence reporter.

## Mechanisms

- AC-1 — Robot parsing API without importing project code; unresolved items are listed (REQ-002 to REQ-005).
- AC-2 — approval is stored with the plan hash (REQ-007).
- AC-3 — assertion IDs, evidence reporter, static checks and mutation (REQ-011 to REQ-014).
- AC-4 — transitive source hashes in the manifest (REQ-006, REQ-010, REQ-015).
- AC-5 — host guard and redaction (REQ-008, REQ-009).

## Channels

JSON files in a migration work directory outside the Robot project.

## Decisions

- Rejected: regular expressions for structure, and `robot --dryrun` as the primary analyzer, because it imports project code.
- Rejected: trusting a matching pass status as equivalence.
