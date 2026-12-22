# Delta — keyword-arguments

## ADDED Requirements

### Requirement: REQ-016 — Follow keyword names given as arguments

The system SHALL resolve a keyword name that a user keyword receives as an argument when the caller gives a fixed name, also through several levels of user keywords.

#### Scenario: Retry wrapper with a fixed name

- GIVEN a user keyword that runs the keyword named by its argument, and a test that calls it with the name of a known keyword
- WHEN dependencies are analyzed
- THEN the named keyword is among the dependencies of the test and the wrapper does not block it

<!-- specgate:trace status=Implemented feature=features/keyword-arguments/REQ-016.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-017 — Keep blocking names that are not fixed

The system SHALL block a test when a keyword name given as an argument depends on a value known only at run time, and report the file and line of the call.

#### Scenario: Name computed at run time

- GIVEN a test that passes a keyword name returned by another keyword
- WHEN dependencies are analyzed
- THEN the test is blocked as a dynamic keyword name with the file and line of the call

<!-- specgate:trace status=Implemented feature=features/keyword-arguments/REQ-017.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-018 — Require assertions that run through a wrapper

The system SHALL require in the migrated test each assertion that the original runs through a keyword name given as an argument, and distinguish the assertions of different callers of the same wrapper.

#### Scenario: Two callers of one wrapper

- GIVEN two tests that pass different assertion keywords to the same wrapper
- WHEN one migrated test omits its assertion
- THEN validation fails that test and names the missing assertion

<!-- specgate:trace status=Implemented feature=features/keyword-arguments/REQ-018.feature uc=UC-001 actor=QA-engineer kind=functional -->
