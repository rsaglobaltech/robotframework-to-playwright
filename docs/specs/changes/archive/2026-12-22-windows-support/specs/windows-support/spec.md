# Delta — windows-support

## ADDED Requirements

### Requirement: REQ-025 — Work on Windows and Linux

The system SHALL give the same analysis, state and validation results on Windows, Linux and macOS for the same project.

#### Scenario: A project validated on Windows

- GIVEN a project with migrated tests, in a folder whose name has spaces and accents, on Windows
- WHEN the user analyses and validates it from PowerShell
- THEN the test ids are the same as on other systems and the equivalent tests are validated

<!-- specgate:trace status=Implemented feature=features/windows-support/REQ-025.feature uc=UC-001 actor=QA-engineer kind=functional -->
