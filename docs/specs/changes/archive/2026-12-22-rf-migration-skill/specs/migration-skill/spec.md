# Delta — migration-skill

## ADDED Requirements

### Requirement: REQ-002 — Inventory a Robot project

The system SHALL list every suite, test, keyword, variable, import, tag, setup, teardown, template and control structure of a Robot Framework project using the Robot Framework parsing API.

#### Scenario: Inventory equals the hand-written expectation

- GIVEN the synthetic Robot project
- WHEN discovery runs
- THEN the inventory equals the hand-written expected inventory

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-002.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-003 — Never write into the source project

The system SHALL leave the source project byte-identical and refuse an output directory inside it.

#### Scenario: Output inside the source is refused

- GIVEN an output directory inside the Robot project
- WHEN any script is asked to write there
- THEN it exits with an error and the source tree hash is unchanged

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-003.feature uc=UC-001 actor=QA-engineer kind=non-functional -->

### Requirement: REQ-004 — Resolve keywords by scope

The system SHALL resolve each keyword call using the imports visible to its file and Robot precedence rules, and report calls it cannot resolve instead of guessing.

#### Scenario: Same keyword name in two libraries

- GIVEN a suite importing SeleniumLibrary and a suite importing Browser that both call Get Text
- WHEN dependencies are analyzed
- THEN each call resolves to the library its own suite imports

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-004.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-005 — Order the migration

The system SHALL produce a dependency graph, detect import and keyword cycles, duplicated keywords and order-dependent tests, grade complexity and propose a migration order with a pilot suite.

#### Scenario: Circular resources are reported

- GIVEN two resource files importing each other
- WHEN dependencies are analyzed
- THEN the cycle is reported and the analysis still completes

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-005.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-006 — Persist migration state

The system SHALL keep a machine-readable manifest that only allows defined status transitions and requires a reason for every blocked, failed or unverified test.

#### Scenario: Validated cannot be set by hand

- GIVEN a generated test without validation evidence
- WHEN its status is set to validated
- THEN the manifest refuses the change

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-006.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-007 — Require plan approval

The system SHALL refuse to record migrated work until the current plan has been approved, and invalidate the approval when the plan changes.

#### Scenario: Edited plan loses approval

- GIVEN an approved plan that was edited afterwards
- WHEN a test is recorded as generated
- THEN the manifest refuses and asks for approval

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-007.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-008 — Guard execution hosts

The system SHALL run tests only against loopback hosts or hosts the user approved, and refuse a run whose hosts cannot be determined.

#### Scenario: Remote host is refused

- GIVEN a suite whose URL points to a host that is not approved
- WHEN a run is requested
- THEN nothing is executed and the host is named

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-008.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-009 — Redact secrets

The system SHALL replace the values of secret-looking variables and arguments in every generated inventory, manifest and report.

#### Scenario: Password in a variables table

- GIVEN a variable named PASSWORD with a literal value
- WHEN discovery runs
- THEN the literal value appears in no output file

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-009.feature uc=UC-001 actor=QA-engineer kind=non-functional -->

### Requirement: REQ-010 — Resume without redoing work

The system SHALL continue from the manifest, skip validated tests whose sources and targets are unchanged and mark changed ones stale.

#### Scenario: Shared keyword changed after validation

- GIVEN a validated test whose shared keyword was edited
- WHEN the migration is resumed
- THEN that test is stale and unrelated validated tests are untouched

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-010.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-011 — Establish a baseline

The system SHALL run the original tests repeatedly, parse the results with the Robot result API and classify each as pass, fail or flaky.

#### Scenario: Inconsistent baseline

- GIVEN an original test that passes in one run and fails in another
- WHEN the baseline is computed
- THEN it is classified flaky and cannot lead to validated

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-011.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-012 — Prove assertion parity

The system SHALL compare the source assertions executed by Robot with the assertion evidence reported by Playwright and report each missing or extra one.

#### Scenario: Dropped assertion

- GIVEN a passing migrated test that omits one source assertion
- WHEN results are compared
- THEN the missing assertion is named and the test is not validated

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-012.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-013 — Detect weakened tests

The system SHALL reject migrated code that skips tests, adds retries, swallows errors, sleeps arbitrarily, or loses tags or teardown.

#### Scenario: Skipped test

- GIVEN a migrated file containing test.skip
- WHEN validation runs
- THEN validation fails and names the file and line

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-013.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-014 — Prove assertions can fail

The system SHALL require every mapped assertion to fail when its expectation is inverted before a test is validated.

#### Scenario: Assertion that cannot fail

- GIVEN a migrated assertion that passes even when inverted
- WHEN the mutation check runs
- THEN the assertion is reported as ineffective and the test is not validated

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-014.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-015 — Report progress

The system SHALL generate Markdown and JSON reports whose totals add up to the number of discovered tests and that never count unverified, blocked or equivalent-failing tests as validated.

#### Scenario: Unverified is not success

- GIVEN a manifest with generated tests that never ran
- WHEN a report is generated
- THEN they are counted as unverified and not as validated

<!-- specgate:trace status=Implemented feature=features/migration-skill/REQ-015.feature uc=UC-001 actor=QA-engineer kind=functional -->
