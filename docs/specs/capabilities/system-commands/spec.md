# System Commands

## Requirements

### Requirement: REQ-019 — Ask before running system commands

The system SHALL refuse a baseline when the chosen tests can run operating system commands that the user has not approved, and list each command with its file and line.

#### Scenario: A setup that ends processes

- GIVEN a test whose setup runs a command that ends processes, and no approval of it
- WHEN a baseline of that test is requested
- THEN nothing is run and the command is named with its file and line

<!-- specgate:trace actor=QA-engineer feature=features/system-commands/REQ-019.feature kind=non-functional status=Implemented uc=UC-001 -->
